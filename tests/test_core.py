"""Run: python -m pytest -q"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import sqlalchemy as sa

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import drift, sources                                   # noqa: E402
from core.guides import GuideLibrary                              # noqa: E402
from core.llm import normalize_values, suggest_plan               # noqa: E402
from core.profile import profile                                  # noqa: E402
from core.recommend import ANALYSIS_TYPES, recommend              # noqa: E402
from core.sqlgen import compile_recipe, pandas_types              # noqa: E402
from core.steps import load_recipe, new_step, recipe_json, run_pipeline  # noqa: E402


@pytest.fixture
def messy():
    return pd.DataFrame({
        "id": ["001", "002", "002", "004", "005"],
        "amount": ["$1,200.50", "(30)", "N/A", "abc", "15%"],
        "country": ["USA ", " usa", "U.S.A.", "Canada", "n/a"],
        "age": [34, -999, 51, 40, 29],
        "score": [1.0, 2.0, np.nan, 1000.0, 3.0],
    })


def test_smart_types_keep_leading_zeros():
    df = sources.read_file("x.csv", b"zip,qty,when\n02134,5,2024-01-02\n10001,7,2024-02-03\n")["x"]
    assert df["zip"].tolist() == ["02134", "10001"]
    assert str(df["qty"].dtype) == "Int64"
    assert pd.api.types.is_datetime64_any_dtype(df["when"])


def test_parse_numbers_and_quarantine(messy):
    res = run_pipeline(messy, [new_step("standardize_nulls", {}), new_step("parse_numbers", {"columns": ["amount"]})])
    assert res.error is None
    assert res.df["amount"].tolist()[:2] == [1200.5, -30.0]
    assert res.df["amount"].iloc[-1] == pytest.approx(0.15)
    assert res.quarantine["_reject_reason"].tolist() == ["AMOUNT_UNPARSEABLE"]   # 'abc' is kept, not lost
    assert len(res.df) + len(res.quarantine) == len(messy)


def test_row_loss_warning(messy):
    res = run_pipeline(messy, [new_step("filter_rows", {"column": "age", "operator": ">", "value": "0"})])
    assert any("1% review threshold" in w for w in res.log[0]["warnings"])


def test_dedup_modes(messy):
    flag = run_pipeline(messy, [new_step("remove_duplicates", {"columns": ["id"], "action": "flag only"})]).df
    assert flag["is_duplicate"].sum() == 1 and len(flag) == 5
    q = run_pipeline(messy, [new_step("remove_duplicates", {"columns": ["id"]})])
    assert len(q.df) == 4 and q.quarantine["_reject_reason"].tolist() == ["DUPLICATE"]


def test_fill_is_fitted_and_flagged(messy):
    st = new_step("fill_nulls", {"columns": ["score"], "method": "median"}, messy)
    assert st.params["fitted"] == {"score": 2.5}
    out = run_pipeline(messy, [st]).df
    assert out["score_was_missing"].tolist() == [0, 0, 1, 0, 0] and out["score"].iloc[2] == 2.5


def test_outliers_flag_by_default(messy):
    st = new_step("handle_outliers", {"columns": ["score"]}, messy)
    out = run_pipeline(messy, [st]).df
    assert out["is_outlier_score"].tolist() == [0, 0, 0, 1, 0] and out["score"].max() == 1000


def test_failed_step_stops_pipeline(messy):
    res = run_pipeline(messy, [new_step("trim", {"columns": ["nope"]})])
    assert res.failed_step == 0 and "not found" in res.error


def test_recipe_roundtrip(messy):
    steps = [new_step("trim", {}), new_step("fill_nulls", {"columns": ["score"]}, messy)]
    again = load_recipe(recipe_json(steps))
    assert [s.to_dict() for s in again] == [s.to_dict() for s in steps]


def test_recommendations_follow_domain(messy):
    s, p = profile(messy)
    ml = recommend(messy, s, p, "General / Data science", ANALYSIS_TYPES[2])
    acct = recommend(messy, s, p, "Accountant / Controller", ANALYSIS_TYPES[2])
    miss_ml = next(r for r in ml if r.id == "miss:score")
    miss_acct = next(r for r in acct if r.id == "miss:score")
    assert miss_ml.action["op"] == "fill_nulls"
    assert miss_acct.action["op"] == "add_missing_indicator"      # accounting never imputes
    ids = {r.id for r in ml}
    assert "nulltok:amount" in ids
    assert "num:amount" not in ids          # only 3 of 4 real values parse (75% < 90%): not safe to convert
    assert not any(i.startswith("sent:age") for i in ids)   # too few rows to call -999 a sentinel spike
    assert "case:country" in ids


def test_validate_select_blocks_writes():
    assert sources.validate_select("SELECT * FROM t -- note\n;") == "SELECT * FROM t"
    for bad in ["DROP TABLE t", "SELECT 1; DELETE FROM t", "WITH x AS (SELECT 1) INSERT INTO t SELECT * FROM x",
                "SELECT * INTO new_t FROM t"]:
        with pytest.raises(sources.SourceError):
            sources.validate_select(bad)
    assert sources.validate_select("SELECT 'drop table' AS txt")   # keywords inside strings are fine


def test_write_back_never_overwrites_source(tmp_path):
    eng = sa.create_engine(f"sqlite:///{tmp_path / 'w.db'}")
    pd.DataFrame({"a": [1]}).to_sql("raw_t", eng, index=False)
    with pytest.raises(sources.SourceError, match="immutable"):
        sources.write_table(eng, pd.DataFrame({"a": [2]}), "RAW_T", None, "replace", (None, "raw_t"))
    out = sources.write_table(eng, pd.DataFrame({"a": [2]}), "clean_t", None, "fail", (None, "raw_t"),
                              pd.DataFrame({"a": [9], "_reject_reason": ["X"]}), {"rows_in": 1})
    assert out["quarantine_rows"] == 1
    assert set(sa.inspect(eng).get_table_names()) == {"raw_t", "clean_t", "clean_t_quarantine", "_cleaning_audit"}
    assert "***" in sources._scrub("postgresql://bob:s3cret@host/db failed")


def test_sql_matches_pandas_on_sqlite(messy, tmp_path):
    path = tmp_path / "t.db"
    with sqlite3.connect(path) as con:
        messy.to_sql("raw", con, index=False)
    eng = sa.create_engine(f"sqlite:///{path}")
    raw = pd.read_sql("SELECT * FROM raw", eng)
    steps = [new_step("trim", {"collapse": False}), new_step("standardize_nulls", {}),
             new_step("parse_numbers", {"columns": ["amount"]}), new_step("replace_sentinel", {"column": "age", "values": "-999"}),
             new_step("change_case", {"columns": ["country"], "case": "UPPER"}),
             new_step("remove_duplicates", {"columns": ["id"]}),
             new_step("filter_rows", {"column": "country", "operator": "not equals", "value": "CANADA"})]
    expected = run_pipeline(raw, steps)
    plan = compile_recipe(steps, list(raw.columns), pandas_types(raw), "sqlite", (None, "raw"), (None, "clean"))
    assert not plan.unsupported
    sources.execute_statements(eng, plan.statements)
    got = pd.read_sql("SELECT * FROM clean ORDER BY id", eng)
    exp = expected.df.sort_values("id").reset_index(drop=True)
    assert got.shape == exp.shape
    for c in exp.columns:
        a = exp[c].astype(object).where(exp[c].notna(), None).tolist()
        b = got[c].astype(object).where(got[c].notna(), None).tolist()
        assert [str(x).removesuffix(".0") for x in a] == [str(x).removesuffix(".0") for x in b], c
    rejects = sum(pd.read_sql(f"SELECT COUNT(*) n FROM {t}", eng).n[0]
                  for t in sa.inspect(eng).get_table_names() if "rejects" in t)
    assert rejects == len(expected.quarantine)


def test_sql_reports_unsupported_steps():
    plan = compile_recipe([new_step("split_column", {"column": "a"})], ["a"], {"a": "text"}, "postgresql",
                          ("s", "t"), ("s", "t_clean"))
    assert plan.unsupported and plan.unsupported[0][0] == 1


def test_identifier_and_literal_escaping():
    plan = compile_recipe([new_step("replace_values", {"columns": ['we"ird'], "find": "O'Brien", "replace": "x"})],
                          ['we"ird'], {'we"ird': "text"}, "postgresql", (None, "t"), (None, "u"))
    assert '"we""ird"' in plan.select_sql and "'O''Brien'" in plan.select_sql
    mysql = compile_recipe([new_step("replace_regex", {"columns": ["a"], "pattern": r"\s+", "replace": " "})],
                           ["a"], {"a": "text"}, "mysql", (None, "t"), (None, "u"))
    assert r"'\\s+'" in mysql.select_sql


class FakeLLM:
    name, n_ctx = "fake", 4096

    def __init__(self, reply):
        self.reply = reply

    def chat(self, messages, **kw):
        return json.dumps(self.reply)


def test_ai_normalizer_constrains_and_routes():
    llm = FakeLLM({"mappings": [{"raw": "usa", "clean": "USA", "confidence": 0.97},
                                {"raw": "Amerika", "clean": "USA", "confidence": 0.7},
                                {"raw": "Narnia", "clean": "Narnia Republic", "confidence": 0.99}]})
    out = normalize_values(llm, ["usa", "Amerika", "Narnia"], ["USA", "Canada"], "country", {})
    r = out.set_index("raw")
    assert r.loc["usa", "route"] == "auto" and bool(r.loc["usa", "accept"])
    assert r.loc["Amerika", "route"] == "review" and not bool(r.loc["Amerika", "accept"])
    assert r.loc["Narnia", "clean"] == "UNKNOWN"          # invented category rejected


def test_ai_plan_is_validated(messy):
    llm = FakeLLM({"steps": [{"op": "trim", "params": {"columns": "country"}, "why": "padding"},
                             {"op": "rm_rf", "params": {}, "why": "?"},
                             {"op": "fill_nulls", "params": {"columns": ["ghost"], "method": "bogus"}, "why": "x"}]})
    plan = suggest_plan(llm, "", "", "General / Data science", ANALYSIS_TYPES[0], messy)
    assert plan[0][0].params["columns"] == ["country"]
    assert plan[1][0] is None
    assert "ghost" in plan[2][2] and plan[2][0].params["method"] == "median"   # invalid choice dropped to default


def test_drift_psi():
    rng = np.random.default_rng(0)
    a = pd.DataFrame({"x": rng.normal(0, 1, 5000), "c": rng.choice(list("abc"), 5000)})
    b = pd.DataFrame({"x": rng.normal(1.5, 1, 5000), "c": rng.choice(list("abd"), 5000)})
    same, _ = drift.compare(a, a)
    moved, schema = drift.compare(a, b)
    assert (same["psi"] < 0.01).all()
    assert moved.set_index("column").loc["x", "status"] == "significant"
    assert moved.set_index("column").loc["c", "unseen_cat_%"] > 20


def test_guides_search():
    gl = GuideLibrary()
    assert len(gl.folders()) == 10
    hits = gl.search("duplicate payments invoices")
    assert hits and "Accountant" in hits[0][1].folder
