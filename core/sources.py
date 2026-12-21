"""Load data from files and SQL databases; write cleaned results back safely.

Safety rules (warehouse guide + DBA/security review):
- Files are read losslessly: text stays text unless every value converts cleanly,
  so IDs like 00123 keep their leading zeros.
- Custom queries must be a single read-only SELECT/WITH statement.
- Write-back goes to a NEW table. The source table can never be the target.
- Writes run in one transaction, so a failed load leaves nothing half-written.
- Passwords are passed to SQLAlchemy only; they are never logged or saved.
"""
from __future__ import annotations

import csv
import io
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

FILE_TYPES = ["csv", "tsv", "txt", "xlsx", "xlsm", "xls", "json", "jsonl", "ndjson", "parquet", "feather",
              "sqlite", "sqlite3", "db", "duckdb"]
STRICT_NUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")
LEADING_ZERO = re.compile(r"^[+-]?0\d")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?$")

# label: (drivername, default port, pip package, URL template for "URL" mode)
DIALECTS = {
    "PostgreSQL": ("postgresql+psycopg2", 5432, "psycopg2-binary", "postgresql+psycopg2://user:password@host:5432/database"),
    "MySQL / MariaDB": ("mysql+pymysql", 3306, "pymysql", "mysql+pymysql://user:password@host:3306/database"),
    "SQL Server / Azure SQL / Fabric": ("mssql+pyodbc", 1433, "pyodbc",
                                         "mssql+pyodbc://user:password@host:1433/database?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"),
    "Oracle": ("oracle+oracledb", 1521, "oracledb", "oracle+oracledb://user:password@host:1521/?service_name=ORCLPDB1"),
    "Amazon Redshift": ("redshift+redshift_connector", 5439, "sqlalchemy-redshift redshift_connector",
                        "redshift+redshift_connector://user:password@cluster.region.redshift.amazonaws.com:5439/dev"),
    "Snowflake": ("snowflake", None, "snowflake-sqlalchemy",
                  "snowflake://user:password@account_identifier/database/schema?warehouse=COMPUTE_WH&role=ANALYST"),
    "Google BigQuery": ("bigquery", None, "sqlalchemy-bigquery", "bigquery://my-project/my_dataset"),
    "Databricks": ("databricks", None, "databricks-sqlalchemy",
                   "databricks://token:dapiXXXX@adb-123.azuredatabricks.net?http_path=/sql/1.0/warehouses/abc&catalog=main&schema=default"),
    "DuckDB file": ("duckdb", None, "duckdb-engine", "duckdb:///C:/data/warehouse.duckdb"),
    "SQLite file": ("sqlite", None, "(built in)", "sqlite:///C:/data/my.db"),
}


class SourceError(Exception):
    pass


