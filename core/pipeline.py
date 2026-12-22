"""dbt-style pipelines: a project file of sources and models (source → recipe → target), run as a DAG with data tests.

dataclean_project.yml
    name: crm
    sources:
      raw_customers: {file: data/customers.csv}
      crm_db:        {url: "${CRM_DB_URL}", table: customers, schema: public}     # or query: "SELECT ..."
    models:
      customers_clean:
        from: raw_customers            # a source or another model (that's the ref: it sets run order)
        recipe: recipes/customers_clean.json
        target: {file: out/customers_clean.parquet}   # or {url, table, schema, if_exists: replace}
        tests:
          - not_null: email
          - unique: customer_id
          - accepted_values: {column: country, values: [US, CA]}
          - range: {column: age, min: 0, max: 120}
          - row_count: {min: 1}
          - max_quarantine_pct: 5

Paths are relative to the project file. ${VAR} reads environment variables, so passwords never live in the file.
Merge/append steps can name any source or model as the other dataset.
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from .sources import connect, read_file, read_query, read_table, write_table
from .steps import load_recipe, run_pipeline

PROJECT_FILE = "dataclean_project.yml"
TESTS = ("not_null", "unique", "accepted_values", "range", "row_count", "max_quarantine_pct")
WRITERS = {".csv": lambda df, p: df.to_csv(p, index=False), ".xlsx": lambda df, p: df.to_excel(p, index=False),
           ".parquet": lambda df, p: df.to_parquet(p, index=False),
           ".json": lambda df, p: df.to_json(p, orient="records", date_format="iso")}


class ProjectError(Exception):
    pass


def _env(v):
    if isinstance(v, str):
        def sub(m):
            if m.group(1) not in os.environ:
                raise ProjectError(f"environment variable {m.group(1)} is not set")
            return os.environ[m.group(1)]
        return re.sub(r"\$\{(\w+)\}", sub, v)
    if isinstance(v, dict):
        return {k: _env(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_env(x) for x in v]
    return v


@dataclass
class Project:
    root: Path
    name: str
    sources: dict
    models: dict
    results: list = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path = ".") -> "Project":
        p = Path(path)
        p = p / PROJECT_FILE if p.is_dir() else p
        if not p.exists():
            raise ProjectError(f"no {PROJECT_FILE} at {p.parent} (run `pipeline.py init` to create one)")
        cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        proj = cls(p.parent.resolve(), cfg.get("name", p.parent.name), cfg.get("sources") or {}, cfg.get("models") or {})
        proj.validate()
        return proj

    # ------------------------------------------------------------------ structure
    def validate(self):
        probs = []
        for n in set(self.sources) & set(self.models):
            probs.append(f"'{n}' is both a source and a model; rename one")
        for n, s in self.sources.items():
            if not isinstance(s, dict) or not ({"file"} <= s.keys() or ({"url"} <= s.keys() and ({"table"} & s.keys() or {"query"} & s.keys()))):
                probs.append(f"source '{n}': give file: <path>, or url: plus table: or query:")
        for n, m in self.models.items():
            if not isinstance(m, dict):
                probs.append(f"model '{n}': must be a mapping")
                continue
            for k in ("from", "recipe"):
                if k not in m:
                    probs.append(f"model '{n}': missing '{k}'")
            if m.get("from") and m["from"] not in self.sources and m["from"] not in self.models:
                probs.append(f"model '{n}': from '{m['from']}' is not a source or model")
            t = m.get("target")
            if t is not None and not (isinstance(t, dict) and ("file" in t or {"url", "table"} <= t.keys())):
                probs.append(f"model '{n}': target needs file: <path>, or url: and table:")
            if t and "file" in t and Path(t["file"]).suffix.lower() not in WRITERS:
                probs.append(f"model '{n}': target file type must be one of {', '.join(WRITERS)}")
            for i, tst in enumerate(m.get("tests") or []):
                if not (isinstance(tst, dict) and len(tst) == 1 and next(iter(tst)) in TESTS):
                    probs.append(f"model '{n}' tests[{i}]: use one of {', '.join(TESTS)}")
        if probs:
            raise ProjectError("; ".join(probs))
        self.order()  # cycle check

    def parents(self, name: str) -> list[str]:
        m = self.models[name]
        deps = [m["from"]] if m["from"] in self.models else []
        return deps + [d for d in m.get("depends_on") or [] if d in self.models]

    def order(self) -> list[str]:
        done, out, visiting = set(), [], set()

        def visit(n, path):
            if n in done:
                return
            if n in visiting:
                raise ProjectError("models depend on each other in a loop: " + " → ".join(path + [n]))
            visiting.add(n)
            for p in self.parents(n):
                visit(p, path + [n])
            visiting.discard(n)
            done.add(n)
            out.append(n)
        for n in self.models:
            visit(n, [])
        return out

    def select(self, selectors: list[str] | None) -> list[str]:
        """dbt syntax: name, +name (with upstream), name+ (with downstream). Default: everything."""
        order = self.order()
        if not selectors:
            return order
        children = {n: [c for c in self.models if n in self.parents(c)] for n in self.models}
        picked = set()
        for sel in selectors:
            up, down, n = sel.startswith("+"), sel.endswith("+"), sel.strip("+")
            if n not in self.models:
                raise ProjectError(f"--select {sel}: no model named '{n}'. Models: {', '.join(self.models)}")
            picked.add(n)
            for flag, nxt in ((up, self.parents), (down, lambda x: children[x])):
                stack = [n] if flag else []
                while stack:
                    for x in nxt(stack.pop()):
                        if x not in picked:
                            picked.add(x)
                            stack.append(x)
        return [n for n in order if n in picked]

    # ------------------------------------------------------------------ data in/out
    def _path(self, p: str) -> Path:
        return (self.root / p).resolve()

    def read_source(self, name: str) -> pd.DataFrame:
        s = _env(self.sources[name])
        if "file" in s:
            p = self._path(s["file"])
            if not p.exists():
                raise ProjectError(f"source '{name}': file {p} not found")
            frames = read_file(p.name, p.read_bytes(), sheet=s.get("sheet"))
            return next(iter(frames.values()))
        eng, _ = connect(s["url"], require_tls=s.get("require_tls", True), verify=s.get("verify", True), ca_file=s.get("ca_file"))
        try:
            return read_query(eng, s["query"], limit=None) if "query" in s else read_table(eng, s["table"], s.get("schema"), limit=None)
        finally:
            eng.dispose()

    def read_target(self, name: str) -> pd.DataFrame:
        t = _env(self.models[name].get("target") or {})
        if not t:
            raise ProjectError(f"model '{name}' has no target and didn't run in this invocation")
        if "file" in t:
            p = self._path(t["file"])
            if not p.exists():
                raise ProjectError(f"model '{name}' hasn't been built yet ({p} missing); run it first")
            return next(iter(read_file(p.name, p.read_bytes(), detect_types=False).values()))
        eng, _ = connect(t["url"], require_tls=t.get("require_tls", True), verify=t.get("verify", True), ca_file=t.get("ca_file"))
        try:
            return read_table(eng, t["table"], t.get("schema"), limit=None)
        finally:
            eng.dispose()

    def write_target(self, name: str, df: pd.DataFrame, quarantine: pd.DataFrame, recipe: str) -> str:
        t = _env(self.models[name].get("target") or {})
        if not t:
            return "(not saved: no target)"
        if "file" in t:
            p = self._path(t["file"])
            p.parent.mkdir(parents=True, exist_ok=True)
            WRITERS[p.suffix.lower()](df, p)
            if len(quarantine):
                quarantine.to_csv(p.with_name(p.stem + "_quarantine.csv"), index=False)
            return str(p)
        eng, _ = connect(t["url"], require_tls=t.get("require_tls", True), verify=t.get("verify", True), ca_file=t.get("ca_file"))
        try:
            src = self.sources.get(self.models[name]["from"], {})
            write_table(eng, df, t["table"], t.get("schema"), t.get("if_exists", "replace"),
                        source=(src.get("schema"), src["table"]) if "table" in src and src.get("url") == self.models[name]["target"].get("url") else None,
                        quarantine=quarantine if len(quarantine) else None,
                        audit={"pipeline": self.name, "model": name, "recipe": recipe})
        finally:
            eng.dispose()
        return f"{t.get('schema') + '.' if t.get('schema') else ''}{t['table']}"

    # ------------------------------------------------------------------ tests
    @staticmethod
    def run_test(df: pd.DataFrame, test: dict, quarantined: int | None = None) -> tuple[str, str]:
        kind, arg = next(iter(test.items()))
        col = arg if isinstance(arg, str) else (arg or {}).get("column") if isinstance(arg, dict) else None
        if col is not None and col not in df.columns:
            return f"{kind}({col})", f"column '{col}' doesn't exist. Columns: {', '.join(map(str, df.columns))}"
        label = f"{kind}({col})" if col else kind
        if kind == "not_null":
            bad = int(df[col].isna().sum() + (df[col].astype("string").str.strip() == "").sum())
            return label, f"{bad} empty value(s)" if bad else ""
        if kind == "unique":
            bad = int(df[col].dropna().duplicated().sum())
            return label, f"{bad} duplicate value(s)" if bad else ""
        if kind == "accepted_values":
            allowed = {str(v) for v in arg["values"]}
            bad = sorted({str(v) for v in df[col].dropna()} - allowed)
            return label, f"unexpected values {bad[:10]}" if bad else ""
        if kind == "range":
            s = pd.to_numeric(df[col], errors="coerce")
            bad = int(((s < arg["min"]) if "min" in arg else False).sum() + ((s > arg["max"]) if "max" in arg else False).sum())
            return label, f"{bad} value(s) outside [{arg.get('min', '-∞')}, {arg.get('max', '∞')}]" if bad else ""
        if kind == "row_count":
            n, lo, hi = len(df), (arg or {}).get("min", 0), (arg or {}).get("max")
            return label, f"{n} rows; expected ≥ {lo}" + (f" and ≤ {hi}" if hi is not None else "") if n < lo or (hi is not None and n > hi) else ""
        if kind == "max_quarantine_pct":
            if quarantined is None:
                return label, ""   # only meaningful right after a run
            pct = 100 * quarantined / max(1, quarantined + len(df))
            return label, f"{pct:.1f}% of rows quarantined (limit {arg}%)" if pct > float(arg) else ""
        return label, f"unknown test {kind}"

    # ------------------------------------------------------------------ run
    def execute(self, command: str = "build", selectors: list[str] | None = None, log=print) -> bool:
        """command: run (models only), test (tests only, on saved targets), build (run + test, stop downstream on failure)."""
        built: dict[str, pd.DataFrame] = {}
        failed: set[str] = set()
        self.results = []
        ok = True

        def dataset(n: str) -> pd.DataFrame:
            if n in built:
                return built[n]
            if n in self.sources:
                return self.read_source(n)
            if n in self.models:
                return self.read_target(n)
            raise ProjectError(f"unknown dataset '{n}' (sources: {', '.join(self.sources)}; models: {', '.join(self.models)})")

        for n in self.select(selectors):
            m, t0 = self.models[n], time.time()
            rec = {"model": n, "status": "success", "rows": None, "quarantined": None, "target": None, "tests": [], "message": ""}
            try:
                if any(p in failed for p in self.parents(n)):
                    rec.update(status="skipped", message="an upstream model failed")
                    failed.add(n)
                    continue
                quarantined = None
                if command in ("run", "build"):
                    recipe = self._path(m["recipe"]).read_text(encoding="utf-8")
                    res = run_pipeline(dataset(m["from"]), load_recipe(recipe), get_dataset=dataset, name=n)
                    if res.error:
                        raise ProjectError(f"step {res.failed_step + 1}: {res.error}")
                    built[n], quarantined = res.df, len(res.quarantine)
                    rec.update(rows=len(res.df), quarantined=quarantined, target=self.write_target(n, res.df, res.quarantine, m["recipe"]))
                if command in ("test", "build") and m.get("tests"):
                    df = built.get(n)
                    df = self.read_target(n) if df is None else df
                    for tst in m["tests"]:
                        label, problem = self.run_test(df, tst, quarantined)
                        rec["tests"].append({"test": label, "status": "fail" if problem else "pass", "message": problem})
                    if any(x["status"] == "fail" for x in rec["tests"]):
                        rec.update(status="fail", message=f"{sum(x['status'] == 'fail' for x in rec['tests'])} test(s) failed")
            except Exception as e:   # one model failing must not stop independent models
                rec.update(status="error", message=str(e))
            finally:
                if rec["status"] in ("error", "fail"):
                    failed.add(n)
                    ok = False
                rec["seconds"] = round(time.time() - t0, 3)
                self.results.append(rec)
                log(_line(rec))
        out = self.root / "target"
        out.mkdir(exist_ok=True)
        (out / "run_results.json").write_text(json.dumps({"project": self.name, "command": command, "selected": selectors or [],
                                                          "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "success": ok,
                                                          "results": self.results}, indent=2, default=str), encoding="utf-8")
        return ok


def _line(r: dict) -> str:
    mark = {"success": "OK  ", "fail": "FAIL", "error": "ERR ", "skipped": "SKIP"}[r["status"]]
    rows = f"{r['rows']:,} rows" if r["rows"] is not None else ""
    q = f", {r['quarantined']:,} quarantined" if r["quarantined"] else ""
    tests = f"  tests {sum(t['status'] == 'pass' for t in r['tests'])}/{len(r['tests'])}" if r["tests"] else ""
    out = f"{mark} {r['model']:<30} {rows}{q}{tests}  ({r.get('seconds', 0)}s)"
    for t in r["tests"]:
        if t["status"] == "fail":
            out += f"\n       ✗ {t['test']}: {t['message']}"
    return out + (f"\n       {r['message']}" if r["message"] and r["status"] in ("error", "skipped") else "")


# ---------------------------------------------------------------------- schedulers
def schedule_snippet(kind: str, project_dir: str, python: str, cli: str, select: str = "", cron: str = "0 6 * * *") -> str:
    """A ready-to-use file for an external scheduler. Each one runs `pipeline.py build`; non-zero exit = failed run."""
    sel = f" --select {select}" if select else ""
    cmd = f'"{python}" "{cli}" build --project "{project_dir}"{sel}'
    argv = [python, cli, "build", "--project", project_dir] + (["--select", *select.split()] if select else [])
    if kind == "cron":
        return f"# crontab -e\n{cron} cd \"{project_dir}\" && {cmd} >> \"{project_dir}/target/cron.log\" 2>&1\n"
    if kind == "windows":
        m, h = cron.split()[:2]
        return (f'schtasks /Create /TN "DataClean {Path(project_dir).name}" /SC DAILY /ST {int(h):02d}:{int(m):02d} '
                f"/TR \"{cmd.replace(chr(34), chr(92) + chr(34))}\"\n")
    if kind == "airflow":
        return f'''from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG("dataclean_{Path(project_dir).name}", schedule="{cron}", start_date=datetime(2026, 1, 1), catchup=False,
         tags=["dataclean"]) as dag:
    BashOperator(task_id="build", bash_command={cmd!r}, retries=1)
'''
    if kind == "dagster":
        ident = re.sub(r"\W", "_", Path(project_dir).name)
        return f'''import subprocess
from dagster import Definitions, ScheduleDefinition, job, op


@op
def dataclean_build():
    subprocess.run({argv!r}, check=True)


@job
def dataclean_{ident}():
    dataclean_build()


defs = Definitions(jobs=[dataclean_{ident}],
                   schedules=[ScheduleDefinition(job=dataclean_{ident}, cron_schedule="{cron}")])
'''
    if kind == "prefect":
        return f'''import subprocess
from prefect import flow, task


@task(retries=1)
def build():
    subprocess.run({argv!r}, check=True)


@flow(name="dataclean-{Path(project_dir).name}")
def dataclean():
    build()


if __name__ == "__main__":
    dataclean.serve(name="daily", cron="{cron}")
'''
    if kind == "github":
        return f'''# .github/workflows/dataclean.yml  (project folder committed to the repo; secrets as env vars)
name: DataClean pipeline
on:
  schedule: [{{cron: "{cron}"}}]
  workflow_dispatch:
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {{python-version: "3.12"}}
      - run: pip install -r requirements.txt
      - run: python pipeline.py build --project {Path(project_dir).name}{sel}
        # env: {{CRM_DB_URL: "${{{{ secrets.CRM_DB_URL }}}}"}}
      - uses: actions/upload-artifact@v4
        if: always()
        with: {{name: run_results, path: {Path(project_dir).name}/target/run_results.json}}
'''
    raise ProjectError(f"scheduler must be one of cron, windows, airflow, dagster, prefect, github")


def add_model(project_dir: str | Path, model: str, source_name: str, source: dict, recipe_text: str,
              target: dict | None, tests: list | None = None) -> Path:
    """Create or update a project with one model (used by the app's "Add to pipeline").
    shortcut: rewriting the YAML drops comments in the file; switch to ruamel.yaml if people hand-edit heavily."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", model or ""):
        raise ProjectError("model name: letters, digits and _ only, starting with a letter")
    d = Path(project_dir)
    (d / "recipes").mkdir(parents=True, exist_ok=True)
    f = d / PROJECT_FILE
    cfg = (yaml.safe_load(f.read_text(encoding="utf-8")) if f.exists() else None) or {"name": d.resolve().name}
    cfg.setdefault("sources", {})
    cfg.setdefault("models", {})
    if source_name in cfg["models"]:
        source_name, source = source_name, None        # building on another model: nothing to add
    elif source:
        cfg["sources"][source_name] = source
    (d / "recipes" / f"{model}.json").write_text(recipe_text, encoding="utf-8")
    cfg["models"][model] = {"from": source_name, "recipe": f"recipes/{model}.json",
                            **({"target": target} if target else {}), **({"tests": tests} if tests else {})}
    f.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    Project.load(d)   # fail loudly if the result is invalid
    return f
