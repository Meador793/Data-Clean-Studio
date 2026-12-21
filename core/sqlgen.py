"""Compile an Applied Steps recipe into in-database SQL (CTE chain) for each dialect.

Follows the warehouse guide's syntax crosswalk: safe casts that return NULL instead of
failing, parse-then-quarantine (rejected rows go to *_rejects_stepN tables with a
reason code), ROW_NUMBER dedup, and a CREATE TABLE/VIEW AS target that never touches
the source. Steps with no SQL equivalent are reported, not approximated.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .steps import NA_TOKENS, OPS, TRUE_TOKENS, FALSE_TOKENS, Step, clean_names, parse_aggs

DIALECT_KEYS = ["postgresql", "redshift", "mysql", "mssql", "snowflake", "bigquery", "databricks", "duckdb",
                "sqlite", "oracle"]


class Unsupported(Exception):
    pass


def dialect_key(sqlalchemy_name: str) -> str:
    n = (sqlalchemy_name or "").lower()
    for k, names in {"postgresql": ("postgres",), "redshift": ("redshift",), "mysql": ("mysql", "mariadb"),
                     "mssql": ("mssql", "sqlserver"), "snowflake": ("snowflake",), "bigquery": ("bigquery",),
                     "databricks": ("databricks", "spark", "hive"), "duckdb": ("duckdb",), "sqlite": ("sqlite",),
                     "oracle": ("oracle",)}.items():
        if any(x in n for x in names):
            return k
    return "postgresql"


_PY_TO = {
    "snowflake": {"%Y": "YYYY", "%y": "YY", "%m": "MM", "%d": "DD", "%H": "HH24", "%M": "MI", "%S": "SS", "%b": "MON"},
    "oracle": {"%Y": "YYYY", "%y": "YY", "%m": "MM", "%d": "DD", "%H": "HH24", "%M": "MI", "%S": "SS", "%b": "MON"},
    "postgresql": {"%Y": "YYYY", "%y": "YY", "%m": "MM", "%d": "DD", "%H": "HH24", "%M": "MI", "%S": "SS", "%b": "Mon"},
    "redshift": {"%Y": "YYYY", "%y": "YY", "%m": "MM", "%d": "DD", "%H": "HH24", "%M": "MI", "%S": "SS", "%b": "Mon"},
    "databricks": {"%Y": "yyyy", "%y": "yy", "%m": "MM", "%d": "dd", "%H": "HH", "%M": "mm", "%S": "ss", "%b": "MMM"},
    "mysql": {"%M": "%i", "%S": "%s"},
}
_MSSQL_STYLES = {"%m/%d/%Y": 101, "%d/%m/%Y": 103, "%Y-%m-%d": 23, "%Y%m%d": 112, "%d.%m.%Y": 104, "%d-%m-%Y": 105}


_FMT_RE = {"%Y": "[0-9]{4}", "%y": "[0-9]{2}", "%m": "(0?[1-9]|1[0-2])", "%d": "(0?[1-9]|[12][0-9]|3[01])",
           "%H": "([01]?[0-9]|2[0-3])", "%M": "[0-5][0-9]", "%S": "[0-5][0-9]", "%b": "[A-Za-z]{3}"}


def fmt_regex(fmt: str, full: bool = True) -> str:
    """Anchored regex for a strptime format (used to guard engines whose date casts raise on bad input)."""
    out, i = "", 0
    while i < len(fmt):
        tok = fmt[i:i + 2]
        if tok in _FMT_RE:
            out, i = out + _FMT_RE[tok], i + 2
        else:
            out, i = out + re.escape(fmt[i]), i + 1
    return f"^{out}$" if full else f"^{out}"


class D:
    """Dialect helper: quoting, literals and the functions that differ between engines."""

    def __init__(self, key: str):
        if key not in DIALECT_KEYS:
            raise ValueError(f"Unknown dialect {key}")
        self.k = key

    # ---- identifiers and literals
    def q(self, name: str) -> str:
        name = str(name)
        if self.k in ("snowflake", "oracle") and re.fullmatch(r"[a-z_][a-z0-9_$]*", name):
            return name          # SQLAlchemy lowercases case-insensitive names; quoting would make them case-sensitive
        if self.k in ("mysql", "bigquery", "databricks"):
            return "`" + name.replace("`", "``") + "`"
        if self.k == "mssql":
            return "[" + name.replace("]", "]]") + "]"
        return '"' + name.replace('"', '""') + '"'

    def qn(self, *parts) -> str:
        return ".".join(self.q(p) for p in parts if p)

    def lit(self, v) -> str:
        if v is None:
            return "NULL"
        if isinstance(v, bool):
            return self.bool_lit(v)
        if isinstance(v, (int, float)):
            if v != v or v in (float("inf"), float("-inf")):
                return "NULL"
            return repr(int(v)) if isinstance(v, int) else repr(float(v))
        s = str(v).replace("'", "''")
        if self.k in ("mysql", "bigquery", "databricks"):
            s = s.replace("\\", "\\\\")
        return ("N'" if self.k == "mssql" else "'") + s + "'"

    def bool_lit(self, b: bool) -> str:
        if self.k == "mssql":
            return f"CAST({1 if b else 0} AS BIT)"
        if self.k in ("oracle", "sqlite"):
            return "1" if b else "0"
        return "TRUE" if b else "FALSE"

    def date_lit(self, iso: str) -> str:
        if self.k == "sqlite":
            return self.lit(iso[:10])
        if self.k == "mssql":
            return f"CAST({self.lit(iso[:10])} AS DATE)"
        return f"DATE {self.lit(iso[:10])}".replace("N'", "'")

    # ---- types
    @property
    def str_t(self):
        return {"postgresql": "TEXT", "redshift": "VARCHAR(65535)", "mysql": "CHAR", "mssql": "NVARCHAR(MAX)",
                "snowflake": "VARCHAR", "bigquery": "STRING", "databricks": "STRING", "duckdb": "VARCHAR",
                "sqlite": "TEXT", "oracle": "VARCHAR2(4000)"}[self.k]

    @property
    def dec_t(self):
        return {"bigquery": "NUMERIC", "snowflake": "NUMBER(38,10)", "sqlite": "REAL", "oracle": "NUMBER",
                "duckdb": "DECIMAL(38,10)"}.get(self.k, "DECIMAL(38,10)")

    @property
    def int_t(self):
        return {"bigquery": "INT64", "mysql": "SIGNED", "sqlite": "INTEGER", "oracle": "NUMBER(19)",
                "snowflake": "NUMBER(38,0)"}.get(self.k, "BIGINT")

    def to_str(self, e):
        return f"CAST({e} AS {self.str_t})"

    # ---- functions
    def length(self, e):
        return f"LEN({e})" if self.k == "mssql" else f"LENGTH({e})"

    def concat(self, parts: list[str]) -> str:
        if self.k in ("mssql", "mysql"):
            return "CONCAT(" + ", ".join(parts) + ")"
        return "(" + " || ".join(parts) + ")"

    def regexp_replace(self, e, pat, rep):
        if self.k in ("sqlite", "mssql"):
            raise Unsupported("regular expressions")
        flag = ", 'g'" if self.k in ("postgresql", "duckdb") else ""
        return f"REGEXP_REPLACE({e}, {self.lit(pat)}, {self.lit(rep)}{flag})"

    def regex_match(self, e, pat):
        k = self.k
        if k in ("postgresql", "redshift"):
            return f"{e} ~ {self.lit(pat)}"
        if k == "mysql":
            return f"{e} REGEXP {self.lit(pat)}"
        if k == "bigquery":
            return f"REGEXP_CONTAINS({e}, {self.lit(pat)})"
        if k in ("snowflake", "databricks", "duckdb"):
            return f"REGEXP_LIKE({e}, {self.lit(pat)})" if k != "snowflake" else f"REGEXP_LIKE({e}, {self.lit('.*' + pat + '.*')})"
        if k == "oracle":
            return f"REGEXP_LIKE({e}, {self.lit(pat)})"
        raise Unsupported("regular expressions")

    def initcap(self, e):
        if self.k in ("mssql", "mysql", "sqlite", "duckdb"):
            raise Unsupported("Title case (INITCAP)")
        return f"INITCAP({e})"

    def substr(self, e, start, n=None):
        f = "SUBSTRING" if self.k == "mssql" else "SUBSTR"
        if n is None:
            n = 100000 if self.k == "mssql" else None
        return f"{f}({e}, {start}{', ' + str(n) if n else ''})"

    def lpad(self, e, n):
        if self.k == "mssql":
            pad = f"RIGHT(REPLICATE('0', {n}) + {e}, {n})"
        elif self.k == "sqlite":
            pad = f"SUBSTR('{'0' * n}' || {e}, -{n}, {n})"
        else:
            pad = f"LPAD({e}, {n}, '0')"
        return f"CASE WHEN {self.length(e)} >= {n} THEN {e} ELSE {pad} END"   # zfill never truncates

    def sha256(self, e):
        return {"postgresql": f"ENCODE(SHA256(CONVERT_TO({e}, 'UTF8')), 'hex')",
                "redshift": f"SHA2({e}, 256)", "mysql": f"SHA2({e}, 256)", "snowflake": f"SHA2({e}, 256)",
                "databricks": f"SHA2({e}, 256)", "bigquery": f"TO_HEX(SHA256({e}))", "duckdb": f"SHA256({e})",
                "mssql": f"LOWER(CONVERT(VARCHAR(64), HASHBYTES('SHA2_256', CAST({e} AS VARCHAR(MAX))), 2))",
                "oracle": f"LOWER(RAWTOHEX(STANDARD_HASH({e}, 'SHA256')))"}.get(self.k) or self._unsup("SHA-256")

    def _unsup(self, what):
        raise Unsupported(what)

    def ends_with(self, e, ch):
        if self.k == "bigquery":
            return f"ENDS_WITH({e}, {self.lit(ch)})"
        if self.k in ("sqlite", "oracle"):
            return f"SUBSTR({e}, -1) = {self.lit(ch)}"
        return f"RIGHT({e}, 1) = {self.lit(ch)}"

    def try_num(self, e):
        k, t = self.k, self.dec_t
        s = self.to_str(e)
        guard = r"^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?$"
        if k in ("mssql", "snowflake", "duckdb", "databricks"):
            return f"TRY_CAST(TRIM({s}) AS {t})"
        if k == "bigquery":
            return f"SAFE_CAST(TRIM({s}) AS {t})"
        if k == "oracle":
            return f"TO_NUMBER(TRIM({s}) DEFAULT NULL ON CONVERSION ERROR)"
        if k in ("postgresql", "redshift"):
            return f"CASE WHEN TRIM({s}) ~ {self.lit(guard)} THEN CAST(TRIM({s}) AS {t}) END"
        if k == "mysql":
            return f"CASE WHEN TRIM({s}) REGEXP {self.lit(guard)} THEN CAST(TRIM({s}) AS DECIMAL(38,10)) END"
        # sqlite: no regex; GLOB guard (rejects anything with characters outside a number)
        return (f"CASE WHEN TRIM({s}) <> '' AND TRIM({s}) NOT GLOB '*[^0-9.eE+-]*' AND TRIM({s}) GLOB '*[0-9]*' "
                f"THEN CAST(TRIM({s}) AS REAL) END")

    def try_int(self, e):
        n = self.try_num(e)
        return f"CASE WHEN {n} = ROUND({n}, 0) THEN CAST({n} AS {self.int_t}) END"

    def try_date(self, e, fmt: str = ""):
        k, s = self.k, self.to_str(e)
        if fmt and k in _PY_TO and k != "mysql":
            f = fmt
            for a, b in _PY_TO[k].items():
                f = f.replace(a, b)
        else:
            f = fmt
        if k == "mssql":
            if fmt and fmt not in _MSSQL_STYLES:
                raise Unsupported(f"date format {fmt} on SQL Server (supported: {', '.join(_MSSQL_STYLES)})")
            return f"TRY_CONVERT(DATE, {s}, {_MSSQL_STYLES[fmt]})" if fmt else f"TRY_CAST({s} AS DATE)"
        if k == "snowflake":
            return f"TRY_TO_DATE({s}, {self.lit(f)})" if fmt else f"TRY_TO_DATE({s})"
        if k == "bigquery":
            return f"SAFE.PARSE_DATE({self.lit(fmt)}, {s})" if fmt else f"SAFE_CAST({s} AS DATE)"
        if k == "databricks":
            return f"TO_DATE(TRY_TO_TIMESTAMP({s}, {self.lit(f)}))" if fmt else f"TRY_CAST({s} AS DATE)"
        if k == "duckdb":
            return f"CAST(TRY_STRPTIME({s}, {self.lit(fmt)}) AS DATE)" if fmt else f"TRY_CAST({s} AS DATE)"
        if k == "oracle":
            return f"TO_DATE({s} DEFAULT NULL ON CONVERSION ERROR, {self.lit(f or 'YYYY-MM-DD')})"
        if k == "mysql":
            f = fmt or "%Y-%m-%d"
            for a, b in _PY_TO["mysql"].items():
                f = f.replace(a, b)
            return f"STR_TO_DATE({s}, {self.lit(f)})"
        if k in ("postgresql", "redshift"):
            # TO_DATE/CAST raise on bad input instead of returning NULL, so only matching values reach them
            guard = f"TRIM({s}) ~ {self.lit(fmt_regex(fmt) if fmt else fmt_regex('%Y-%m-%d', full=False))}"
            conv = f"TO_DATE(TRIM({s}), {self.lit(f)})" if fmt else f"CAST(SUBSTRING(TRIM({s}), 1, 10) AS DATE)"
            return f"CASE WHEN {guard} THEN {conv} END"
        if fmt and fmt != "%Y-%m-%d":
            raise Unsupported("custom date formats in SQLite")
        return f"DATE({s})"

    def date_part(self, e, part):
        k = self.k
        if k == "sqlite":
            m = {"year": "%Y", "month": "%m", "day": "%d", "hour": "%H"}
            if part == "quarter":
                return f"((CAST(STRFTIME('%m', {e}) AS INTEGER) + 2) / 3)"
            if part not in m:
                raise Unsupported(f"date part {part} in SQLite")
            return f"CAST(STRFTIME('{m[part]}', {e}) AS INTEGER)"
        if part not in ("year", "quarter", "month", "day", "hour"):
            raise Unsupported(f"date part '{part}'")
        if k == "mssql":
            return f"DATEPART({part}, {e})"
        if k == "oracle" and part == "quarter":
            return f"TO_NUMBER(TO_CHAR({e}, 'Q'))"
        return f"EXTRACT({part.upper()} FROM {e})"

    def median(self, e):
        if self.k in ("snowflake", "databricks", "duckdb", "oracle", "redshift"):
            return f"MEDIAN({e})"
        if self.k == "postgresql":
            return f"PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY {e})"
        raise Unsupported("median aggregate")

    def stddev(self, e):
        return f"STDEV({e})" if self.k == "mssql" else f"STDDEV_SAMP({e})"

    def no_order(self):
        return "(SELECT NULL)" if self.k == "mssql" else "NULL"

    def select_limit(self, rel: str, n: int) -> str:
        if self.k == "mssql":
            return f"SELECT TOP {int(n)} * FROM {rel}"
        if self.k == "oracle":
            return f"SELECT * FROM {rel} FETCH FIRST {int(n)} ROWS ONLY"
        return f"SELECT * FROM {rel} LIMIT {int(n)}"


# ---------------------------------------------------------------- compile context
@dataclass
class Ctx:
    d: D
    cols: list[str]
    types: dict[str, str]        # text | num | date | bool
    ctes: list[tuple[str, str]] = field(default_factory=list)
    rejects: list[tuple[int, str, str, str]] = field(default_factory=list)  # (step, relation, where, reason)
    notes: list[str] = field(default_factory=list)
    prev: str = "src"
    step_no: int = 0
    _n: int = 0

    def cte(self, sql: str) -> str:
        self._n += 1
        name = f"s{self._n}"
        self.ctes.append((name, sql))
        self.prev = name
        return name

    def select(self, replace: dict | None = None, extra: list[tuple[str, str]] | None = None, drop=(),
               where: str | None = None, rename: dict | None = None) -> str:
        q = self.d.q
        replace, rename = replace or {}, rename or {}
        items = []
        for c in self.cols:
            if c in drop:
                continue
            expr = replace.get(c, q(c))
            new = rename.get(c, c)
            items.append(expr if (expr == q(c) and new == c) else f"{expr} AS {q(new)}")
        for expr, alias in extra or []:
            items.append(f"{expr} AS {q(alias)}")
        sql = "SELECT " + ",\n       ".join(items) + f"\nFROM {self.prev}" + (f"\nWHERE {where}" if where else "")
        return sql

    def need(self, cols):
        missing = [c for c in cols if c not in self.cols]
        if missing:
            raise Unsupported(f"column(s) not found at this point: {', '.join(missing)}")

    def reject(self, where: str, reason: str):
        self.rejects.append((self.step_no, self.prev, where, reason))


def _cols(p, key="columns"):
    v = p.get(key) or []
    return [v] if isinstance(v, str) else list(v)


def cond(ctx: Ctx, col: str, oper: str, value) -> str:
    d, e, t = ctx.d, ctx.d.q(col), ctx.types.get(col, "text")
    if oper == "is null":
        return f"{e} IS NULL"
    if oper == "is not null":
        return f"{e} IS NOT NULL"
    if oper in ("contains", "not contains", "starts with", "ends with"):
        v = str(value).replace("%", "").replace("_", "")
        if v != str(value):
            ctx.notes.append("LIKE patterns: % and _ were removed from the search text.")
        pat = {"contains": f"%{v}%", "not contains": f"%{v}%", "starts with": f"{v}%", "ends with": f"%{v}"}[oper]
        c = f"{d.to_str(e)} LIKE {d.lit(pat)}"
        return f"NOT ({c}) OR {e} IS NULL" if oper == "not contains" else c
    if oper == "matches regex":
        return d.regex_match(d.to_str(e), str(value))
    if oper == "in list":
        items = [x.strip() for x in str(value).split(",")]
        return f"{d.to_str(e)} IN ({', '.join(d.lit(x) for x in items)})"
    if oper == "not equals":
        nv = cond(ctx, col, "equals", value)
        return f"(NOT ({nv}) OR {e} IS NULL)"     # pandas/Power Query: null <> 'x' is true
    sym = {"equals": "=", ">": ">", ">=": ">=", "<": "<", "<=": "<="}[oper]
    if t == "num":
        try:
            lit = d.lit(float(value))
        except (TypeError, ValueError):
            raise Unsupported(f"'{value}' is not a number")
    elif t == "date":
        lit = d.date_lit(str(value))
    else:
        lit = d.lit(str(value))
    return f"{e} {sym} {lit}"


def truthy(c: str) -> str:
    """Two-valued version of a SQL condition (NULL -> false), matching pandas filter semantics."""
    return f"(CASE WHEN {c} THEN 1 ELSE 0 END = 1)"


def _val(ctx, x):
    x = "" if x is None else str(x)
    if x.startswith("="):
        ctx.need([x[1:]])
        return ctx.d.q(x[1:])
    try:
        return ctx.d.lit(float(x) if "." in x else int(x))
    except ValueError:
        return ctx.d.lit(x)


# ---------------------------------------------------------------- per-operation compilers
def c_remove_columns(ctx, p):
    ctx.need(_cols(p))
    ctx.cte(ctx.select(drop=set(_cols(p))))
    ctx.cols = [c for c in ctx.cols if c not in _cols(p)]


def c_keep_columns(ctx, p):
    ctx.need(_cols(p))
    ctx.cols = [c for c in _cols(p)]
    ctx.cte(ctx.select())


def c_rename_column(ctx, p):
    ctx.need([p["column"]])
    ctx.cte(ctx.select(rename={p["column"]: p["new_name"]}))
    ctx.types[p["new_name"]] = ctx.types.pop(p["column"], "text")
    ctx.cols = [p["new_name"] if c == p["column"] else c for c in ctx.cols]


def c_clean_column_names(ctx, p):
    new = clean_names(ctx.cols)
    ctx.cte(ctx.select(rename=dict(zip(ctx.cols, new))))
    ctx.types = {n: ctx.types.get(o, "text") for o, n in zip(ctx.cols, new)}
    ctx.cols = new


def c_duplicate_column(ctx, p):
    ctx.need([p["column"]])
    name = p.get("new_name") or f"{p['column']}_raw"
    ctx.cte(ctx.select(extra=[(ctx.d.q(p["column"]), name)]))
    ctx.cols.append(name)
    ctx.types[name] = ctx.types.get(p["column"], "text")


def c_merge_columns(ctx, p):
    d, cols = ctx.d, _cols(p)
    ctx.need(cols)
    parts = []
    for i, c in enumerate(cols):
        if i:
            parts.append(d.lit(p.get("separator", "")))
        parts.append(f"COALESCE({d.to_str(d.q(c))}, '')")
    name = p.get("new_name") or "merged"
    drop = set(cols) if p.get("drop_originals") else set()
    ctx.cte(ctx.select(drop=drop, extra=[(d.concat(parts), name)]))
    ctx.cols = [c for c in ctx.cols if c not in drop] + [name]
    ctx.types[name] = "text"


def c_add_conditional_column(ctx, p):
    ctx.need([p["column"]])
    name = p.get("new_name") or "flag"
    expr = f"CASE WHEN {truthy(cond(ctx, p['column'], p['operator'], p.get('value')))} THEN {_val(ctx, p.get('then'))} " \
           f"ELSE {_val(ctx, p.get('else'))} END"
    ctx.cte(ctx.select(extra=[(expr, name)]))
    ctx.cols.append(name)


def c_date_part(ctx, p):
    c = p["column"]
    ctx.need([c])
    name = p.get("new_name") or f"{c}_{p.get('part', 'year').replace(' ', '_')}"
    ctx.cte(ctx.select(extra=[(ctx.d.date_part(ctx.d.q(c), p.get("part", "year")), name)]))
    ctx.cols.append(name)
    ctx.types[name] = "num"


def _text_cols(ctx, p):
    cols = _cols(p) or [c for c in ctx.cols if ctx.types.get(c) == "text"]
    ctx.need(cols)
    return cols


def c_trim(ctx, p):
    d, rep = ctx.d, {}
    for c in _text_cols(ctx, p):
        e = f"TRIM({d.q(c)})"
        if p.get("collapse", True):
            e = f"TRIM(REPLACE({d.q(c)}, {d.lit(chr(0xa0))}, ' '))"   # Python's \s includes NBSP; most SQL regex engines don't
            try:
                e = d.regexp_replace(e, r"\s+", " ")
            except Unsupported:
                ctx.notes.append(f"{d.k}: inner whitespace is not collapsed (no regex); only TRIM applied.")
        rep[c] = e
    ctx.cte(ctx.select(replace=rep))


def c_clean_text(ctx, p):
    d, rep = ctx.d, {}
    for c in _text_cols(ctx, p):
        e = d.q(c)
        for ch in ("\u00a0", "\u200b", "\u200c", "\u200d", "\ufeff"):
            e = f"REPLACE({e}, {d.lit(ch)}, {d.lit(' ' if ch == chr(0xa0) else '')})"
        rep[c] = e
    if p.get("nfkc", True):
        ctx.notes.append("Unicode NFKC normalization has no SQL equivalent; only invisible spaces were removed.")
    ctx.cte(ctx.select(replace=rep))


def c_change_case(ctx, p):
    d, rep = ctx.d, {}
    ctx.need(_cols(p))
    for c in _cols(p):
        e = d.q(c)
        rep[c] = {"lower": lambda: f"LOWER({e})", "UPPER": lambda: f"UPPER({e})", "Title": lambda: d.initcap(e),
                  "Sentence": lambda: d.concat([f"UPPER({d.substr(e, 1, 1)})", f"LOWER({d.substr(e, 2)})"])}[p.get("case", "lower")]()
    ctx.cte(ctx.select(replace=rep))


def c_replace_values(ctx, p):
    d, rep = ctx.d, {}
    ctx.need(_cols(p))
    f, r = str(p.get("find", "")), p.get("replace", "")
    for c in _cols(p):
        e = d.q(c)
        if p.get("whole_cell", True):
            test = f"{e} = {d.lit(f)}" if p.get("case_sensitive", True) else f"UPPER({e}) = UPPER({d.lit(f)})"
            rep[c] = f"CASE WHEN {test} THEN {d.lit(r)} ELSE {e} END"
        else:
            if not p.get("case_sensitive", True):
                raise Unsupported("case-insensitive substring replace")
            rep[c] = f"REPLACE({e}, {d.lit(f)}, {d.lit(str(r))})"
    ctx.cte(ctx.select(replace=rep))


def c_replace_regex(ctx, p):
    d = ctx.d
    ctx.need(_cols(p))
    ctx.notes.append("Regex dialects differ (POSIX vs RE2 vs Java); verify patterns on a sample.")
    ctx.cte(ctx.select(replace={c: d.regexp_replace(d.q(c), p.get("pattern", ""), str(p.get("replace", "")))
                                for c in _cols(p)}))


def c_pad_text(ctx, p):
    d = ctx.d
    ctx.need(_cols(p))
    ctx.cte(ctx.select(replace={c: d.lpad(d.to_str(d.q(c)), int(p.get("width", 5))) for c in _cols(p)}))
    for c in _cols(p):
        ctx.types[c] = "text"


def c_mask_column(ctx, p):
    d, rep = ctx.d, {}
    ctx.need(_cols(p))
    for c in _cols(p):
        e = d.to_str(d.q(c))
        m = p.get("method", "sha256")
        if m == "sha256":
            salted = d.concat([d.lit(p.get("salt", "")), e]) if p.get("salt") else e
            rep[c] = f"CASE WHEN {d.q(c)} IS NULL THEN NULL ELSE {d.sha256(salted)} END"
        elif m == "redact":
            rep[c] = f"CASE WHEN {d.q(c)} IS NULL THEN NULL ELSE '***' END"
        else:
            raise Unsupported("keep-last-4 masking")
        ctx.types[c] = "text"
    ctx.cte(ctx.select(replace=rep))


def _on_error(ctx, c, new_expr, failed, how, reason, rep, extra, kind):
    if how == "quarantine":
        ctx.reject(failed, reason)
        return f"NOT ({failed})"
    if how == "set null + flag column":
        extra.append((f"CASE WHEN {failed} THEN 1 ELSE 0 END", f"{c}_parse_failed"))
    else:
        extra.append((ctx.d.q(c), f"{c}_raw"))
    return None


def _cast_step(ctx, p, build, reason_fmt, new_type):
    d = ctx.d
    ctx.need(_cols(p))
    rep, extra, wheres = {}, [], []
    for c in _cols(p):
        e = d.q(c)
        new = build(e)
        if new_type == "text" or ctx.types.get(c) == new_type:
            rep[c] = new
            continue
        failed = f"(NULLIF(TRIM({d.to_str(e)}), '') IS NOT NULL AND ({new}) IS NULL)"   # NULLIF: Oracle treats '' as NULL
        w = _on_error(ctx, c, new, failed, p.get("on_error", "quarantine"), reason_fmt.format(c=c.upper()), rep, extra, new_type)
        if w:
            wheres.append(w)
        rep[c] = new
    # rejects are evaluated on the relation *before* the cast; the filter runs in a stage of its own
    if wheres:
        ctx.cte(f"SELECT * FROM {ctx.prev}\nWHERE " + "\n  AND ".join(wheres))
    ctx.cte(ctx.select(replace=rep, extra=extra))
    for c in _cols(p):
        ctx.types[c] = new_type
    ctx.cols += [a for _, a in extra]


def c_change_type(ctx, p):
    d, to, fmt = ctx.d, p.get("to", "decimal"), p.get("format", "")
    if p.get("european"):
        raise Unsupported("European number format in change_type (use 'Parse numbers' instead)")
    if to in ("text", "category"):
        return _cast_step(ctx, p, d.to_str, "", "text")
    if to == "decimal":
        return _cast_step(ctx, p, d.try_num, "{c}_NOT_DECIMAL", "num")
    if to == "integer":
        return _cast_step(ctx, p, d.try_int, "{c}_NOT_INTEGER", "num")
    if to in ("date", "datetime"):
        if to == "datetime":
            raise Unsupported("datetime casting (use 'date', or cast timestamps in the warehouse)")
        if p.get("dayfirst") and not fmt:
            raise Unsupported("day-first dates without an explicit format (set format to %d/%m/%Y)")
        if not fmt:
            ctx.notes.append("Date casts without a format accept ISO dates (YYYY-MM-DD) in most databases; the app also "
                             "infers formats like 03/22/2024. Set an explicit format for identical results.")
        return _cast_step(ctx, p, lambda e: d.try_date(e, fmt), "{c}_NOT_DATE", "date")
    if to == "boolean":
        t = ", ".join(d.lit(x) for x in sorted(TRUE_TOKENS))
        f = ", ".join(d.lit(x) for x in sorted(FALSE_TOKENS))
        return _cast_step(ctx, p, lambda e: f"CASE WHEN LOWER(TRIM({d.to_str(e)})) IN ({t}) THEN {d.bool_lit(True)} "
                                            f"WHEN LOWER(TRIM({d.to_str(e)})) IN ({f}) THEN {d.bool_lit(False)} END",
                          "{c}_NOT_BOOLEAN", "bool")
    raise Unsupported(f"type {to}")


def c_parse_numbers(ctx, p):
    d = ctx.d

    def build(e):
        s = f"TRIM({d.to_str(e)})"
        x = s
        for ch in ("$", "€", "£", "¥", "₹", "%", "(", ")", " "):
            x = f"REPLACE({x}, {d.lit(ch)}, '')"
        x = f"REPLACE(REPLACE({x}, '.', ''), ',', '.')" if p.get("european") else f"REPLACE({x}, ',', '')"
        n = d.try_num(x)
        n = f"CASE WHEN {s} LIKE '(%' THEN -({n}) ELSE {n} END"
        if p.get("percent", True):
            n = f"CASE WHEN {d.ends_with(s, '%')} THEN ({n}) / 100 ELSE {n} END"
        return n
    return _cast_step(ctx, {**p, "on_error": p.get("on_error", "quarantine")}, build, "{c}_UNPARSEABLE", "num")


def c_round_numbers(ctx, p):
    ctx.need(_cols(p))
    ctx.cte(ctx.select(replace={c: f"ROUND({ctx.d.q(c)}, {int(p.get('decimals', 2))})" for c in _cols(p)}))


def c_standardize_nulls(ctx, p):
    d = ctx.d
    toks = sorted({t.strip().upper() for t in str(p.get("tokens", "")).split(",")} | {""})
    lits = ", ".join(d.lit(t) for t in toks)
    rep = {c: f"CASE WHEN NULLIF(TRIM({d.q(c)}), '') IS NULL OR UPPER(TRIM({d.q(c)})) IN ({lits}) THEN NULL ELSE {d.q(c)} END"
           for c in _text_cols(ctx, p) if ctx.types.get(c, "text") == "text"}
    ctx.cte(ctx.select(replace=rep))


def c_replace_sentinel(ctx, p):
    d, c = ctx.d, p["column"]
    ctx.need([c])
    vals = [v.strip() for v in str(p.get("values", "")).split(",") if v.strip()]
    t, e = ctx.types.get(c, "text"), d.q(c)
    if t == "num":
        test = f"{e} IN ({', '.join(d.lit(float(v)) for v in vals)})"
    elif t == "date":
        test = f"{e} IN ({', '.join(d.date_lit(v) for v in vals)})"
    else:
        test = f"TRIM({e}) IN ({', '.join(d.lit(v) for v in vals)})"
    extra = [(f"CASE WHEN {test} THEN 1 ELSE 0 END", f"{c}_was_sentinel")] if p.get("add_flag", True) else []
    ctx.cte(ctx.select(replace={c: f"CASE WHEN {test} THEN NULL ELSE {e} END"}, extra=extra))
    ctx.cols += [a for _, a in extra]


def c_add_missing_indicator(ctx, p):
    ctx.need(_cols(p))
    extra = [(f"CASE WHEN {ctx.d.q(c)} IS NULL THEN 1 ELSE 0 END", f"{c}_was_missing") for c in _cols(p)]
    ctx.cte(ctx.select(extra=extra))
    ctx.cols += [a for _, a in extra]


def c_fill_nulls(ctx, p):
    d = ctx.d
    ctx.need(_cols(p))
    fitted = p.get("fitted") or {}
    rep, extra = {}, []
    for c in _cols(p):
        if c not in fitted:
            raise Unsupported(f"fill value for '{c}' was not fitted (re-add the step)")
        v = fitted[c]
        if ctx.types.get(c) == "date" and isinstance(v, str):
            lit = d.date_lit(v)
        elif ctx.types.get(c) == "num" and isinstance(v, str):
            try:
                lit = d.lit(float(v))
            except ValueError:
                raise Unsupported(f"text fill value '{v}' for numeric column '{c}'")
        else:
            lit = d.lit(v)
        if p.get("add_indicator", True) and f"{c}_was_missing" not in ctx.cols:
            extra.append((f"CASE WHEN {d.q(c)} IS NULL THEN 1 ELSE 0 END", f"{c}_was_missing"))
        rep[c] = f"COALESCE({d.q(c)}, {lit})"
    ctx.cte(ctx.select(replace=rep, extra=extra))
    ctx.cols += [a for _, a in extra]


def c_drop_rows_with_nulls(ctx, p):
    cols = _cols(p) or list(ctx.cols)
    ctx.need(cols)
    joiner = " OR " if p.get("how", "any") == "any" else " AND "
    bad = "(" + joiner.join(f"{ctx.d.q(c)} IS NULL" for c in cols) + ")"
    ctx.reject(bad, "NULL_IN_REQUIRED_FIELD")
    ctx.cte(ctx.select(where=f"NOT {bad}"))


def c_filter_rows(ctx, p):
    ctx.need([p["column"]])
    m = truthy(cond(ctx, p['column'], p['operator'], p.get('value')))
    keep = m if p.get("action", "keep matching") == "keep matching" else f"NOT {m}"
    reason = f"FILTERED_{p['column']}_{p['operator']}".upper().replace(" ", "_")
    ctx.reject(f"NOT ({keep})", reason)
    ctx.cte(ctx.select(where=keep))


def c_remove_duplicates(ctx, p):
    d = ctx.d
    keys = _cols(p) or list(ctx.cols)
    ctx.need(keys)
    part = ", ".join(d.q(c) for c in keys)
    order = p.get("order_by")
    if order:
        ctx.need([order])
        desc = p.get("descending", True)
        if p.get("keep", "first") == "last":
            desc = not desc
        # pandas sorts nulls last in both directions; databases disagree, so make it explicit
        ob = f"CASE WHEN {d.q(order)} IS NULL THEN 1 ELSE 0 END, {d.q(order)} {'DESC' if desc else 'ASC'}"
        ctx.notes.append("Duplicates: ties in the 'order by' column are broken arbitrarily in SQL.")
    else:
        ob = d.no_order() if d.k in ("mssql", "snowflake", "oracle") else part
        ctx.notes.append("Duplicates without 'order by' keep an arbitrary row of each group in SQL.")
    rn = f"ROW_NUMBER() OVER (PARTITION BY {part} ORDER BY {ob})"
    action = p.get("action", "quarantine extras")
    if action == "flag only":
        extra = [(f"CASE WHEN {rn} > 1 THEN 1 ELSE 0 END", "is_duplicate"),
                 (f"DENSE_RANK() OVER (ORDER BY {part})", "duplicate_group")]
        ctx.cte(ctx.select(extra=extra))
        ctx.cols += ["is_duplicate", "duplicate_group"]
        return
    ctx.cte(ctx.select(extra=[(rn, "_rn")]))
    if action == "quarantine extras":
        ctx.reject(f"{d.q('_rn')} > 1", "DUPLICATE")
    ctx.cte(ctx.select(where=f"{d.q('_rn')} = 1"))


def c_remove_blank_rows(ctx, p):
    d = ctx.d
    parts = [f"NULLIF(TRIM({d.to_str(d.q(c))}), '') IS NULL" if ctx.types.get(c) == "text" else f"{d.q(c)} IS NULL"
             for c in ctx.cols]
    ctx.cte(ctx.select(where="NOT (" + " AND ".join(parts) + ")"))


def c_keep_rows(ctx, p):
    if p.get("mode") != "keep top":
        raise Unsupported(f"'{p.get('mode')}' (tables have no row order in SQL)")
    ctx.notes.append("Keep top rows: without ORDER BY the database returns an arbitrary set.")
    ctx.cte(ctx.d.select_limit(ctx.prev, int(p.get("count", 1))))


def c_handle_outliers(ctx, p):
    d = ctx.d
    fitted = p.get("fitted") or {}
    rep, extra, bad = {}, [], []
    action = p.get("action", "flag")
    for c in _cols(p):
        if c not in fitted:
            continue
        lo, hi = (d.lit(float(x)) for x in fitted[c])
        e = d.q(c)
        out = f"({e} < {lo} OR {e} > {hi})"
        capped = f"CASE WHEN {e} < {lo} THEN {lo} WHEN {e} > {hi} THEN {hi} ELSE {e} END"
        if action == "flag":
            extra.append((f"CASE WHEN {out} THEN 1 ELSE 0 END", f"is_outlier_{c}"))
        elif action == "cap into new column":
            extra.append((capped, f"{c}_capped"))
        elif action == "cap in place":
            rep[c] = capped
        else:
            bad.append(out)
    if bad:
        cond_sql = "(" + " OR ".join(bad) + ")"
        ctx.reject(cond_sql, "OUTLIER")
        ctx.cte(ctx.select(where=f"NOT {cond_sql}"))
    else:
        ctx.cte(ctx.select(replace=rep, extra=extra))
        ctx.cols += [a for _, a in extra]


def c_map_values(ctx, p):
    d, c = ctx.d, p["column"]
    ctx.need([c])
    mp = p.get("mapping") or {}
    e = d.q(c)
    if not mp:
        raise Unsupported("an empty mapping")
    whens = " ".join(f"WHEN {d.to_str(e)} = {d.lit(k)} THEN {d.lit(v)}" for k, v in mp.items())
    un = {"keep": d.to_str(e), "null": "NULL", "UNKNOWN": d.lit("UNKNOWN")}[p.get("unmapped", "keep")]
    expr = f"CASE {whens} WHEN {e} IS NULL THEN NULL ELSE {un} END"
    if p.get("new_column"):
        ctx.cte(ctx.select(extra=[(expr, f"{c}_clean")]))
        ctx.cols.append(f"{c}_clean")
        ctx.types[f"{c}_clean"] = "text"
    else:
        ctx.cte(ctx.select(replace={c: expr}))


def c_group_by(ctx, p):
    d = ctx.d
    keys = _cols(p)
    ctx.need(keys)
    aggs = parse_aggs(p.get("aggregations", ""))
    ctx.need([c for c, _ in aggs])
    items = [d.q(k) for k in keys]
    new_cols = list(keys)
    if not aggs:
        items.append(f"COUNT(*) AS {d.q('count')}")
        new_cols.append("count")
    for c, f in aggs:
        e = d.q(c)
        expr = {"sum": f"SUM({e})", "mean": f"AVG({e})", "min": f"MIN({e})", "max": f"MAX({e})",
                "count": f"COUNT({e})", "nunique": f"COUNT(DISTINCT {e})", "std": lambda: d.stddev(e),
                "median": lambda: d.median(e)}.get(f)
        if expr is None:
            raise Unsupported(f"aggregate '{f}'")
        expr = expr() if callable(expr) else expr
        items.append(f"{expr} AS {d.q(f'{c}_{f}')}")
        new_cols.append(f"{c}_{f}")
    sql = "SELECT " + ",\n       ".join(items) + f"\nFROM {ctx.prev}" + (
        "\nGROUP BY " + ", ".join(d.q(k) for k in keys) if keys else "")
    ctx.cte(sql)
    ctx.types = {c: ctx.types.get(c, "num") for c in new_cols}
    ctx.cols = new_cols


COMPILERS = {k[2:]: v for k, v in globals().items() if k.startswith("c_")}


# ---------------------------------------------------------------- main entry
@dataclass
class SqlPlan:
    dialect: str
    select_sql: str
    statements: list[str]
    preview_sql: str
    unsupported: list[tuple[int, str, str]]
    notes: list[str]
    columns: list[str]


def compile_recipe(steps: list[Step], columns: list[str], types: dict[str, str], dialect: str,
                   source: tuple, target: tuple, mode: str = "table", replace_target: bool = False) -> SqlPlan:
    d = D(dialect)
    ctx = Ctx(d, list(map(str, columns)), dict(types))
    unsupported = []
    for i, st in enumerate(steps):
        if not st.enabled:
            continue
        ctx.step_no = i + 1
        op = OPS[st.op]
        if st.op == "sort":
            ctx.notes.append(f"Step {i + 1} (sort) skipped: table row order is not stored in SQL.")
            continue
        fn = COMPILERS.get(op.sql or "")
        if fn is None:
            unsupported.append((i + 1, op.label, "no SQL equivalent; run it in the app (load → clean → write back)"))
            break
        snapshot = (list(ctx.cols), dict(ctx.types), list(ctx.ctes), ctx.prev, ctx._n, list(ctx.rejects))
        try:
            fn(ctx, st.params)
        except Unsupported as e:
            ctx.cols, ctx.types, ctx.ctes, ctx.prev, ctx._n, ctx.rejects = snapshot
            unsupported.append((i + 1, op.label, f"{d.k} can't do {e}"))
            break
    src = d.qn(*source)
    ctes = [("src", f"SELECT * FROM {src}")] + ctx.ctes
    with_sql = "WITH " + ",\n".join(f"{n} AS (\n{_indent(s)}\n)" for n, s in ctes)
    final = f"SELECT * FROM {ctx.prev}"
    select_sql = f"{with_sql}\n{final}"
    tgt = d.qn(*target)
    statements = []
    if mode == "select":
        pass
    else:
        if replace_target:
            statements.append(_drop(d, tgt, mode))
        statements.append(_create(d, tgt, with_sql, ctx.prev, mode))
        for step_no, rel, where, reason in ctx.rejects:
            rtgt = d.qn(*target[:-1], f"{target[-1]}_rejects_step{step_no}")
            upto = [c for c in ctes if c[0] == "src" or int(c[0][1:]) <= int(rel[1:] if rel != "src" else 0)]
            w = "WITH " + ",\n".join(f"{n} AS (\n{_indent(s)}\n)" for n, s in upto)
            body = f"{w}\nSELECT {rel}.*, {d.lit(reason)} AS {d.q('_reject_reason')} FROM {rel}\nWHERE {where}"
            if replace_target:
                statements.append(_drop(d, rtgt, "table"))
            statements.append(_create_from_body(d, rtgt, body))
    preview = f"{with_sql}\n{d.select_limit(ctx.prev, 200)}"
    return SqlPlan(d.k, select_sql, statements, preview, unsupported, list(dict.fromkeys(ctx.notes)), ctx.cols)


def _indent(s: str) -> str:
    return "\n".join("  " + line for line in s.splitlines())


def _drop(d: D, tgt: str, mode: str) -> str:
    kind = "VIEW" if mode == "view" else "TABLE"
    if d.k == "oracle":
        return f"BEGIN EXECUTE IMMEDIATE 'DROP {kind} {tgt.replace(chr(39), chr(39) * 2)}'; EXCEPTION WHEN OTHERS THEN NULL; END;"
    return f"DROP {kind} IF EXISTS {tgt}"


def _create(d: D, tgt: str, with_sql: str, last: str, mode: str) -> str:
    if mode == "view":
        return f"CREATE VIEW {tgt} AS\n{with_sql}\nSELECT * FROM {last}"
    return _create_from_body(d, tgt, f"{with_sql}\nSELECT * FROM {last}")


def _create_from_body(d: D, tgt: str, body: str) -> str:
    if d.k == "mssql":
        # T-SQL has no CREATE TABLE AS: SELECT ... INTO must be the final SELECT of the CTE statement
        head, _, tail = body.rpartition("\nSELECT ")
        sel, _, frm = tail.partition(" FROM ")
        return f"{head}\nSELECT {sel} INTO {tgt} FROM {frm}"
    if d.k == "mysql":
        return f"CREATE TABLE {tgt} AS\nSELECT * FROM (\n{body}\n) AS _clean"
    return f"CREATE TABLE {tgt} AS\n{body}"


def pandas_types(df) -> dict[str, str]:
    import pandas as pd
    out = {}
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_bool_dtype(s):
            out[str(c)] = "bool"
        elif pd.api.types.is_numeric_dtype(s):
            out[str(c)] = "num"
        elif pd.api.types.is_datetime64_any_dtype(s):
            out[str(c)] = "date"
        else:
            out[str(c)] = "text"
    return out
