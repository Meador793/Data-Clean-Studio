"""Column profiling (guide 01_triage_and_profiling + explore-data quality framework)."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .steps import NA_TOKENS, _text, is_text, parse_number_text

PROFILE_SAMPLE = 300_000
EMAIL = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
PHONE = re.compile(r"^\+?[\d\s().-]{10,16}$")
SSN = re.compile(r"^\d{3}-\d{2}-\d{4}$")
CARD = re.compile(r"^(?:\d[ -]?){13,19}$")
DATE_LIKE = re.compile(r"^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}( \d{1,2}:\d{2}(:\d{2})?)?$|^\d{4}-\d{2}-\d{2}T")
NUM_SENTINELS = [-999999, -99999, -9999, -999, -99, -9, 999, 9999, 99999, 999999]
DATE_SENTINELS = ["1900-01-01", "1970-01-01", "1899-12-30", "9999-12-31", "0001-01-01", "2099-12-31"]


def completeness_band(null_pct: float) -> str:
    if null_pct < 1:
        return "complete"
    if null_pct < 5:
        return "mostly complete"
    if null_pct < 20:
        return "incomplete"
    return "sparse"


def classify(name: str, s: pd.Series, n_unique: int, n: int) -> str:
    low = str(name).lower()
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "temporal"
    if re.search(r"(^|_|\b)(id|key|code|number|no|num|sku|zip|postal|account|acct|uuid|guid)($|_|\b)", low):
        return "identifier"
    if pd.api.types.is_numeric_dtype(s):
        return "metric" if n_unique > 10 else "dimension"
    if n and n_unique / max(n, 1) > 0.5 and n_unique > 50:
        return "text"
    return "dimension"


def profile(df: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Return (dataset summary, per-column profile)."""
    sampled = len(df) > PROFILE_SAMPLE
    d = df.sample(PROFILE_SAMPLE, random_state=0) if sampled else df
    n = len(d)
    rows = []
    for c in d.columns:
        s = d[c]
        nn = s.dropna()
        try:
            n_unique = int(nn.nunique())
        except TypeError:   # unhashable (lists/dicts from JSON)
            n_unique = int(nn.astype(str).nunique())
        r = {"column": c, "dtype": str(s.dtype), "null_pct": round(float(s.isna().mean() * 100), 2) if n else 0.0,
             "n_unique": n_unique, "unique_ratio": round(n_unique / max(len(nn), 1), 4)}
        r["role"] = classify(c, s, n_unique, n)
        r["completeness"] = completeness_band(r["null_pct"])
        try:
            vc = nn.astype(str).value_counts().head(5)
            r["top_values"] = ", ".join(f"{k} ({v})" for k, v in vc.items())
            r["top_share"] = round(float(vc.iloc[0] / max(len(nn), 1)), 4) if len(vc) else 0.0
        except Exception:
            r["top_values"], r["top_share"] = "", 0.0
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s) and len(nn):
            q = nn.quantile([0, .01, .25, .5, .75, .99, 1]).tolist()
            r.update(min=q[0], p1=q[1], p25=q[2], median=q[3], p75=q[4], p99=q[5], max=q[6],
                     mean=float(nn.mean()), std=float(nn.std()) if len(nn) > 1 else 0.0,
                     zeros=int((nn == 0).sum()), negatives=int((nn < 0).sum()),
                     skew=float(nn.skew()) if len(nn) > 2 else 0.0)
        elif pd.api.types.is_datetime64_any_dtype(s) and len(nn):
            r.update(min=str(nn.min()), max=str(nn.max()))
        elif is_text(s) and len(nn):
            t = _text(nn)
            lens = t.str.len()
            stripped = t.str.strip()
            low = stripped.str.lower()
            r.update(min_len=int(lens.min()), max_len=int(lens.max()),
                     ws_issues=int((t != stripped).sum() + t.str.contains(r"\s{2,}", regex=True).sum()),
                     blank=int((stripped == "").sum()),
                     null_tokens=int(low.isin(set(NA_TOKENS) - {""}).sum()),
                     invisible=int(t.str.contains("[\u00a0\u200b-\u200d\ufeff]", regex=True).sum()),
                     mojibake=int(t.str.contains("Ã.|â€|Â", regex=True).sum()))
            sample = stripped[(stripped != "") & ~low.isin(NA_TOKENS)].head(5000)
            if len(sample):
                nums = parse_number_text(sample)
                r["numeric_share"] = round(float(nums.notna().mean()), 4)
                r["currency_like"] = int(sample.str.contains(r"[$€£¥₹,%()]", regex=True).sum())
                r["date_share"] = round(float(sample.str.match(DATE_LIKE).mean()), 4)
                r["bool_share"] = round(float(sample.str.lower().isin(
                    {"true", "false", "yes", "no", "y", "n", "t", "f"}).mean()), 4)
                r["email_share"] = round(float(sample.str.match(EMAIL).mean()), 4)
                r["phone_share"] = round(float(sample.str.match(PHONE).mean()) * (r["date_share"] < .5) * (r["numeric_share"] < 1), 4)
                r["ssn_share"] = round(float(sample.str.match(SSN).mean()), 4)
                r["card_share"] = round(float(sample.str.match(CARD).mean()), 4)
                types = nn.head(5000).map(lambda v: type(v).__name__).value_counts()
                r["mixed_types"] = ", ".join(types.index) if len(types) > 1 else ""
                r["case_variants"] = int(n_unique - low.nunique()) if n_unique <= 5000 else 0
        rows.append(r)
    prof = pd.DataFrame(rows)
    try:
        dup_rows = int(d.duplicated().sum())
    except TypeError:
        dup_rows = int(d.astype(str).duplicated().sum())
    summary = {"rows": len(df), "columns": df.shape[1], "profiled_rows": n, "sampled": sampled,
               "duplicate_rows": dup_rows, "blank_rows": int(d.isna().all(axis=1).sum()),
               "null_cells_pct": round(float(d.isna().mean().mean() * 100), 2) if n and d.shape[1] else 0.0,
               "memory_mb": round(df.memory_usage(deep=True).sum() / 1e6, 1),
               "roles": prof["role"].value_counts().to_dict() if len(prof) else {}}
    return summary, prof


