"""Encryption in transit and at rest. Run: python -m pytest -q"""
import os
import ssl
from pathlib import Path

import pandas as pd
import pytest
import sqlalchemy as sa

from core import secure, sources
from core.steps import new_step, run_pipeline
from core.sqlgen import compile_recipe, pandas_types

ROOT = Path(__file__).resolve().parent.parent


def test_encrypt_round_trip_and_tamper():
    blob = secure.encrypt_bytes(b"customer data", "correct horse")
    assert blob.startswith(secure.MAGIC) and b"customer data" not in blob
    assert secure.decrypt_bytes(blob, "correct horse") == b"customer data"
    with pytest.raises(secure.SecurityError, match="Wrong passphrase"):
        secure.decrypt_bytes(blob, "wrong horse!")
    tampered = blob[:-1] + bytes([blob[-1] ^ 1])
    with pytest.raises(secure.SecurityError):
        secure.decrypt_bytes(tampered, "correct horse")
    with pytest.raises(secure.SecurityError, match="8 characters"):
        secure.encrypt_bytes(b"x", "short")
    salt = os.urandom(16)
    a, b = secure.encrypt_bytes(b"same", "passphrase", salt), secure.encrypt_bytes(b"same", "passphrase", salt)
    assert a != b                      # fresh nonce every time, even with a shared salt


def test_tls_settings_per_driver():
    assert secure.tls_settings("postgresql+psycopg2")[1]["sslmode"] == "verify-full"
    assert secure.tls_settings("postgresql+psycopg2", verify=False)[1] == {"sslmode": "require"}
    q, _ = secure.tls_settings("mssql+pyodbc")
    assert q == {"Encrypt": "yes", "TrustServerCertificate": "no"}
    ctx = secure.tls_settings("mysql+pymysql")[1]["ssl"]
    assert isinstance(ctx, ssl.SSLContext) and ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
    assert secure.tls_settings("oracle+oracledb")[1]["protocol"] == "tcps"
    assert secure.tls_settings("redshift+redshift_connector")[1]["ssl"] is True
    assert secure.tls_settings("snowflake") == ({}, {}) and secure.tls_settings("sqlite") == ({}, {})
    with pytest.raises(secure.SecurityError):
        secure.tls_settings("somedb+driver")


@pytest.mark.parametrize("url", ["postgresql://u:p@h/db?sslmode=disable", "mysql+pymysql://u:p@h/db?ssl=false",
                                 "mssql+pyodbc://u:p@h/db?Encrypt=no", "snowflake://u:p@acct/db?insecure_mode=true",
                                 "mssql+pyodbc://u:p@h/db?TrustServerCertificate=yes"])
def test_insecure_urls_refused(url):
    with pytest.raises(sources.SourceError):
        sources.connect(url)


def test_local_files_report_no_network(tmp_path):
    eng, transport = sources.connect(f"sqlite:///{tmp_path / 'x.db'}")
    assert transport.startswith("Local file")


def test_uploaded_sqlite_stays_in_memory(tmp_path):
    db = tmp_path / "up.sqlite"
    sources.make_sample_db(ROOT / "samples" / "messy_customers.csv", db)
    before = set(os.listdir(tmp_path))
    eng = sources.sqlite_from_bytes(db.read_bytes())
    assert "customers_raw" in sources.list_objects(eng)["main"]
    sources.write_table(eng, pd.DataFrame({"a": [1]}), "written", None)          # writes go to memory only
    assert set(os.listdir(tmp_path)) == before
    with pytest.raises(sources.SourceError):
        sources.sqlite_from_bytes(b"not a database")


def test_local_https_certificate(tmp_path):
    cert, key = secure.ensure_local_cert(tmp_path / "tls")
    assert b"BEGIN CERTIFICATE" in cert.read_bytes()
    if os.name != "nt":
        assert oct(key.stat().st_mode & 0o777) == "0o600"
    assert secure.ensure_local_cert(tmp_path / "tls") == (cert, key)              # created once, then reused
    ssl.create_default_context().load_cert_chain(cert, key)                       # usable as a server certificate


# ---- real PostgreSQL (CI starts one; locally set DCS_PG_URL to run) -----------------------------
PG = os.environ.get("DCS_PG_URL")


@pytest.mark.skipif(not PG, reason="set DCS_PG_URL to test against PostgreSQL")
def test_postgres_in_database_matches_app():
    eng, transport = sources.connect(PG, require_tls=os.environ.get("DCS_PG_TLS") == "1", verify=False)
    raw = next(iter(sources.read_file("m.csv", (ROOT / "samples" / "messy_customers.csv").read_bytes()).values()))
    sources.write_table(eng, raw, "customers_raw", None, "replace")
    db = sources.read_table(eng, "customers_raw", None)
    steps = [new_step("clean_column_names", {}), new_step("trim", {}), new_step("standardize_nulls", {}),
             new_step("parse_numbers", {"columns": ["revenue"]}),
             new_step("change_type", {"columns": ["signup_date"], "to": "date", "format": "%Y-%m-%d"}),
             new_step("remove_duplicates", {"columns": []}), new_step("change_case", {"columns": ["status"], "case": "Title"}),
             new_step("mask_column", {"columns": ["email"]}),
             new_step("filter_rows", {"column": "country", "operator": "contains", "value": "a"})]
    expected = run_pipeline(db, steps)
    plan = compile_recipe(steps, list(db.columns), pandas_types(db), "postgresql", ("public", "customers_raw"),
                          ("public", "customers_clean"), replace_target=True)
    sources.execute_statements(eng, plan.statements)
    got = pd.read_sql("SELECT * FROM customers_clean", eng).sort_values(["customer_id", "email"]).reset_index(drop=True)
    exp = expected.df.sort_values(["customer_id", "email"]).reset_index(drop=True)
    norm = lambda s: s.astype(object).where(s.notna(), None).map(lambda v: None if v is None else str(v).removesuffix(".0")[:10])
    assert got.shape == exp.shape
    assert [c for c in exp.columns if not norm(exp[c]).equals(norm(got[c]))] == []
    assert len(sources.read_query(eng, "SELECT * FROM customers_raw WHERE \"Revenue\" LIKE '%$%'")) > 0  # '%' is not a bind marker
