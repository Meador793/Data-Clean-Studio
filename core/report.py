"""Cleaning log, data-quality report and Excel export (guide output contract R11)."""
from __future__ import annotations

import io
from datetime import datetime

import pandas as pd

EXCEL_MAX_ROWS = 1_048_575


def _md_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_none_\n"
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in r) + " |")
    return "\n".join(lines) + "\n"


def log_frame(log: list[dict]) -> pd.DataFrame:
    if not log:
        return pd.DataFrame(columns=["step", "operation", "detail", "rows_before", "rows_after", "rows_quarantined",
                                     "cols_before", "cols_after", "nulls_before", "nulls_after", "warnings", "note"])
    df = pd.DataFrame(log)
    df["warnings"] = df["warnings"].map(lambda w: "; ".join(w) if w else "")
    return df


def cleaning_log_md(name: str, source: str, domain: str, analysis: str, log: list[dict], before: dict, after: dict,
                    quarantine: pd.DataFrame, open_items: list[str], score_before: float, score_after: float) -> str:
    lf = log_frame(log)
    t = lf[["step", "operation", "detail", "rows_before", "rows_after", "rows_quarantined", "nulls_before",
            "nulls_after", "warnings", "note"]] if not lf.empty else lf
    reasons = quarantine["_reject_reason"].value_counts().rename_axis("reason").reset_index(name="rows") \
        if len(quarantine) and "_reject_reason" in quarantine else pd.DataFrame()
    return f"""# Cleaning Log — {name} — {datetime.now():%Y-%m-%d %H:%M}

**Source:** {source}
**Role / rules applied:** {domain}
**Analysis type:** {analysis}
**Raw data:** unchanged (every step re-runs from the raw snapshot)

## Before / after
| | Rows | Columns | Duplicate rows | Null cells % | Quality score |
|---|---|---|---|---|---|
| Before | {before.get('rows', 0):,} | {before.get('columns', 0)} | {before.get('duplicate_rows', 0):,} | {before.get('null_cells_pct', 0)} | {score_before} |
| After | {after.get('rows', 0):,} | {after.get('columns', 0)} | {after.get('duplicate_rows', 0):,} | {after.get('null_cells_pct', 0)} | {score_after} |

## Applied steps
{_md_table(t)}
## Quarantined rows ({len(quarantine):,})
{_md_table(reasons)}
## Open questions and escalations
{chr(10).join('- ' + o for o in open_items) if open_items else '- none'}

## Assumptions
- Fitted values (medians, outlier bounds) were computed on the data loaded in this session and stored in the recipe.
- Quarantined rows are kept in the quarantine output with a reason code; nothing was silently dropped.

_Reproduce: `python run_recipe.py recipe.json <raw input> <output>`_
"""


def excel_bytes(clean: pd.DataFrame, log: list[dict], quarantine: pd.DataFrame, prof_before: pd.DataFrame,
                prof_after: pd.DataFrame, recipe: str) -> tuple[bytes, list[str]]:
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    notes = []
    sheets = {"Clean data": clean, "Cleaning log": log_frame(log), "Quarantine": quarantine,
              "Profile before": prof_before, "Profile after": prof_after,
              "Recipe": pd.DataFrame({"recipe_json": recipe.splitlines()})}
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in sheets.items():
            df = df.copy()
            if len(df) > EXCEL_MAX_ROWS:
                notes.append(f"'{name}' truncated to {EXCEL_MAX_ROWS:,} rows (Excel limit). Use CSV/Parquet for the full data.")
                df = df.head(EXCEL_MAX_ROWS)
            for c in df.columns:                      # Excel can't store tz-aware datetimes
                if pd.api.types.is_datetime64_any_dtype(df[c]) and getattr(df[c].dt, "tz", None) is not None:
                    df[c] = df[c].dt.tz_convert("UTC").dt.tz_localize(None)
                elif pd.api.types.is_object_dtype(df[c]):
                    df[c] = df[c].map(lambda v: str(v) if isinstance(v, (list, dict, set)) else v)
            df.to_excel(xw, sheet_name=name, index=False)
            ws = xw.sheets[name]
            head_fill = PatternFill("solid", fgColor="DDE7E2")
            for cell in ws[1]:
                cell.font = Font(name="Arial", bold=True)
                cell.fill = head_fill
                cell.alignment = Alignment(vertical="center")
            for row in ws.iter_rows(min_row=2, max_row=min(ws.max_row, 5000)):
                for cell in row:
                    cell.font = Font(name="Arial")
            ws.freeze_panes = "A2"
            if ws.max_row > 1 and ws.max_column:
                ws.auto_filter.ref = ws.dimensions
            for i, c in enumerate(df.columns, 1):
                width = min(max([len(str(c))] + [len(str(v)) for v in df[c].head(200).tolist()]) + 2, 60)
                ws.column_dimensions[get_column_letter(i)].width = width
    return buf.getvalue(), notes