def quality_score(summary: dict, prof: pd.DataFrame) -> float:
    """0–100 headline: completeness, uniqueness, validity (format issues)."""
    if prof.empty:
        return 100.0
    completeness = 100 - float(prof["null_pct"].mean())
    uniq = 100 - 100 * summary["duplicate_rows"] / max(summary["profiled_rows"], 1)
    issues = 0
    for col in ("ws_issues", "null_tokens", "invisible", "mojibake"):
        if col in prof:
            issues += prof[col].fillna(0).sum()
    validity = 100 - min(100.0, 100 * issues / max(summary["profiled_rows"] * len(prof), 1) * 5)
    return round(0.5 * completeness + 0.25 * uniq + 0.25 * validity, 1)


def numeric_sentinels(s: pd.Series) -> list[tuple[float, int]]:
    if not pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
        return []
    nn = s.dropna()
    if len(nn) < 20:
        return []
    found = []
    med, iqr = nn.median(), nn.quantile(.75) - nn.quantile(.25)
    for v in NUM_SENTINELS:
        cnt = int((nn == v).sum())
        if cnt >= max(2, 0.002 * len(nn)) and (abs(v - med) > 5 * (iqr or 1)):
            found.append((v, cnt))
    return found


def date_sentinels(s: pd.Series) -> list[tuple[str, int]]:
    if pd.api.types.is_datetime64_any_dtype(s):
        t = s.dropna().dt.strftime("%Y-%m-%d")
    elif is_text(s):
        t = _text(s.dropna()).str.strip().str[:10]
    else:
        return []
    vc = t.value_counts()
    return [(d, int(vc[d])) for d in DATE_SENTINELS if d in vc.index]


