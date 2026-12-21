"""Cleaning operations (Power Query / Excel style) and the Applied Steps pipeline.

Rules from the guides baked in here:
- Raw data is never modified: every run starts from a copy of raw.
- Bad rows go to quarantine with a reason code instead of being silently dropped.
- Learned parameters (median, outlier bounds) are fitted once when the step is added
  and stored in the step, so the recipe is reproducible and can compile to SQL.
- Any step that removes more than 1% of rows raises a warning (guide rule R2).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd

NA_TOKENS = ["", "na", "n/a", "null", "none", "nan", "-", "--", "?", ".", "unknown",
             "tbd", "#n/a", "#value!", "#div/0!", "#ref!", "#name?", "#null!", "#num!",
             "missing", "not available", "nil", "undefined"]
TRUE_TOKENS = {"true", "t", "yes", "y", "1", "on"}
FALSE_TOKENS = {"false", "f", "no", "n", "0", "off"}
ROW_LOSS_WARN = 0.01


class StepError(Exception):
    pass


def is_text(s: pd.Series) -> bool:
    return pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)


def _cols(p: dict, key: str = "columns") -> list[str]:
    v = p.get(key) or []
    return [v] if isinstance(v, str) else list(v)


def _need(df: pd.DataFrame, cols: list[str]):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise StepError(f"Column(s) not found: {', '.join(map(str, missing))}")


def isnull(v) -> bool:
    return v is None or v is pd.NA or v is pd.NaT or (isinstance(v, float) and v != v)


def _text(s: pd.Series) -> pd.Series:
    """Object-dtype string view that keeps nulls as None (pandas 3 would otherwise infer str dtype)."""
    return pd.Series([None if isnull(v) else str(v) for v in s], index=s.index, dtype="object")


def _quarantine(df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
    q = df[mask].copy()
    q["_reject_reason"] = reason
    return q


@dataclass
class P:
    name: str
    kind: str          # column, columns, str, int, float, bool, choice, dataset, json, text
    default: Any = None
    label: str = ""
    options: list | None = None
    help: str = ""


@dataclass
class Op:
    key: str
    label: str
    category: str
    help: str
    params: list[P]
    fn: Callable
    fit: Callable | None = None
    sql: str | None = None   # name of the SQL compiler in sqlgen; None = in-app only


OPS: dict[str, Op] = {}


def op(key, label, category, help, params, fit=None, sql=None):
    def deco(fn):
        OPS[key] = Op(key, label, category, help, params, fn, fit, sql)
        return fn
    return deco


CMP = ["equals", "not equals", ">", ">=", "<", "<=", "contains", "not contains",
       "starts with", "ends with", "is null", "is not null", "in list", "matches regex"]


def compare(s: pd.Series, oper: str, value) -> pd.Series:
    if oper == "is null":
        return s.isna()
    if oper == "is not null":
        return s.notna()
    if oper in ("contains", "not contains", "starts with", "ends with", "matches regex"):
        t = _text(s).fillna("")
        v = str(value)
        m = {"contains": lambda: t.str.contains(v, regex=False),
             "not contains": lambda: ~t.str.contains(v, regex=False),
             "starts with": lambda: t.str.startswith(v),
             "ends with": lambda: t.str.endswith(v),
             "matches regex": lambda: t.str.contains(v, regex=True)}[oper]()
        return m.astype(bool) & (s.notna() if oper != "not contains" else True)
    if oper == "in list":
        items = [x.strip() for x in str(value).split(",")]
        return _text(s).isin(items)
    if pd.api.types.is_numeric_dtype(s):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise StepError(f"'{value}' is not a number, but the column is numeric")
    elif pd.api.types.is_datetime64_any_dtype(s):
        value = pd.Timestamp(value)
    else:
        s = _text(s)
        value = str(value)
    res = {"equals": s == value, "not equals": s != value, ">": s > value, ">=": s >= value,
           "<": s < value, "<=": s <= value}[oper]
    return res.fillna(False).astype(bool)


# ---------------------------------------------------------------- columns
@op("remove_columns", "Remove columns", "Columns", "Drop the selected columns.",
    [P("columns", "columns", [], "Columns to remove")], sql="remove_columns")
def _remove_columns(df, p, ctx):
    _need(df, _cols(p))
    return df.drop(columns=_cols(p))


@op("keep_columns", "Keep only columns", "Columns", "Keep the selected columns, in that order.",
    [P("columns", "columns", [], "Columns to keep")], sql="keep_columns")
def _keep_columns(df, p, ctx):
    _need(df, _cols(p))
    return df[_cols(p)]


@op("rename_column", "Rename column", "Columns", "Give a column a new name.",
    [P("column", "column", None, "Column"), P("new_name", "str", "", "New name")], sql="rename_column")
def _rename(df, p, ctx):
    _need(df, [p["column"]])
    if not p.get("new_name"):
        raise StepError("New name is empty")
    if p["new_name"] in df.columns and p["new_name"] != p["column"]:
        raise StepError(f"A column named '{p['new_name']}' already exists")
    return df.rename(columns={p["column"]: p["new_name"]})


def snake(name: str) -> str:
    s = unicodedata.normalize("NFKC", str(name)).strip()
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s).strip("_").lower()
    return s or "column"


def clean_names(cols) -> list[str]:
    out, seen = [], {}
    for c in cols:
        n = snake(c)
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 1
        out.append(n)
    return out


@op("clean_column_names", "Clean column names", "Columns",
    "Trim, snake_case and de-duplicate all column headers.", [], sql="clean_column_names")
def _clean_names(df, p, ctx):
    df = df.copy()
    df.columns = clean_names(df.columns)
    return df


@op("duplicate_column", "Duplicate column", "Columns", "Copy a column (e.g. keep a _raw copy before fixing).",
    [P("column", "column"), P("new_name", "str", "", "New column name (blank = <col>_raw)")],
    sql="duplicate_column")
def _dup_col(df, p, ctx):
    _need(df, [p["column"]])
    df = df.copy()
    df[p.get("new_name") or f"{p['column']}_raw"] = df[p["column"]]
    return df


@op("merge_columns", "Merge columns", "Columns", "Join several columns into one text column.",
    [P("columns", "columns", [], "Columns"), P("separator", "str", " ", "Separator"),
     P("new_name", "str", "merged", "New column name"), P("drop_originals", "bool", False, "Remove original columns")],
    sql="merge_columns")
def _merge_cols(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    parts = [_text(df[c]).fillna("") for c in cols]
    merged = parts[0]
    for part in parts[1:]:
        merged = merged + p.get("separator", "") + part
    if p.get("drop_originals"):
        df = df.drop(columns=cols)
    df[p.get("new_name") or "merged"] = merged
    return df


@op("split_column", "Split column", "Columns", "Split by delimiter or character count (Power Query: Split Column).",
    [P("column", "column"), P("mode", "choice", "delimiter", "Split by", ["delimiter", "number of characters", "delimiter into rows"]),
     P("delimiter", "str", ",", "Delimiter"), P("max_parts", "int", 2, "Max parts / characters"),
     P("drop_original", "bool", True, "Remove original column")])
def _split(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    df = df.copy()
    t = _text(df[c])
    mode = p.get("mode", "delimiter")
    if mode == "delimiter into rows":
        df[c] = t.str.split(p.get("delimiter", ","))
        df = df.explode(c, ignore_index=True)
        df[c] = df[c].map(lambda v: v.strip() if isinstance(v, str) else v)
        return df
    if mode == "number of characters":
        n = int(p.get("max_parts") or 1)
        new = pd.DataFrame({f"{c}_1": t.str[:n], f"{c}_2": t.str[n:]}, index=df.index)
    else:
        n = max(int(p.get("max_parts") or 2), 2)
        new = t.str.split(p.get("delimiter", ","), n=n - 1, expand=True, regex=False)
        new.columns = [f"{c}_{i + 1}" for i in range(new.shape[1])]
        new = new.apply(lambda s: s.str.strip())
    pos = list(df.columns).index(c)
    if p.get("drop_original", True):
        df = df.drop(columns=[c])
    else:
        pos += 1
    for i, nc in enumerate(new.columns):
        df.insert(pos + i, nc, new[nc])
    return df


@op("add_custom_column", "Add custom column", "Columns",
    "Formula over columns, e.g. `price * qty` or `revenue - cost` (pandas eval syntax).",
    [P("new_name", "str", "custom", "New column name"), P("expression", "str", "", "Formula")])
def _custom(df, p, ctx):
    if not p.get("expression"):
        raise StepError("Formula is empty")
    df = df.copy()
    try:
        df[p.get("new_name") or "custom"] = df.eval(p["expression"], engine="python")
    except Exception as e:
        raise StepError(f"Formula failed: {e}")
    return df


@op("add_conditional_column", "Add conditional column", "Columns",
    "IF column <op> value THEN x ELSE y. Prefix a result with = to use another column, e.g. =amount.",
    [P("new_name", "str", "flag", "New column name"), P("column", "column"),
     P("operator", "choice", "equals", "Operator", CMP), P("value", "str", "", "Value"),
     P("then", "str", "1", "Then"), P("else", "str", "0", "Else")], sql="add_conditional_column")
def _conditional(df, p, ctx):
    _need(df, [p["column"]])
    df = df.copy()
    m = compare(df[p["column"]], p["operator"], p.get("value"))

    def val(x):
        x = "" if x is None else str(x)
        if x.startswith("="):
            _need(df, [x[1:]])
            return df[x[1:]]
        try:
            return float(x) if "." in x else int(x)
        except ValueError:
            return x
    df[p.get("new_name") or "flag"] = np.where(m, val(p.get("then")), val(p.get("else")))
    return df


@op("add_index_column", "Add index column", "Columns", "Add a running row number.",
    [P("new_name", "str", "row_id", "Column name"), P("start", "int", 1, "Start at")])
def _index(df, p, ctx):
    df = df.copy()
    df.insert(0, p.get("new_name") or "row_id", range(int(p.get("start", 1)), int(p.get("start", 1)) + len(df)))
    return df


@op("extract_text", "Extract text", "Text", "Extract part of a text value into a new column.",
    [P("column", "column"), P("mode", "choice", "regex", "Extract",
       ["regex", "first characters", "last characters", "text before delimiter", "text after delimiter"]),
     P("pattern", "str", r"(\d+)", "Regex (first group) or delimiter"), P("count", "int", 3, "Characters"),
     P("new_name", "str", "", "New column (blank = <col>_extract)")])
def _extract(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    df = df.copy()
    t = _text(df[c])
    mode, pat, n = p.get("mode", "regex"), p.get("pattern", ""), int(p.get("count") or 1)
    if mode == "regex":
        try:
            r = t.str.extract(pat, expand=True)
        except re.error as e:
            raise StepError(f"Bad regex: {e}")
        out = r.iloc[:, 0] if r.shape[1] else t.str.extract(f"({pat})")[0]
    elif mode == "first characters":
        out = t.str[:n]
    elif mode == "last characters":
        out = t.str[-n:]
    elif mode == "text before delimiter":
        out = t.str.split(pat, n=1, regex=False).str[0]
    else:
        out = t.str.split(pat, n=1, regex=False).str[1]
    df[p.get("new_name") or f"{c}_extract"] = out
    return df


@op("date_part", "Extract date part", "Dates", "Year, month, quarter, weekday... from a date column.",
    [P("column", "column"), P("part", "choice", "year", "Part",
       ["year", "quarter", "month", "day", "weekday", "week", "date only", "hour", "month start"]),
     P("new_name", "str", "", "New column (blank = <col>_<part>)")], sql="date_part")
def _date_part(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    s = df[c]
    if not pd.api.types.is_datetime64_any_dtype(s):
        raise StepError(f"'{c}' is not a date column yet. Add a 'Change type → date' step first.")
    d = s.dt
    part = p.get("part", "year")
    out = {"year": d.year, "quarter": d.quarter, "month": d.month, "day": d.day,
           "weekday": d.dayofweek, "week": d.isocalendar().week.astype("Int64") if len(s) else d.day,
           "date only": d.normalize(), "hour": d.hour, "month start": d.to_period("M").dt.start_time
           if d.tz is None else d.tz_localize(None).dt.to_period("M").dt.start_time}[part]
    df = df.copy()
    df[p.get("new_name") or f"{c}_{part.replace(' ', '_')}"] = out
    return df


@op("convert_timezone", "Convert time zone", "Dates", "Localize naive timestamps and convert (e.g. to UTC).",
    [P("column", "column"), P("from_tz", "str", "America/New_York", "Source time zone (for naive values)"),
     P("to_tz", "str", "UTC", "Target time zone")])
def _tz(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    s = df[c]
    if not pd.api.types.is_datetime64_any_dtype(s):
        raise StepError(f"'{c}' is not a datetime column yet")
    try:
        if s.dt.tz is None:
            s = s.dt.tz_localize(p["from_tz"], ambiguous="NaT", nonexistent="NaT")
        s = s.dt.tz_convert(p["to_tz"])
    except Exception as e:
        raise StepError(f"Time zone error: {e}")
    df = df.copy()
    df[c] = s
    return df


# ---------------------------------------------------------------- text
@op("trim", "Trim whitespace", "Text", "Remove leading/trailing spaces (and optionally collapse inner runs).",
    [P("columns", "columns", [], "Columns (blank = all text columns)"), P("collapse", "bool", True, "Collapse repeated inner spaces")],
    sql="trim")
def _trim(df, p, ctx):
    cols = _cols(p) or [c for c in df.columns if is_text(df[c])]
    _need(df, cols)
    df = df.copy()
    for c in cols:
        t = _text(df[c])
        t = t.str.strip()
        if p.get("collapse", True):
            t = t.str.replace(r"\s+", " ", regex=True)
        df[c] = t
    return df


_INVISIBLE = re.compile(r"[\u00a0\u2000-\u200d\u2028\u2029\u202f\u205f\u3000\ufeff]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@op("clean_text", "Clean text", "Text",
    "Remove non-printing characters, non-breaking/zero-width spaces; optional Unicode NFKC (Power Query Text.Clean).",
    [P("columns", "columns", [], "Columns (blank = all text columns)"), P("nfkc", "bool", True, "Unicode NFKC normalize")],
    sql="clean_text")
def _clean_text(df, p, ctx):
    cols = _cols(p) or [c for c in df.columns if is_text(df[c])]
    _need(df, cols)
    df = df.copy()

    def f(v):
        if not isinstance(v, str):
            return v
        v = _INVISIBLE.sub(" ", _CONTROL.sub("", v))
        return unicodedata.normalize("NFKC", v) if p.get("nfkc", True) else v
    for c in cols:
        df[c] = _text(df[c]).map(f)
    return df


@op("change_case", "Change case", "Text", "UPPER, lower, Title or Sentence case.",
    [P("columns", "columns", []), P("case", "choice", "lower", "Case", ["lower", "UPPER", "Title", "Sentence"])],
    sql="change_case")
def _case(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    fn = {"lower": "lower", "UPPER": "upper", "Title": "title", "Sentence": "capitalize"}[p.get("case", "lower")]
    for c in cols:
        df[c] = getattr(_text(df[c]).str, fn)()
    return df


@op("replace_values", "Replace values", "Text", "Find and replace (whole cell or inside text).",
    [P("columns", "columns", []), P("find", "str", "", "Find"), P("replace", "str", "", "Replace with"),
     P("whole_cell", "bool", True, "Match entire cell"), P("case_sensitive", "bool", True, "Case sensitive")],
    sql="replace_values")
def _replace(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    find, rep = str(p.get("find", "")), p.get("replace", "")
    for c in cols:
        t = _text(df[c])
        if p.get("whole_cell", True):
            m = (t.str.lower() == find.lower()) if not p.get("case_sensitive", True) else (t == find)
            df[c] = df[c].astype("object").mask(m.fillna(False).astype(bool), rep)
        else:
            df[c] = t.str.replace(re.escape(find), str(rep), regex=True,
                                  flags=0 if p.get("case_sensitive", True) else re.I)
    return df


@op("replace_regex", "Replace by pattern (regex)", "Text", r"Regex replace, e.g. [^0-9] → '' to keep digits only.",
    [P("columns", "columns", []), P("pattern", "str", "", "Pattern"), P("replace", "str", "", "Replace with")],
    sql="replace_regex")
def _replace_regex(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    try:
        re.compile(p.get("pattern", ""))
    except re.error as e:
        raise StepError(f"Bad regex: {e}")
    df = df.copy()
    for c in cols:
        df[c] = _text(df[c]).str.replace(p.get("pattern", ""), str(p.get("replace", "")), regex=True)
    return df


@op("pad_text", "Pad with leading zeros", "Text", "Restore lost leading zeros in IDs, ZIPs, codes.",
    [P("columns", "columns", []), P("width", "int", 5, "Total width")], sql="pad_text")
def _pad(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    for c in cols:
        t = _text(df[c]).str.replace(r"\.0$", "", regex=True)
        df[c] = t.str.zfill(int(p.get("width", 5)))
    return df


_MOJIBAKE = re.compile("Ã.|â€|Â")


@op("fix_encoding", "Fix text encoding (mojibake)", "Text", "Repair text like 'CafÃ©' → 'Café' (UTF-8 read as Windows-1252).",
    [P("columns", "columns", [], "Columns (blank = all text columns)")])
def _fix_enc(df, p, ctx):
    cols = _cols(p) or [c for c in df.columns if is_text(df[c])]
    df = df.copy()

    def f(v):
        if not isinstance(v, str) or not _MOJIBAKE.search(v):
            return v
        for enc in ("cp1252", "latin-1"):
            try:
                return v.encode(enc).decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                continue
        return v
    for c in cols:
        df[c] = _text(df[c]).map(f)
    return df


@op("mask_column", "Mask / hash sensitive column", "Privacy",
    "SHA-256 hash (joinable), full redact, or keep last 4. Use for PII before sharing or AI use.",
    [P("columns", "columns", []), P("method", "choice", "sha256", "Method", ["sha256", "redact", "keep last 4"]),
     P("salt", "str", "", "Salt (sha256)")], sql="mask_column")
def _mask(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    m, salt = p.get("method", "sha256"), p.get("salt", "")
    for c in cols:
        t = _text(df[c])
        if m == "sha256":
            df[c] = t.map(lambda v: v if not isinstance(v, str) else hashlib.sha256((salt + v).encode()).hexdigest())
        elif m == "redact":
            df[c] = t.map(lambda v: v if not isinstance(v, str) else "***")
        else:
            df[c] = t.map(lambda v: v if not isinstance(v, str) else "*" * max(len(v) - 4, 0) + v[-4:])
    return df


# ---------------------------------------------------------------- types
def parse_number_text(t: pd.Series, european: bool = False, percent: bool = True) -> pd.Series:
    s = _text(t).fillna("").str.strip()
    neg = s.str.match(r"^\(.*\)$") | s.str.endswith("-")
    pct = s.str.endswith("%")
    s = s.str.replace(r"[()\s$€£¥₹%]|USD|EUR|GBP|CAD|AUD", "", regex=True).str.rstrip("-")
    if european:
        s = s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    else:
        s = s.str.replace(",", "", regex=False)
    out = pd.to_numeric(s.where(s != "", None), errors="coerce")
    out = out.where(~neg, -out)
    if percent:
        out = out.where(~pct, out / 100)
    return out


def convert(s: pd.Series, to: str, fmt: str = "", dayfirst: bool = False, european: bool = False) -> pd.Series:
    if to == "text":
        return _text(s)
    if to in ("integer", "decimal"):
        out = s if pd.api.types.is_numeric_dtype(s) else parse_number_text(s, european)
        if to == "integer":
            whole = out.isna() | (out == out.round())
            out = out.where(whole)        # non-whole numbers become failures, not silent truncation
            return out.astype("Int64")
        return out.astype("float64")
    if to in ("date", "datetime"):
        if pd.api.types.is_datetime64_any_dtype(s):
            out = s
        else:
            t = _text(s)
            try:
                out = pd.to_datetime(t, format=fmt or "mixed", dayfirst=dayfirst, errors="coerce")
            except (ValueError, TypeError):
                out = pd.to_datetime(t, errors="coerce", dayfirst=dayfirst)
        return out.dt.normalize() if to == "date" else out
    if to == "boolean":
        low = _text(s).str.strip().str.lower()
        return low.map(lambda v: True if v in TRUE_TOKENS else False if v in FALSE_TOKENS else None).astype("boolean")
    if to == "category":
        return s.astype("category")
    raise StepError(f"Unknown type {to}")


@op("change_type", "Change type (safe cast)", "Types",
    "Convert to number/date/boolean/text. Values that fail are quarantined or flagged, never silently lost.",
    [P("columns", "columns", []), P("to", "choice", "decimal", "Type", ["text", "integer", "decimal", "date", "datetime", "boolean", "category"]),
     P("format", "str", "", "Date format, e.g. %m/%d/%Y (blank = infer)"), P("dayfirst", "bool", False, "Day first (31/12/2024)"),
     P("european", "bool", False, "European numbers (1.234,56)"),
     P("on_error", "choice", "quarantine", "Values that fail to convert",
       ["quarantine", "set null + flag column", "keep raw in <col>_raw"])],
    sql="change_type")
def _change_type(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    quarantine = []
    for c in cols:
        raw = df[c]
        new = convert(raw, p.get("to", "decimal"), p.get("format", ""), p.get("dayfirst", False), p.get("european", False))
        blank = raw.isna() | (_text(raw).fillna("").str.strip() == "")
        failed = (new.isna() & ~blank).fillna(False).astype(bool)
        how = p.get("on_error", "quarantine")
        if failed.any():
            if how == "quarantine":
                quarantine.append(_quarantine(df, failed, f"{c.upper()}_NOT_{p.get('to', '').upper()}"))
            elif how == "set null + flag column":
                df[f"{c}_parse_failed"] = failed.astype(int)
            else:
                df[f"{c}_raw"] = raw
        df[c] = new
        if failed.any() and how == "quarantine":
            df = df[~failed]
    return (df, pd.concat(quarantine) if quarantine else None)


@op("parse_numbers", "Parse numbers from text", "Types",
    "Strip $ € £, thousands separators, %, and (negatives) before converting. Failures are quarantined.",
    [P("columns", "columns", []), P("european", "bool", False, "European format (1.234,56)"),
     P("percent", "bool", True, "Turn 15% into 0.15"),
     P("on_error", "choice", "quarantine", "Values that fail", ["quarantine", "set null + flag column", "keep raw in <col>_raw"])],
    sql="parse_numbers")
def _parse_numbers(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    quarantine = []
    for c in cols:
        raw = df[c]
        new = parse_number_text(raw, p.get("european", False), p.get("percent", True))
        failed = (new.isna() & raw.notna() & (_text(raw).fillna("").str.strip() != "")).fillna(False).astype(bool)
        how = p.get("on_error", "quarantine")
        if failed.any():
            if how == "quarantine":
                quarantine.append(_quarantine(df, failed, f"{c.upper()}_UNPARSEABLE"))
            elif how == "set null + flag column":
                df[f"{c}_parse_failed"] = failed.astype(int)
            else:
                df[f"{c}_raw"] = raw
        df[c] = new
        if failed.any() and how == "quarantine":
            df = df[~failed]
    return (df, pd.concat(quarantine) if quarantine else None)


@op("round_numbers", "Round", "Types", "Round numeric columns to N decimals.",
    [P("columns", "columns", []), P("decimals", "int", 2, "Decimals")], sql="round_numbers")
def _round(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    for c in cols:
        if not pd.api.types.is_numeric_dtype(df[c]):
            raise StepError(f"'{c}' is not numeric")
        df[c] = df[c].round(int(p.get("decimals", 2)))
    return df


# ---------------------------------------------------------------- missing values
@op("standardize_nulls", "Standardize null tokens", "Missing values",
    "Turn 'N/A', 'null', '-', '#N/A', blanks... into real nulls (guide: disguised missing).",
    [P("columns", "columns", [], "Columns (blank = all text columns)"),
     P("tokens", "str", ", ".join(t for t in NA_TOKENS if t), "Tokens (comma separated, case-insensitive; blank cells always count)")],
    sql="standardize_nulls")
def _std_nulls(df, p, ctx):
    cols = _cols(p) or [c for c in df.columns if is_text(df[c])]
    _need(df, cols)
    toks = {t.strip().lower() for t in str(p.get("tokens", "")).split(",")} | {""}
    df = df.copy()
    for c in cols:
        if not is_text(df[c]):
            continue
        m = _text(df[c]).fillna("").str.strip().str.lower().isin(toks)
        df[c] = df[c].mask(m)
    return df


@op("replace_sentinel", "Replace sentinel values with null", "Missing values",
    "Codes like -999, 9999, 1900-01-01 → null, with a <col>_was_sentinel flag. Confirm the code means 'missing' first.",
    [P("column", "column"), P("values", "str", "-999", "Sentinel values (comma separated)"),
     P("add_flag", "bool", True, "Add <col>_was_sentinel flag")], sql="replace_sentinel")
def _sentinel(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    vals = [v.strip() for v in str(p.get("values", "")).split(",") if v.strip()]
    t = _text(df[c]).str.replace(r"\.0+$", "", regex=True).str.replace(r" 00:00:00$", "", regex=True)
    m = t.isin(vals)
    df = df.copy()
    if p.get("add_flag", True):
        df[f"{c}_was_sentinel"] = m.astype(int)
    df[c] = df[c].mask(m)
    return df


@op("add_missing_indicator", "Add missing indicator", "Missing values",
    "Add <col>_was_missing (0/1) before filling — 'flag before you fill' (rule R6).",
    [P("columns", "columns", [])], sql="add_missing_indicator")
def _indicator(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    for c in cols:
        df[f"{c}_was_missing"] = df[c].isna().astype(int)
    return df


def _fit_fill(df, p):
    m = p.get("method", "constant")
    out = {}
    for c in _cols(p):
        if c not in df.columns:
            continue
        s = df[c]
        if m in ("mean", "median"):
            if not pd.api.types.is_numeric_dtype(s):
                raise StepError(f"'{c}' must be numeric for {m}. Convert its type first.")
            v = float(getattr(s, m)())
        elif m == "mode":
            mo = s.mode(dropna=True)
            v = None if mo.empty else (mo.iloc[0].item() if hasattr(mo.iloc[0], "item") else mo.iloc[0])
            if isinstance(v, pd.Timestamp):
                v = v.isoformat()
        elif m == "zero":
            v = 0
        elif m == "'Unknown' label":
            v = "Unknown"
        else:
            v = p.get("value", "")
        out[c] = v
    return {**p, "fitted": out}


@op("fill_nulls", "Fill nulls (impute)", "Missing values",
    "Constant, mean, median, mode, zero or 'Unknown'. The value is fitted once and stored. Adds an indicator by default.",
    [P("columns", "columns", []), P("method", "choice", "median", "Method",
       ["constant", "mean", "median", "mode", "zero", "'Unknown' label"]),
     P("value", "str", "", "Constant value"), P("add_indicator", "bool", True, "Add <col>_was_missing first")],
    fit=_fit_fill, sql="fill_nulls")
def _fill(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    fitted = p.get("fitted") or _fit_fill(df, p)["fitted"]
    df = df.copy()
    for c in cols:
        if p.get("add_indicator", True) and f"{c}_was_missing" not in df.columns:
            df[f"{c}_was_missing"] = df[c].isna().astype(int)
        v = fitted.get(c)
        if pd.api.types.is_numeric_dtype(df[c]) and isinstance(v, str):
            try:
                v = float(v)
            except ValueError:
                df[c] = df[c].astype("object")
        if pd.api.types.is_datetime64_any_dtype(df[c]) and v is not None:
            v = pd.Timestamp(v)
        df[c] = df[c].fillna(v) if v is not None else df[c]
    return df


@op("fill_down", "Fill down / up", "Missing values", "Copy the last value down (or next value up) into empty cells.",
    [P("columns", "columns", []), P("direction", "choice", "down", "Direction", ["down", "up"]),
     P("group_by", "columns", [], "Within groups (optional)"), P("limit", "int", 0, "Max consecutive fills (0 = no limit)")])
def _fill_down(df, p, ctx):
    cols, g = _cols(p), _cols(p, "group_by")
    _need(df, cols + g)
    df = df.copy()
    lim = int(p.get("limit") or 0) or None
    meth = "ffill" if p.get("direction", "down") == "down" else "bfill"
    if g:
        df[cols] = getattr(df.groupby(g, dropna=False)[cols], meth)(limit=lim)
    else:
        df[cols] = getattr(df[cols], meth)(limit=lim)
    return df


@op("interpolate", "Interpolate (time series)", "Missing values",
    "Linear interpolation with a max gap length, plus a flag. Never for forecasting features (uses future values).",
    [P("columns", "columns", []), P("limit", "int", 3, "Max gap length"), P("add_flag", "bool", True, "Add <col>_interpolated flag")])
def _interp(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    df = df.copy()
    for c in cols:
        if not pd.api.types.is_numeric_dtype(df[c]):
            raise StepError(f"'{c}' is not numeric")
        before = df[c].isna()
        df[c] = df[c].interpolate(limit=int(p.get("limit") or 3), limit_area="inside")
        if p.get("add_flag", True):
            df[f"{c}_interpolated"] = (before & df[c].notna()).astype(int)
    return df


@op("drop_rows_with_nulls", "Remove rows with nulls", "Missing values",
    "Rows are quarantined, not lost. Usually biased — prefer flagging (see the missing-value decision tree).",
    [P("columns", "columns", [], "Columns to check (blank = all)"), P("how", "choice", "any", "Remove when", ["any", "all"])],
    sql="drop_rows_with_nulls")
def _drop_nulls(df, p, ctx):
    cols = _cols(p) or list(df.columns)
    _need(df, cols)
    m = df[cols].isna().any(axis=1) if p.get("how", "any") == "any" else df[cols].isna().all(axis=1)
    return df[~m], _quarantine(df, m, "NULL_IN_REQUIRED_FIELD")


@op("drop_sparse_columns", "Remove mostly-empty columns", "Missing values",
    "Drop columns above a null-percentage threshold (decision tree Q4: >60–70%).",
    [P("threshold", "float", 70.0, "Null % above which to drop")])
def _drop_sparse(df, p, ctx):
    pct = df.isna().mean() * 100
    return df.loc[:, pct <= float(p.get("threshold", 70))]


# ---------------------------------------------------------------- rows
@op("filter_rows", "Filter rows", "Rows", "Keep (or remove) rows matching a condition. Removed rows go to quarantine.",
    [P("column", "column"), P("operator", "choice", "equals", "Operator", CMP), P("value", "str", "", "Value"),
     P("action", "choice", "keep matching", "Action", ["keep matching", "remove matching"])], sql="filter_rows")
def _filter(df, p, ctx):
    _need(df, [p["column"]])
    m = compare(df[p["column"]], p["operator"], p.get("value"))
    keep = m if p.get("action", "keep matching") == "keep matching" else ~m
    return df[keep], _quarantine(df, ~keep, f"FILTERED_{p['column']}_{p['operator']}".upper().replace(" ", "_"))


def _fit_dups(df, p):
    return p


@op("remove_duplicates", "Remove duplicates", "Rows",
    "Exact or by key columns. Choose flag (safest), quarantine extras, or drop. Optional 'keep latest by' column.",
    [P("columns", "columns", [], "Key columns (blank = entire row)"), P("keep", "choice", "first", "Keep", ["first", "last"]),
     P("order_by", "column", None, "Sort by before choosing (e.g. updated_at)"), P("descending", "bool", True, "Latest first"),
     P("action", "choice", "quarantine extras", "Action", ["quarantine extras", "flag only", "drop"])], sql="remove_duplicates")
def _dedup(df, p, ctx):
    keys = _cols(p) or list(df.columns)
    _need(df, keys)
    order = p.get("order_by")
    work = df
    if order:
        _need(df, [order])
        work = df.sort_values(order, ascending=not p.get("descending", True), kind="stable")
    dup = work.duplicated(subset=keys, keep=p.get("keep", "first")).reindex(df.index)
    action = p.get("action", "quarantine extras")
    if action == "flag only":
        df = df.copy()
        df["is_duplicate"] = dup.astype(int)
        df["duplicate_group"] = df.groupby(keys, dropna=False).ngroup()
        return df
    q = _quarantine(df, dup, "DUPLICATE") if action == "quarantine extras" else None
    return df[~dup], q


@op("remove_blank_rows", "Remove blank rows", "Rows", "Remove rows where every value is empty.", [], sql="remove_blank_rows")
def _blank_rows(df, p, ctx):
    blank = df.isna() | df.apply(lambda s: _text(s).fillna("").str.strip() == "" if is_text(s) else s.isna())
    m = blank.all(axis=1)
    return df[~m]


@op("keep_rows", "Keep / remove top or bottom rows", "Rows", "Power Query: Keep Top Rows, Remove Top Rows, etc.",
    [P("mode", "choice", "remove top", "Mode", ["keep top", "keep bottom", "remove top", "remove bottom"]),
     P("count", "int", 1, "Rows")], sql="keep_rows")
def _keep_rows(df, p, ctx):
    n = int(p.get("count", 1))
    mode = p.get("mode", "remove top")
    return {"keep top": df.head(n), "keep bottom": df.tail(n), "remove top": df.iloc[n:],
            "remove bottom": df.iloc[:max(len(df) - n, 0)]}[mode]


@op("promote_headers", "Use first row as headers", "Rows", "Promote the first data row to column names.", [])
def _promote(df, p, ctx):
    if df.empty:
        raise StepError("No rows to promote")
    df = df.copy()
    hdr = [str(v) if pd.notna(v) and str(v).strip() else f"column_{i + 1}" for i, v in enumerate(df.iloc[0])]
    df = df.iloc[1:]
    seen = {}
    names = []
    for h in hdr:
        seen[h] = seen.get(h, 0) + 1
        names.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
    df.columns = names
    return df.reset_index(drop=True)


@op("sort", "Sort rows", "Rows", "Sort by one or more columns.",
    [P("columns", "columns", []), P("descending", "bool", False, "Descending")])
def _sort(df, p, ctx):
    _need(df, _cols(p))
    return df.sort_values(_cols(p), ascending=not p.get("descending", False), kind="stable")


# ---------------------------------------------------------------- outliers
def _fit_outliers(df, p):
    out = {}
    for c in _cols(p):
        if c not in df.columns:
            continue
        s = df[c]
        if not pd.api.types.is_numeric_dtype(s):
            raise StepError(f"'{c}' must be numeric. Convert its type first.")
        s = s.dropna()
        if s.empty:
            continue
        m, k = p.get("method", "IQR"), float(p.get("k") or 0)
        if m == "IQR":
            q1, q3 = s.quantile([.25, .75])
            k = k or 1.5
            lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
        elif m == "z-score":
            k = k or 3
            lo, hi = s.mean() - k * s.std(), s.mean() + k * s.std()
        elif m == "robust z (MAD)":
            k = k or 3.5
            med = s.median()
            mad = (s - med).abs().median() * 1.4826
            lo, hi = (med - k * mad, med + k * mad) if mad else (s.min(), s.max())
        else:
            k = k or 1
            lo, hi = s.quantile(k / 100), s.quantile(1 - k / 100)
        out[c] = [float(lo), float(hi)]
    return {**p, "fitted": out}


@op("handle_outliers", "Flag / cap outliers", "Outliers",
    "IQR, z-score, robust MAD or percentile bounds (fitted once). Default is flag only: outliers may be real signal.",
    [P("columns", "columns", []), P("method", "choice", "IQR", "Method", ["IQR", "z-score", "robust z (MAD)", "percentile"]),
     P("k", "float", 0.0, "Multiplier / percentile (0 = default 1.5, 3, 3.5, 1)"),
     P("action", "choice", "flag", "Action", ["flag", "cap into new column", "cap in place", "quarantine"])],
    fit=_fit_outliers, sql="handle_outliers")
def _outliers(df, p, ctx):
    cols = _cols(p)
    _need(df, cols)
    fitted = p.get("fitted") or _fit_outliers(df, p)["fitted"]
    df = df.copy()
    action = p.get("action", "flag")
    qmask = pd.Series(False, index=df.index)
    for c in cols:
        if c not in fitted:
            continue
        lo, hi = fitted[c]
        out = ((df[c] < lo) | (df[c] > hi)).fillna(False)
        if action == "flag":
            df[f"is_outlier_{c}"] = out.astype(int)
        elif action == "cap into new column":
            df[f"{c}_capped"] = df[c].clip(lo, hi)
        elif action == "cap in place":
            df[c] = df[c].clip(lo, hi)
        else:
            qmask |= out
    if action == "quarantine":
        return df[~qmask], _quarantine(df, qmask, "OUTLIER")
    return df


# ---------------------------------------------------------------- mapping
@op("map_values", "Map values (lookup table)", "Mapping",
    "Apply a reviewed raw → clean mapping (from fuzzy grouping or the AI normalizer). Distinct values, not rows.",
    [P("column", "column"), P("mapping", "json", {}, "Mapping {raw: clean}"),
     P("unmapped", "choice", "keep", "Unmapped values", ["keep", "null", "UNKNOWN"]),
     P("new_column", "bool", False, "Write to <col>_clean (keep original)")], sql="map_values")
def _map(df, p, ctx):
    c = p["column"]
    _need(df, [c])
    mp = p.get("mapping") or {}
    if isinstance(mp, str):
        mp = json.loads(mp or "{}")
    t = _text(df[c])
    mapped = t.map(lambda v: mp.get(v, v) if isinstance(v, str) else v)
    un = p.get("unmapped", "keep")
    if un != "keep":
        mapped = mapped.where(t.isin(mp.keys()) | t.isna(), None if un == "null" else "UNKNOWN")
    df = df.copy()
    df[f"{c}_clean" if p.get("new_column") else c] = mapped
    return df


# ---------------------------------------------------------------- reshape
@op("group_by", "Group by / aggregate", "Reshape", "Like a pivot table summary. Aggregations: `col:sum, col:mean, id:count`.",
    [P("columns", "columns", [], "Group by"), P("aggregations", "str", "", "Aggregations (col:func, ...)")], sql="group_by")
def _group(df, p, ctx):
    keys = _cols(p)
    _need(df, keys)
    aggs = parse_aggs(p.get("aggregations", ""))
    if not aggs:
        return df[keys].value_counts(dropna=False).reset_index(name="count")
    _need(df, [c for c, _ in aggs])
    named = {f"{c}_{f}": (c, f) for c, f in aggs}
    return df.groupby(keys, dropna=False).agg(**named).reset_index() if keys else df.agg(
        {c: f for c, f in aggs}).to_frame().T


AGG_FUNCS = ["sum", "mean", "median", "min", "max", "count", "nunique", "first", "last", "std"]


def parse_aggs(text: str) -> list[tuple[str, str]]:
    out = []
    for part in str(text or "").split(","):
        if ":" in part:
            c, f = part.rsplit(":", 1)
            f = f.strip().lower()
            if f not in AGG_FUNCS:
                raise StepError(f"Unknown aggregation '{f}'. Use one of {', '.join(AGG_FUNCS)}")
            out.append((c.strip(), f))
    return out


@op("pivot", "Pivot column", "Reshape", "Turn the values of one column into new columns.",
    [P("index", "columns", [], "Row keys"), P("column", "column", None, "Column to pivot"),
     P("values", "column", None, "Values"), P("aggfunc", "choice", "sum", "Aggregate", AGG_FUNCS)])
def _pivot(df, p, ctx):
    _need(df, _cols(p, "index") + [p["column"], p["values"]])
    out = df.pivot_table(index=_cols(p, "index") or None, columns=p["column"], values=p["values"],
                         aggfunc=p.get("aggfunc", "sum"), dropna=False)
    out.columns = [str(c) for c in out.columns]
    return out.reset_index()


@op("unpivot", "Unpivot columns", "Reshape", "Turn columns into attribute/value rows (wide → long).",
    [P("id_columns", "columns", [], "Columns to keep as-is"), P("value_columns", "columns", [], "Columns to unpivot (blank = all others)"),
     P("attribute_name", "str", "attribute", "Attribute column"), P("value_name", "str", "value", "Value column")])
def _unpivot(df, p, ctx):
    ids = _cols(p, "id_columns")
    _need(df, ids + _cols(p, "value_columns"))
    return df.melt(id_vars=ids, value_vars=_cols(p, "value_columns") or None,
                   var_name=p.get("attribute_name") or "attribute", value_name=p.get("value_name") or "value")


@op("transpose", "Transpose", "Reshape", "Swap rows and columns.", [])
def _transpose(df, p, ctx):
    return df.T.reset_index()


@op("merge_queries", "Merge with another dataset (join)", "Reshape",
    "Power Query Merge / Excel XLOOKUP. Warns when a join multiplies rows (join explosion).",
    [P("dataset", "dataset", None, "Other dataset"), P("left_on", "columns", [], "Key(s) in this dataset"),
     P("right_on", "str", "", "Key(s) in other dataset (comma separated, blank = same names)"),
     P("how", "choice", "left", "Join kind", ["left", "inner", "right", "outer", "left anti", "right anti"])])
def _merge(df, p, ctx):
    other = ctx["get_dataset"](p.get("dataset"))
    left = _cols(p, "left_on")
    right = [c.strip() for c in str(p.get("right_on") or "").split(",") if c.strip()] or left
    _need(df, left)
    _need(other, right)
    if len(left) != len(right):
        raise StepError("Left and right key counts differ")
    how = p.get("how", "left")
    if how.endswith("anti"):
        m = df.merge(other[right].drop_duplicates(), left_on=left, right_on=right, how="left", indicator=True) \
            if how == "left anti" else other.merge(df[left].drop_duplicates(), left_on=right, right_on=left, how="left", indicator=True)
        return m[m["_merge"] == "left_only"].drop(columns=["_merge"])
    out = df.merge(other, left_on=left, right_on=right, how=how, suffixes=("", "_right"))
    if how == "left" and len(out) > len(df):
        ctx["warnings"].append(f"Join explosion: rows went from {len(df):,} to {len(out):,}. "
                               "The right-side key is not unique.")
    return out


@op("append_queries", "Append another dataset (union)", "Reshape", "Stack rows of another dataset; columns aligned by name.",
    [P("dataset", "dataset", None, "Other dataset"), P("add_source", "bool", True, "Add _source column")])
def _append(df, p, ctx):
    other = ctx["get_dataset"](p.get("dataset"))
    if p.get("add_source", True):
        df = df.assign(_source=ctx.get("name", "this"))
        other = other.assign(_source=p.get("dataset"))
    return pd.concat([df, other], ignore_index=True)


# ---------------------------------------------------------------- pipeline
@dataclass
class Step:
    op: str
    params: dict = field(default_factory=dict)
    enabled: bool = True
    note: str = ""

    def to_dict(self):
        return {"op": self.op, "params": self.params, "enabled": self.enabled, "note": self.note}

    @staticmethod
    def from_dict(d):
        if d.get("op") not in OPS:
            raise StepError(f"Unknown operation '{d.get('op')}'")
        return Step(d["op"], dict(d.get("params") or {}), bool(d.get("enabled", True)), d.get("note", ""))

    def describe(self) -> str:
        o = OPS[self.op]
        bits = []
        for prm in o.params:
            v = self.params.get(prm.name)
            if v in (None, "", [], {}) or (v == prm.default and prm.kind not in ("column", "columns")):
                continue
            if prm.kind == "json":
                v = f"{len(v)} mappings"
            elif isinstance(v, list):
                v = ", ".join(map(str, v[:4])) + ("…" if len(v) > 4 else "")
            bits.append(f"{prm.name.replace('_', ' ')}: {v}")
        if self.params.get("fitted"):
            bits.append(f"fitted: {json.dumps(self.params['fitted'], default=str)[:80]}")
        return f"{o.label} — " + "; ".join(bits) if bits else o.label


def new_step(op_key: str, params: dict, df: pd.DataFrame | None = None, note: str = "") -> Step:
    o = OPS[op_key]
    full = {prm.name: prm.default for prm in o.params}
    full.update(params or {})
    if o.fit and df is not None:
        full = o.fit(df, full)
    return Step(op_key, full, True, note)


@dataclass
class RunResult:
    df: pd.DataFrame
    quarantine: pd.DataFrame
    log: list[dict]
    error: str | None = None
    failed_step: int | None = None


def run_pipeline(raw: pd.DataFrame, steps: list[Step], upto: int | None = None,
                 get_dataset: Callable | None = None, name: str = "dataset") -> RunResult:
    df = raw.copy()
    quarantine: list[pd.DataFrame] = []
    log: list[dict] = []
    end = len(steps) if upto is None else upto
    for i, st in enumerate(steps[:end]):
        if not st.enabled:
            continue
        o = OPS[st.op]
        ctx = {"warnings": [], "get_dataset": get_dataset or _no_dataset, "name": name}
        rows0, cols0, nulls0 = len(df), df.shape[1], int(df.isna().sum().sum())
        try:
            res = o.fn(df, st.params, ctx)
        except StepError as e:
            return RunResult(df, _cat(quarantine), log, str(e), i)
        except Exception as e:   # surface unexpected errors as a failed step, like Power Query's error row
            return RunResult(df, _cat(quarantine), log, f"{type(e).__name__}: {e}", i)
        df, q = (res if isinstance(res, tuple) else (res, None))
        if q is not None and len(q):
            q = q.assign(_step=i + 1, _op=st.op)
            quarantine.append(q)
        removed = rows0 - len(df)
        warns = list(ctx["warnings"])
        if rows0 and removed / rows0 > ROW_LOSS_WARN:
            warns.append(f"Removed {removed:,} rows ({removed / rows0:.1%}), above the 1% review threshold (rule R2).")
        log.append({"step": i + 1, "operation": o.label, "detail": st.describe(), "rows_before": rows0,
                    "rows_after": len(df), "rows_quarantined": 0 if q is None else len(q),
                    "cols_before": cols0, "cols_after": df.shape[1],
                    "nulls_before": nulls0, "nulls_after": int(df.isna().sum().sum()),
                    "warnings": warns, "note": st.note})
    return RunResult(df, _cat(quarantine), log)


def _cat(qs):
    return pd.concat(qs, ignore_index=True) if qs else pd.DataFrame()


def _no_dataset(name):
    raise StepError("Other datasets aren't available in this context")


def recipe_json(steps: list[Step], name: str = "", source: dict | None = None) -> str:
    return json.dumps({"version": 1, "dataset": name, "source": source or {},
                       "steps": [s.to_dict() for s in steps]}, indent=2, default=str)


def load_recipe(text: str) -> list[Step]:
    data = json.loads(text)
    return [Step.from_dict(d) for d in data.get("steps", [])]
