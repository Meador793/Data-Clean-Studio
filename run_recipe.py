"""Re-run a saved recipe on raw data from the command line (reproducibility, guide rule R11).

    python run_recipe.py recipe.json raw_input.csv cleaned_output.csv [--quarantine rejects.csv]

Input: any file type the app reads (CSV, Excel, JSON, Parquet). Output type follows the extension
(.csv, .xlsx, .parquet, .json). Merge/append steps are not supported here (they need other datasets).
"""
import argparse
import sys
from pathlib import Path

from core.sources import read_file
from core.steps import load_recipe, run_pipeline


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recipe")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--quarantine", help="where to write quarantined rows")
    ap.add_argument("--sheet", help="Excel sheet name (default: first)")
    a = ap.parse_args()
    steps = load_recipe(Path(a.recipe).read_text(encoding="utf-8"))
    frames = read_file(Path(a.input).name, Path(a.input).read_bytes(), sheet=a.sheet)
    raw = next(iter(frames.values()))
    res = run_pipeline(raw, steps)
    for entry in res.log:
        print(f"step {entry['step']:>2} {entry['operation']:<35} {entry['rows_before']:>9,} → {entry['rows_after']:>9,} rows"
              + (f"  ⚠ {'; '.join(entry['warnings'])}" if entry["warnings"] else ""))
    if res.error:
        print(f"FAILED at step {res.failed_step + 1}: {res.error}", file=sys.stderr)
        sys.exit(1)
    out = Path(a.output)
    write = {".csv": lambda df, p: df.to_csv(p, index=False), ".xlsx": lambda df, p: df.to_excel(p, index=False),
             ".parquet": lambda df, p: df.to_parquet(p, index=False),
             ".json": lambda df, p: df.to_json(p, orient="records", date_format="iso")}.get(out.suffix.lower())
    if write is None:
        sys.exit(f"Unsupported output type {out.suffix}")
    write(res.df, out)
    if a.quarantine and len(res.quarantine):
        res.quarantine.to_csv(a.quarantine, index=False)
    print(f"Wrote {len(res.df):,} rows to {out}; {len(res.quarantine):,} rows quarantined.")


if __name__ == "__main__":
    main()