# ------------------------------------------------------------------ files
def smart_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert text columns only when *every* value converts losslessly."""
    out = df.copy()
    for c in out.columns:
        s = out[c]
        if not (pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)):
            continue
        nn = s.dropna().astype(str).str.strip()
        nn = nn[nn != ""]
        if nn.empty:
            continue
        if nn.str.match(STRICT_NUM).all() and not nn.str.match(LEADING_ZERO).any():
            num = pd.to_numeric(s.where(s.astype(str).str.strip() != ""), errors="coerce")
            out[c] = num.astype("Int64") if (num.dropna() % 1 == 0).all() and not nn.str.contains(r"[.eE]").any() else num
        elif nn.str.match(ISO_DATE).all():
            conv = pd.to_datetime(s.where(s.astype(str).str.strip() != ""), errors="coerce", format="ISO8601")
            if conv.notna().sum() == len(nn):
                out[c] = conv
    return out


def _decode(data: bytes) -> tuple[str, str]:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise SourceError("Could not decode the file as UTF-8 or Windows-1252")


def read_file(name: str, data: bytes, detect_types: bool = True, sheet: str | None = None,
              delimiter: str | None = None, header_row: int = 0) -> dict[str, pd.DataFrame]:
    """Return {dataset_name: DataFrame}. Excel returns one entry per sheet."""
    ext = Path(name).suffix.lower().lstrip(".")
    stem = Path(name).stem
    if ext in ("csv", "tsv", "txt"):
        text, enc = _decode(data)
        if delimiter is None:
            try:
                delimiter = csv.Sniffer().sniff(text[:65536], delimiters=",;\t|").delimiter
            except csv.Error:
                delimiter = "\t" if ext == "tsv" else ","
        df = pd.read_csv(io.StringIO(text), sep=delimiter, dtype=str, keep_default_na=False, na_values=[""],
                         header=header_row if header_row >= 0 else None, skip_blank_lines=False, engine="python")
        df.attrs["encoding"] = enc
        return {stem: smart_types(df) if detect_types else df}
    if ext in ("xlsx", "xlsm", "xls"):
        try:
            sheets = pd.read_excel(io.BytesIO(data), sheet_name=sheet if sheet else None,
                                   header=header_row if header_row >= 0 else None)
        except ImportError as e:
            raise SourceError(f"Excel reader missing: {e}. For .xls install xlrd.")
        if isinstance(sheets, pd.DataFrame):
            sheets = {sheet: sheets}
        return {f"{stem} [{k}]" if len(sheets) > 1 else stem: v for k, v in sheets.items()}
    if ext in ("json", "jsonl", "ndjson"):
        text, _ = _decode(data)
        if ext != "json" or text.lstrip().startswith("{") and "\n{" in text.strip():
            df = pd.read_json(io.StringIO(text), lines=True, dtype=False)
        else:
            obj = json.loads(text)
            if isinstance(obj, dict):   # {"data": [...]} style envelopes
                lists = [v for v in obj.values() if isinstance(v, list)]
                obj = lists[0] if lists else [obj]
            df = pd.json_normalize(obj)
        return {stem: smart_types(df) if detect_types else df}
    if ext == "parquet":
        return {stem: pd.read_parquet(io.BytesIO(data))}
    if ext == "feather":
        return {stem: pd.read_feather(io.BytesIO(data))}
    raise SourceError(f"Unsupported file type .{ext}. Database files (.db/.sqlite/.duckdb) open under 'SQL database'.")


def make_sample_db(csv_path: Path, db_path: Path) -> None:
    """Build the demo SQLite warehouse from the sample CSV (keeps binaries out of the repo)."""
    import sqlite3
    df = next(iter(read_file(csv_path.name, csv_path.read_bytes()).values()))
    with sqlite3.connect(db_path) as con:
        df.to_sql("customers_raw", con, if_exists="replace", index=False)


# ------------------------------------------------------------------ databases
def build_url(dialect: str, host: str = "", port: int | None = None, database: str = "", user: str = "",
              password: str = "", extra: dict | None = None, path: str = ""):
    import sqlalchemy as sa
    drv = DIALECTS[dialect][0]
    if drv in ("sqlite", "duckdb"):
        return sa.engine.URL.create(drv, database=path or database)
    return sa.engine.URL.create(drv, username=user or None, password=password or None, host=host or None,
                                port=port or None, database=database or None, query=extra or {})


def connect(url, require_tls: bool = True, verify: bool = True, ca_file: str | None = None):
    """Connect and return (engine, transport description). Network connections require TLS by default."""
    import sqlalchemy as sa
    from . import secure
    url = sa.engine.make_url(url) if isinstance(url, str) else url
    connect_args = {}
    try:
        if require_tls:
            secure.check_url(url, verify)
            query, connect_args = secure.tls_settings(url.drivername, verify, ca_file or None)
            if query:
                url = url.update_query_dict(query)
        eng = sa.create_engine(url, pool_pre_ping=True, connect_args=connect_args)
        with eng.connect() as conn:
            conn.execute(sa.text("SELECT 1") if eng.dialect.name != "oracle" else sa.text("SELECT 1 FROM DUAL"))
        if require_tls:
            transport = secure.describe_transport(eng)
        else:
            transport = ("Local file: no network connection" if url.drivername.startswith(secure.LOCAL_DRIVERS)
                         else "NOT ENCRYPTED: the TLS requirement was turned off")
        return eng, transport
    except secure.SecurityError as e:
        raise SourceError(str(e))
    except ModuleNotFoundError as e:
        raise SourceError(f"Database driver not installed: {e.name}. Run: pip install {driver_hint(str(url))}")
    except Exception as e:
        msg = _scrub(str(e))
        if require_tls and any(w in msg.lower() for w in ("certificate", "ssl", "tls", "root.crt")):
            msg += (" — If your server uses a private CA (e.g. Amazon RDS), give its CA file; if it uses a self-signed "
                    "certificate, untick 'Verify server certificate' (traffic stays encrypted).")
        raise SourceError(f"Could not connect: {msg}")


def sqlite_from_bytes(data: bytes):
    """Open an uploaded SQLite file in memory only, so it never lands on disk (encryption at rest)."""
    import sqlite3
    import sqlalchemy as sa
    if not data.startswith(b"SQLite format 3\x00"):
        raise SourceError("This is not a SQLite database file")
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.deserialize(data)
    return sa.create_engine("sqlite://", creator=lambda: con, poolclass=sa.pool.StaticPool)


def driver_hint(url: str) -> str:
    for _, (drv, _, pkg, _) in DIALECTS.items():
        if url.startswith(drv.split("+")[0]):
            return pkg
    return "the SQLAlchemy dialect for your database"


def _scrub(msg: str) -> str:
    """Never echo credentials back from driver error messages."""
    return re.sub(r"://([^:/@]+):([^@]+)@", r"://\1:***@", msg)[:600]


def list_objects(engine) -> dict[str, list[str]]:
    import sqlalchemy as sa
    insp = sa.inspect(engine)
    try:
        schemas = insp.get_schema_names()
    except Exception:
        schemas = [None]
    default = getattr(insp, "default_schema_name", None)
    skip = {"information_schema", "pg_catalog", "sys", "INFORMATION_SCHEMA", "mysql", "performance_schema"}
    out = {}
    for sch in schemas:
        if sch in skip or (sch or "").startswith("pg_toast"):
            continue
        try:
            names = insp.get_table_names(schema=sch) + [f"{v} (view)" for v in insp.get_view_names(schema=sch)]
        except Exception:
            continue
        if names:
            out[sch if sch is not None else ""] = sorted(names)
    if not out and default is not None:
        out[default] = []
    return out


def _table(engine, table: str, schema: str | None):
    import sqlalchemy as sa
    return sa.Table(table.replace(" (view)", ""), sa.MetaData(), schema=schema or None, autoload_with=engine)


def row_count(engine, table: str, schema: str | None) -> int:
    import sqlalchemy as sa
    t = _table(engine, table, schema)
    with engine.connect() as conn:
        return int(conn.execute(sa.select(sa.func.count()).select_from(t)).scalar())


def read_table(engine, table: str, schema: str | None, limit: int | None = 100_000) -> pd.DataFrame:
    import sqlalchemy as sa
    t = _table(engine, table, schema)
    q = sa.select(t)
    if limit:
        q = q.limit(int(limit))
    with engine.connect() as conn:
        df = pd.read_sql_query(q, conn)
    df.attrs["db_types"] = {c.name: str(c.type) for c in t.columns}
    return df


_COMMENTS = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
_WRITE_WORDS = re.compile(r"\b(insert|update|delete|merge|drop|alter|create|truncate|grant|revoke|exec|execute|call|copy|"
                          r"replace|attach|detach|pragma|vacuum|into)\b", re.I)


def validate_select(sql: str) -> str:
    body = _COMMENTS.sub(" ", sql).strip().rstrip(";").strip()
    if ";" in body:
        raise SourceError("Only one statement is allowed")
    if not re.match(r"^(select|with)\b", body, re.I):
        raise SourceError("Queries must start with SELECT or WITH (read-only)")
    stripped = re.sub(r"'([^']|'')*'", "''", body)  # ignore words inside string literals
    if _WRITE_WORDS.search(stripped):
        raise SourceError(f"Write keyword '{_WRITE_WORDS.search(stripped).group(0)}' is not allowed in a read query")
    return body


def read_query(engine, sql: str, limit: int | None = 100_000) -> pd.DataFrame:
    import sqlalchemy as sa
    body = validate_select(sql)
    with engine.connect() as conn:
        cur = _raw_execute(conn, body)
        rows = cur.fetchmany(limit) if limit else cur.fetchall()
        return pd.DataFrame([tuple(r) for r in rows], columns=[d[0] for d in cur.description])


def _raw_execute(conn, sql: str):
    """Run SQL on the DBAPI cursor with no parameters, so ':' and '%' (LIKE '%x%') are never read as bind markers."""
    cur = conn.connection.cursor()
    cur.execute(sql)
    return cur


def _prep(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        s = out[c]
        if pd.api.types.is_object_dtype(s):
            if s.map(lambda v: isinstance(v, (list, dict))).any():
                out[c] = s.map(lambda v: json.dumps(v, default=str) if isinstance(v, (list, dict)) else v)
            elif s.dropna().map(type).nunique() > 1:
                out[c] = s.map(lambda v: v if v is None or (isinstance(v, float) and v != v) else str(v))
    out.columns = [str(c) for c in out.columns]
    return out


def write_table(engine, df: pd.DataFrame, table: str, schema: str | None, if_exists: str = "fail",
                source: tuple[str | None, str] | None = None, quarantine: pd.DataFrame | None = None,
                audit: dict | None = None) -> dict:
    """Write cleaned data (and optionally quarantine + audit rows) in one transaction."""
    table = table.strip()
    if not table:
        raise SourceError("Target table name is empty")
    if source and (schema or None, table.lower()) == (source[0] or None, source[1].replace(" (view)", "").lower()):
        raise SourceError("The target is the source table. Raw data is immutable: write to a new table "
                          "(e.g. '<name>_clean').")
    if if_exists not in ("fail", "replace", "append"):
        raise SourceError("Invalid write mode")
    run_id = uuid.uuid4().hex[:12]
    result = {"run_id": run_id, "table": table, "rows": len(df)}
    try:
        with engine.begin() as conn:
            _prep(df).to_sql(table, conn, schema=schema or None, if_exists=if_exists, index=False, chunksize=1000)
            if quarantine is not None and len(quarantine):
                q = _prep(quarantine).assign(_run_id=run_id)
                q.to_sql(f"{table}_quarantine", conn, schema=schema or None, if_exists="append", index=False, chunksize=1000)
                result["quarantine_rows"] = len(q)
            if audit is not None:
                pd.DataFrame([{"run_id": run_id, "run_at_utc": datetime.now(timezone.utc).isoformat(),
                               "target_table": table, **{k: (json.dumps(v, default=str) if isinstance(v, (dict, list)) else v)
                                                         for k, v in audit.items()}}]) \
                    .to_sql("_cleaning_audit", conn, schema=schema or None, if_exists="append", index=False)
    except ValueError as e:
        raise SourceError(str(e))
    except Exception as e:
        raise SourceError(f"Write failed and was rolled back: {_scrub(str(e))}")
    return result


def execute_statements(engine, statements: list[str]) -> list[str]:
    import sqlalchemy as sa
    done = []
    try:
        with engine.begin() as conn:
            for st in statements:
                _raw_execute(conn, st)
                done.append(st.split("\n", 1)[0][:120])
    except Exception as e:
        raise SourceError(f"SQL failed and was rolled back (where the database supports transactional DDL): {_scrub(str(e))}")
    return done
