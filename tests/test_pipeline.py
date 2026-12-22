"""dbt-style pipelines: DAG order, selectors, data tests, exit codes, targets and scheduler files."""
import ast
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
import sqlalchemy as sa
import yaml

from core.pipeline import Project, ProjectError, schedule_snippet

ROOT = Path(__file__).resolve().parent.parent


def cli(*args, cwd=None):
    return subprocess.run([sys.executable, str(ROOT / "pipeline.py"), *args], capture_output=True, text=True, encoding="utf-8", cwd=cwd, timeout=120)


def recipe(path: Path, steps):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "steps": [{"op": o, "params": p} for o, p in steps]}))


@pytest.fixture
def proj(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir()
    pd.DataFrame({"id": ["1", "2", "2", "3"], "name": [" Ann ", "Bob", "Bob", None], "region": ["N", "S", "S", "X"]}) \
        .to_csv(tmp_path / "data" / "people.csv", index=False)
    pd.DataFrame({"region": ["N", "S"], "region_name": ["North", "South"]}).to_csv(tmp_path / "data" / "regions.csv", index=False)
    recipe(tmp_path / "r" / "people.json", [("trim", {"columns": []}), ("remove_duplicates", {"columns": []})])
    recipe(tmp_path / "r" / "enriched.json", [("merge_queries", {"dataset": "regions", "left_on": ["region"],
                                                                 "right_on": "region", "how": "left"})])
    monkeypatch.setenv("DCS_TEST_DB", f"sqlite:///{(tmp_path / 'wh.sqlite').as_posix()}")
    cfg = {"name": "t", "sources": {"people_raw": {"file": "data/people.csv"}, "regions": {"file": "data/regions.csv"}},
           "models": {
               "people": {"from": "people_raw", "recipe": "r/people.json", "target": {"file": "out/people.parquet"},
                          "tests": [{"unique": "id"}, {"row_count": {"min": 1}}, {"max_quarantine_pct": 50}]},
               "enriched": {"from": "people", "recipe": "r/enriched.json",
                            "target": {"url": "${DCS_TEST_DB}", "table": "people_enriched"},
                            "tests": [{"not_null": "name"}, {"accepted_values": {"column": "region", "values": ["N", "S"]}}]},
               "other": {"from": "regions", "recipe": "r/people.json", "target": {"file": "out/regions.csv"}}}}
    (tmp_path / "dataclean_project.yml").write_text(yaml.safe_dump(cfg))
    return tmp_path


def test_order_and_selectors(proj):
    p = Project.load(proj)
    assert p.order().index("people") < p.order().index("enriched")
    assert p.select(["enriched"]) == ["enriched"]
    assert p.select(["+enriched"]) == ["people", "enriched"]
    assert p.select(["people+"]) == ["people", "enriched"]
    with pytest.raises(ProjectError, match="no model named"):
        p.select(["nope"])


def test_build_runs_dag_writes_targets_and_reports_failed_tests(proj):
    p = Project.load(proj)
    ok = p.execute("build", log=lambda *_: None)
    res = {r["model"]: r for r in p.results}
    assert res["people"]["status"] == "success" and res["people"]["rows"] == 3
    assert pd.read_parquet(proj / "out/people.parquet")["name"].tolist()[0] == "Ann"
    # enriched ran (merge pulled in the 'regions' source), wrote to SQLite, then its tests caught real problems
    df = pd.read_sql("SELECT * FROM people_enriched", sa.create_engine(f"sqlite:///{proj / 'wh.sqlite'}"))
    assert "region_name" in df.columns and len(df) == 3
    assert res["enriched"]["status"] == "fail" and not ok
    msgs = {t["test"]: t["message"] for t in res["enriched"]["tests"]}
    assert msgs["not_null(name)"] == "1 empty value(s)" and "'X'" in msgs["accepted_values(region)"]
    saved = json.loads((proj / "target/run_results.json").read_text())
    assert saved["success"] is False and len(saved["results"]) == 3


def test_failed_model_skips_downstream_only(proj):
    recipe(proj / "r" / "people.json", [("remove_duplicates", {"columns": ["no_such_column"]})])
    p = Project.load(proj)
    p.execute("build", log=lambda *_: None)
    res = {r["model"]: r["status"] for r in p.results}
    assert res["people"] == "error" and res["enriched"] == "skipped"


def test_cli_exit_codes_and_test_command(proj):
    r = cli("build", "--project", str(proj), "--select", "people")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK   people" in r.stdout
    r = cli("test", "--project", str(proj), "--select", "people")       # tests the saved output
    assert r.returncode == 0, r.stdout + r.stderr
    r = cli("build", "--project", str(proj))
    assert r.returncode == 1 and "✗ not_null(name)" in r.stdout
    (proj / "dataclean_project.yml").write_text("models: {a: {from: b, recipe: x}, b: {from: a, recipe: x}}")
    r = cli("ls", "--project", str(proj))
    assert r.returncode == 2 and "loop" in r.stderr


def test_missing_env_var_is_a_clear_error(proj, monkeypatch):
    monkeypatch.delenv("DCS_TEST_DB")
    p = Project.load(proj)
    p.execute("run", ["+enriched"], log=lambda *_: None)
    assert "DCS_TEST_DB is not set" in p.results[-1]["message"]


def test_init_creates_a_project_that_builds(tmp_path):
    assert cli("init", str(tmp_path / "demo")).returncode == 0
    r = cli("build", "--project", str(tmp_path / "demo"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "demo" / "out" / "customers_clean.parquet").exists()


@pytest.mark.parametrize("kind", ["cron", "windows", "airflow", "dagster", "prefect", "github"])
def test_scheduler_files_are_valid(kind, proj):
    s = schedule_snippet(kind, str(proj), sys.executable, str(ROOT / "pipeline.py"), "+enriched")
    assert "build" in s
    if kind in ("airflow", "dagster", "prefect"):
        ast.parse(s)
    if kind == "github":
        wf = yaml.safe_load(s)
        assert wf["jobs"]["build"]["steps"][3]["run"].endswith("--select +enriched")


def test_add_model_builds_on_existing_project(proj):
    from core.pipeline import add_model
    add_model(proj, "people_v2", "people", None, (proj / "r/people.json").read_text(), {"file": "out/v2.csv"}, [{"unique": "id"}])
    p = Project.load(proj)
    assert p.select(["+people_v2"]) == ["people", "people_v2"]
    with pytest.raises(ProjectError, match="model name"):
        add_model(proj, "bad name!", "x", {"file": "a.csv"}, "{}", None)