def near_duplicate_labels(s: pd.Series, threshold: int = 88, max_unique: int = 400) -> list[list[str]]:
    """Fuzzy groups of category labels (Power Query fuzzy grouping)."""
    try:
        from rapidfuzz import fuzz, process
    except ImportError:
        return []
    vals = _text(s.dropna()).str.strip()
    vc = vals.value_counts()
    if len(vc) < 2 or len(vc) > max_unique:
        return []
    labels = list(vc.index)
    norm = {v: re.sub(r"[^0-9a-z]", "", v.lower()) for v in labels}
    used, groups = set(), []
    for v in labels:                      # most frequent first -> it becomes the canonical value
        if v in used:
            continue
        grp = [v]
        # dict choices -> results are (normalized text, score, original label)
        for _, score, label in process.extract(norm[v], {k: norm[k] for k in labels if k not in used and k != v},
                                               scorer=fuzz.ratio, limit=None, score_cutoff=threshold):
            grp.append(label)
        if len(grp) > 1:
            used.update(grp)
            groups.append(grp)
    return groups


def health_check(df: pd.DataFrame) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    """Missing values (real + disguised) and outliers, run automatically when data is loaded.

    Missing: real nulls, blank text, null tokens ('N/A', '#N/A', '-'...), numeric sentinels (-999...), placeholder dates.
    Outliers: per numeric column (including numbers stored as text), Tukey fences 1.5x / 3x IQR and robust z (MAD) > 3.5.
    """
    d = df.sample(PROFILE_SAMPLE, random_state=0) if len(df) > PROFILE_SAMPLE else df
    n = max(len(d), 1)
    miss, outl = [], []
    for c in d.columns:
        s = d[c]
        nulls = int(s.isna().sum())
        blank = tokens = 0
        if is_text(s):
            low = _text(s).str.strip().str.lower()
            blank = int((low == "").sum())
            tokens = int(low.isin(set(NA_TOKENS) - {""}).sum())
        sentinels = sum(cnt for _, cnt in numeric_sentinels(s)) + sum(cnt for _, cnt in date_sentinels(s))
        total = nulls + blank + tokens + sentinels
        if total:
            miss.append({"column": c, "missing_%": round(100 * total / n, 2), "empty": nulls, "blank_text": blank,
                         "null_tokens": tokens, "sentinels": sentinels})
        nums = s if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s) else None
        if nums is None and is_text(s):
            parsed = parse_number_text(s)
            if parsed.notna().sum() >= 0.9 * max(s.notna().sum() - tokens - blank, 1) and parsed.notna().sum() >= 10:
                nums = parsed
        if nums is None:
            continue
        v = nums.dropna().astype(float)
        if len(v) < 10 or v.nunique() < 5:
            continue
        q1, q3 = v.quantile([.25, .75])
        iqr = q3 - q1
        med = v.median()
        mad = (v - med).abs().median() * 1.4826
        mild = int(((v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)).sum()) if iqr else 0
        extreme = ((v < q1 - 3 * iqr) | (v > q3 + 3 * iqr)) if iqr else pd.Series(False, index=v.index)
        robust = int(((v - med).abs() / mad > 3.5).sum()) if mad else 0
        if mild or robust:
            ex = v[extreme].sort_values(key=lambda x: (x - med).abs(), ascending=False).head(3)
            outl.append({"column": c, "outliers_%": round(100 * max(mild, robust) / len(v), 2), "beyond_1.5_IQR": mild,
                         "beyond_3_IQR": int(extreme.sum()), "robust_z_gt_3.5": robust,
                         "normal_range": f"{q1 - 1.5 * iqr:,.4g} to {q3 + 1.5 * iqr:,.4g}",
                         "most_extreme": ", ".join(f"{x:,.4g}" for x in ex), "stored_as_text": not pd.api.types.is_numeric_dtype(s)})
    m = pd.DataFrame(miss, columns=["column", "missing_%", "empty", "blank_text", "null_tokens", "sentinels"])
    o = pd.DataFrame(outl, columns=["column", "outliers_%", "beyond_1.5_IQR", "beyond_3_IQR", "robust_z_gt_3.5",
                                    "normal_range", "most_extreme", "stored_as_text"])
    summary = {"rows_checked": len(d), "missing_cells": int(m[["empty", "blank_text", "null_tokens", "sentinels"]].sum().sum()),
               "disguised_missing": int(m[["blank_text", "null_tokens", "sentinels"]].sum().sum()),
               "columns_with_missing": len(m), "columns_with_outliers": len(o),
               "extreme_outliers": int(o["beyond_3_IQR"].sum()) if len(o) else 0}
    return summary, m.sort_values("missing_%", ascending=False), o.sort_values("outliers_%", ascending=False)
