"""Run DataClean pipelines like dbt: cleaning recipes as models in a DAG, with data tests, for any scheduler.

    python pipeline.py init my_project                      # starter project using the sample data
    python pipeline.py ls      --project my_project          # models in run order
    python pipeline.py run     --project my_project [--select +customers_clean]
    python pipeline.py test    --project my_project          # tests on saved outputs
    python pipeline.py build   --project my_project          # run + test; downstream stops on failure
    python pipeline.py schedule airflow --project my_project --cron "0 6 * * *"
                               # cron | windows | airflow | dagster | prefect | github

Exit codes: 0 success, 1 a model or test failed, 2 the project file is invalid.
Results: <project>/target/run_results.json. Selectors: name, +name (and upstream), name+ (and downstream).
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core.pipeline import PROJECT_FILE, Project, ProjectError, schedule_snippet  # noqa: E402

STARTER = """name: {name}
sources:
  raw_customers: {{file: data/messy_customers.csv}}
  # warehouse: {{url: "${{WAREHOUSE_URL}}", table: customers, schema: public}}   # passwords come from env vars

models:
  customers_clean:
    from: raw_customers
    recipe: recipes/customers_clean.json      # export one from the app: Export & report → Recipe (.json)
    target: {{file: out/customers_clean.parquet}}
    tests:
      - row_count: {{min: 1}}
      - max_quarantine_pct: 20
"""

STARTER_RECIPE = """{"version": 1, "steps": [
  {"op": "trim", "params": {"columns": []}},
  {"op": "standardize_nulls", "params": {"columns": []}},
  {"op": "remove_duplicates", "params": {"columns": []}}
]}"""


def main():
    for stream in (sys.stdout, sys.stderr):   # Windows consoles and scheduler logs default to cp1252, which can't print ✗ or →
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("folder")
    for c in ("ls", "run", "test", "build"):
        p = sub.add_parser(c)
        p.add_argument("--project", default=".")
        p.add_argument("--select", "-s", nargs="*")
    s = sub.add_parser("schedule")
    s.add_argument("scheduler", choices=["cron", "windows", "airflow", "dagster", "prefect", "github"])
    s.add_argument("--project", default=".")
    s.add_argument("--select", default="")
    s.add_argument("--cron", default="0 6 * * *", help="minute hour day month weekday (default 06:00 daily)")
    a = ap.parse_args()

    try:
        if a.cmd == "init":
            d = Path(a.folder)
            if (d / PROJECT_FILE).exists():
                sys.exit(f"{d / PROJECT_FILE} already exists")
            for sub_dir in ("data", "recipes", "out"):
                (d / sub_dir).mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "samples" / "messy_customers.csv", d / "data")
            (d / "recipes" / "customers_clean.json").write_text(STARTER_RECIPE, encoding="utf-8")
            (d / PROJECT_FILE).write_text(STARTER.format(name=d.resolve().name), encoding="utf-8")
            print(f"Created {d / PROJECT_FILE}. Try: python pipeline.py build --project {d}")
            return
        proj = Project.load(a.project)
        if a.cmd == "ls":
            for n in proj.select(a.select):
                m = proj.models[n]
                print(f"{n:<30} from {m['from']:<24} → {(m.get('target') or {}).get('file') or (m.get('target') or {}).get('table') or '-'}")
            return
        if a.cmd == "schedule":
            print(schedule_snippet(a.scheduler, str(proj.root), sys.executable, str(ROOT / "pipeline.py"), a.select, a.cron))
            return
        ok = proj.execute(a.cmd, a.select)
        print(f"\n{'Done' if ok else 'Finished with failures'}. Results: {proj.root / 'target' / 'run_results.json'}")
        sys.exit(0 if ok else 1)
    except ProjectError as e:
        print(f"Project error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
