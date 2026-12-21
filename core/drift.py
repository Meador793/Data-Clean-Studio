"""Compare a dataset against a reference (ML drift guide: PSI by reference quantiles, KS, schema/null/category drift)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .steps import _text

EPS = 1e-4


def psi(ref: np.ndarray, cur: np.ndarray) -> float:
    ref = np.clip(ref, EPS, None)
    cur = np.clip(cur, EPS, None)
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def _num_psi(r: pd.Series, c: pd.Series, bins: int = 10) -> float:
    edges = np.unique(np.quantile(r, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    rh = np.histogram(r, edges)[0] / max(len(r), 1)
    ch = np.histogram(c, edges)[0] / max(len(c), 1)
    return psi(rh, ch)


def _cat_psi(r: pd.Series, c: pd.Series, top: int = 30) -> tuple[float, float]:
    rv = r.value_counts(normalize=True)
    keep = list(rv.index[:top])
    cv = c.value_counts(normalize=True)
    rr = np.array([rv.get(k, 0) for k in keep] + [rv.drop(keep, errors="ignore").sum()])
    cc = np.array([cv.get(k, 0) for k in keep] + [cv.drop(keep, errors="ignore").sum()])
    unseen = float(cv[~cv.index.isin(rv.index)].sum())
    return psi(rr, cc), unseen


def status(v: float) -> str:
    return "stable" if v < 0.1 else "moderate" if v < 0.25 else "significant"


def compare(ref: pd.DataFrame, cur: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    schema = {"added": [c for c in cur.columns if c not in ref.columns],
              "removed": [c for c in ref.columns if c not in cur.columns],
              "type_changed": [(c, str(ref[c].dtype), str(cur[c].dtype)) for c in ref.columns
                               if c in cur.columns and str(ref[c].dtype) != str(cur[c].dtype)]}
    rows = []
    for c in [c for c in ref.columns if c in cur.columns]:
        r, k = ref[c], cur[c]
        row = {"column": c, "ref_null_%": round(r.isna().mean() * 100, 2), "cur_null_%": round(k.isna().mean() * 100, 2)}
        if pd.api.types.is_numeric_dtype(r) and pd.api.types.is_numeric_dtype(k) and not pd.api.types.is_bool_dtype(r):
            rn, kn = r.dropna().astype(float), k.dropna().astype(float)
            row["kind"] = "numeric"
            row["psi"] = round(_num_psi(rn.values, kn.values), 4) if len(rn) > 10 and len(kn) > 10 else None
            row["ref_mean"], row["cur_mean"] = (round(float(rn.mean()), 4) if len(rn) else None,
                                                round(float(kn.mean()), 4) if len(kn) else None)
            try:
                from scipy.stats import ks_2samp
                row["ks_p"] = round(float(ks_2samp(rn, kn).pvalue), 4) if len(rn) > 10 and len(kn) > 10 else None
            except ImportError:
                row["ks_p"] = None
            row["unseen_cat_%"] = None
        else:
            row["kind"] = "categorical"
            p, unseen = _cat_psi(_text(r).dropna(), _text(k).dropna())
            row["psi"], row["unseen_cat_%"] = round(p, 4), round(unseen * 100, 2)
            row["ref_mean"] = row["cur_mean"] = row["ks_p"] = None
        row["null_rate_change_pp"] = round(row["cur_null_%"] - row["ref_null_%"], 2)
        row["status"] = status(row["psi"] or 0)
        if abs(row["null_rate_change_pp"]) > 5:
            row["status"] = "significant" if abs(row["null_rate_change_pp"]) > 15 else max(row["status"], "moderate",
                                                                                          key=["stable", "moderate", "significant"].index)
        rows.append(row)
    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values("psi", ascending=False, na_position="last")
    return out, schema
