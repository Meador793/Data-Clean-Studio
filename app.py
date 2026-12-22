"""DataClean Studio — local data cleaning workbench.

Run:  streamlit run app.py
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from core import drift, report, skins, sources
from core.secure import encrypt_bytes
from core.guides import GuideLibrary
from core.llm import (INSTALL_HINT, LLMError, LocalLLM, MODELS_DIR, ask, dataset_context, distinct_values, list_models,
                      normalize_values, save_upload, suggest_plan)
from core.profile import health_check, near_duplicate_labels, profile, quality_score
from core.recommend import ANALYSIS_TYPES, DOMAINS, recommend
from core.sqlgen import DIALECT_KEYS, compile_recipe, dialect_key, pandas_types
from core import views as mcpviews
from core.steps import OPS, Step, StepError, load_recipe, new_step, recipe_json, run_pipeline

APP_DIR = Path(__file__).resolve().parent
SEV_ICON = {"high": "🔴", "medium": "🟠", "low": "🔵", "info": "⚪"}

st.set_page_config(page_title="DataClean Studio", page_icon="🧹", layout="wide")
SKIN_FILE = APP_DIR / "workspace" / "skin.txt"
if "skin" not in st.session_state:
    try:
        st.session_state.skin = SKIN_FILE.read_text().strip() if SKIN_FILE.exists() else skins.DEFAULT
    except OSError:
        st.session_state.skin = skins.DEFAULT
if st.session_state.skin not in skins.SKINS:
    st.session_state.skin = skins.DEFAULT
if skins.apply(st, st.session_state.skin):
    st.rerun()
_SK = skins.SKINS[st.session_state.skin]
INK, MUTED, ACCENT = _SK["text"], _SK["muted"], _SK["chart"]
st.markdown(skins.css(st.session_state.skin), unsafe_allow_html=True)


# ====================================================================== state
def S():
    return st.session_state


def init():
    defaults = {"datasets": {}, "active": None, "engines": {}, "rev": 0, "cache": {}, "llm": None,
                "ai_cache": {}, "chat": [], "domain": list(DOMAINS)[0], "analysis": ANALYSIS_TYPES[0],
                "target": None, "history": {}, "selected_step": {}, "flash": None}
    for k, v in defaults.items():
        if k not in S():
            S()[k] = v


init()


@st.cache_resource
def guides() -> GuideLibrary:
    return GuideLibrary()


def bump():
    S().rev += 1
    S().cache = {}


def flash(msg: str, kind: str = "success"):
    S().flash = (kind, msg)


def add_dataset(name: str, df: pd.DataFrame, source: dict):
    base, i = name, 2
    while name in S().datasets:
        name, i = f"{base} ({i})", i + 1
    S().datasets[name] = {"raw": df, "steps": [], "source": source}
    S().active = name
    bump()
    return name


def steps_of(name=None) -> list[Step]:
    return S().datasets[name or S().active]["steps"]


def set_steps(steps: list[Step], name=None):
    name = name or S().active
    S().history.setdefault(name, []).append([Step.from_dict(s.to_dict()) for s in steps_of(name)])
    S().history[name] = S().history[name][-30:]
    S().datasets[name]["steps"] = steps
    bump()


def result(name=None, upto=None, _stack=()):
    name = name or S().active
    key = ("res", name, upto, S().rev)
    if key in S().cache:
        return S().cache[key]
    if name in _stack:
        raise StepError(f"Circular reference between datasets: {' → '.join(_stack + (name,))}")
    d = S().datasets[name]

    def get_other(other):
        if other not in S().datasets:
            raise StepError(f"Dataset '{other}' is not loaded")
        return result(other, None, _stack + (name,)).df
    res = run_pipeline(d["raw"], d["steps"], upto, get_other, name)
    S().cache[key] = res
    return res


def prof_of(df: pd.DataFrame, tag: str):
    key = ("prof", tag, S().rev)
    if key not in S().cache:
        s, p = profile(df)
        S().cache[key] = (s, p, quality_score(s, p))
    return S().cache[key]


def recs_for(name: str):
    res = result(name)
    s, p, _ = prof_of(res.df, f"out:{name}")
    key = ("recs", name, S().rev, S().domain, S().analysis, S().target)
    if key not in S().cache:
        S().cache[key] = recommend(res.df, s, p, S().domain, S().analysis, S().target)
    return S().cache[key]


def add_step(op_key: str, params: dict, note: str = "", name=None):
    name = name or S().active
    steps = list(steps_of(name))
    sel = S().selected_step.get(name)
    pos = len(steps) if sel is None else sel + 1
    base = result(name, pos).df
    try:
        st_obj = new_step(op_key, params, base, note)
    except StepError as e:
        flash(str(e), "error")
        return False
    steps.insert(pos, st_obj)
    set_steps(steps, name)
    if sel is not None:
        S().selected_step[name] = pos
    return True


def pii_columns(name) -> set[str]:
    return {r.column for r in recs_for(name) if "pii" in r.tags}


# ====================================================================== shared widgets
def param_form(op_key: str, df: pd.DataFrame, prefix: str, preset: dict | None = None) -> dict:
    o, preset, cols, vals = OPS[op_key], preset or {}, list(df.columns), {}
    others = [n for n in S().datasets if n != S().active]
    for p in o.params:
        k = f"{prefix}:{op_key}:{p.name}"
        label = p.label or p.name.replace("_", " ").capitalize()
        default = preset.get(p.name, p.default)
        if p.kind == "column":
            opts = [None] + cols if p.name in ("order_by",) else cols
            idx = opts.index(default) if default in opts else 0
            vals[p.name] = st.selectbox(label, opts, index=idx if opts else None, key=k) if opts else None
        elif p.kind == "columns":
            vals[p.name] = st.multiselect(label, cols, default=[c for c in (default or []) if c in cols], key=k)
        elif p.kind == "int":
            vals[p.name] = int(st.number_input(label, value=int(default or 0), step=1, key=k))
        elif p.kind == "float":
            vals[p.name] = float(st.number_input(label, value=float(default or 0), key=k))
        elif p.kind == "bool":
            vals[p.name] = st.checkbox(label, value=bool(default), key=k)
        elif p.kind == "choice":
            vals[p.name] = st.selectbox(label, p.options, index=p.options.index(default) if default in p.options else 0, key=k)
        elif p.kind == "dataset":
            vals[p.name] = st.selectbox(label, others, key=k) if others else None
            if not others:
                st.caption("Load another dataset first.")
        elif p.kind == "json":
            txt = st.text_area(label, value=json.dumps(default or {}, ensure_ascii=False, indent=1), key=k, height=140)
            try:
                vals[p.name] = json.loads(txt or "{}")
            except json.JSONDecodeError:
                st.error("Mapping must be valid JSON, e.g. {\"usa\": \"USA\"}")
                vals[p.name] = default or {}
        else:
            vals[p.name] = st.text_input(label, value="" if default is None else str(default), key=k)
    return vals


def bar_chart(data: pd.DataFrame, x: str, y: str, title: str, fmt: str = ",.0f", height: int | None = None):
    h = height or 30 * len(data) + 20
    chart = (alt.Chart(data, title=alt.TitleParams(title, anchor="start", color=INK, fontSize=14))
             .mark_bar(color=ACCENT, cornerRadiusEnd=4)
             .encode(x=alt.X(f"{x}:Q", title=None, axis=alt.Axis(grid=True, gridColor=_SK["border"], labelColor=MUTED, format=fmt)),
                     y=alt.Y(f"{y}:N", sort="-x", title=None, axis=alt.Axis(labelColor=INK, labelLimit=220)),
                     tooltip=[alt.Tooltip(y, title=y), alt.Tooltip(x, title=x, format=fmt)])
             .properties(height=h).configure_view(stroke=None))
    st.altair_chart(chart, width="stretch", height=h + 60)  # + title and axis


def download(target, label, data, file_name, *args, **kw):
    """Every download goes through here so 'Encrypt downloads' covers all of them (encryption at rest)."""
    pw = S().get("enc_pw")
    if pw:
        raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        data = encrypt_bytes(raw, pw, S()["enc_salt"])
        file_name, label, args, kw = f"{file_name}.enc", f"🔒 {label}", (), {**kw, "mime": "application/octet-stream"}
    return target.download_button(label, data, file_name, *args, **kw)


def health_of(name: str):
    raw = S().datasets[name]["raw"]
    key = (name, id(raw))
    store = S().setdefault("health", {})
    if key not in store:
        store[key] = health_check(raw)
    return store[key]


def health_note(name: str) -> str:
    h, _, _ = health_of(name)
    return (f" · Health check: {h['missing_cells']:,} missing values ({h['disguised_missing']:,} disguised) in "
            f"{h['columns_with_missing']} columns, outliers in {h['columns_with_outliers']} columns.")


def health_panel(name: str):
    h, miss, outl = health_of(name)
    st.divider()
    st.subheader(f"Health check · {name}")
    st.caption("Runs automatically on every load, on the raw data. Missing values include disguised ones: blank text, "
               "'N/A'-style tokens, codes like -999 and placeholder dates. Outliers use Tukey fences (1.5× / 3× IQR) "
               "and a robust z-score (MAD > 3.5). Nothing is changed until you add a step.")
    m = st.columns(4)
    m[0].metric("Missing values", f"{h['missing_cells']:,}", help="Real empties plus disguised missing values")
    m[1].metric("Disguised as values", f"{h['disguised_missing']:,}", help="Invisible to normal null checks")
    m[2].metric("Columns with outliers", h["columns_with_outliers"])
    m[3].metric("Extreme outliers (3× IQR)", f"{h['extreme_outliers']:,}")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Missing values by column**")
        if miss.empty:
            st.success("No missing values found.")
        else:
            st.dataframe(miss, hide_index=True, column_config={
                "missing_%": st.column_config.ProgressColumn("missing %", min_value=0, max_value=100, format="%.1f%%")})
            fix_cols = miss.loc[(miss["null_tokens"] + miss["blank_text"]) > 0, "column"].tolist()
            if fix_cols and st.button(f"Turn disguised nulls into real nulls ({len(fix_cols)} columns)", key=f"hc_null_{name}"):
                add_step("standardize_nulls", {"columns": fix_cols}, note="Health check: disguised missing values")
                flash("Added a step. Sentinel codes like -999 need your confirmation: see Profile & recommendations.")
                st.rerun()
    with right:
        st.markdown("**Outliers by column**")
        if outl.empty:
            st.success("No outliers found.")
        else:
            st.dataframe(outl, hide_index=True, column_config={
                "outliers_%": st.column_config.ProgressColumn("outliers %", min_value=0, max_value=100, format="%.1f%%")})
            num_cols = outl.loc[~outl["stored_as_text"], "column"].tolist()
            if num_cols and st.button(f"Flag outliers in a new column ({len(num_cols)} columns)", key=f"hc_out_{name}"):
                add_step("handle_outliers", {"columns": num_cols, "method": "IQR", "k": 3.0, "action": "flag"},
                         note="Health check: flag extreme values for review")
                flash("Added an outlier flag step. Values are kept; decide error vs real before removing anything.")
                st.rerun()
            if outl["stored_as_text"].any():
                st.caption("Columns marked *stored_as_text* hold numbers as text: convert them first (Profile tab).")


def dataset_picker_needed() -> bool:
    if not S().datasets:
        st.info("Load a file or a database table in **Load data** to start. "
                "Or click **Load sample data** there to try the app with a deliberately messy table.")
        return True
    return False


# ====================================================================== sidebar
with st.sidebar:
    names = list(skins.SKINS)
    pick = st.selectbox("Skin", names, index=names.index(S().skin), format_func=lambda n: f"{n} · {skins.SKINS[n]['blurb']}")
    if pick != S().skin:
        S().skin = pick
        try:
            SKIN_FILE.parent.mkdir(exist_ok=True)
            SKIN_FILE.write_text(pick)
        except OSError:
            pass
        st.rerun()
    if S().datasets:
        names = list(S().datasets)
        S().active = st.radio("Datasets", names, index=names.index(S().active) if S().active in names else 0)
        d = S().datasets[S().active]
        src = d["source"]
        st.caption(f"Source: {src.get('label', src.get('type'))} · {len(d['raw']):,} raw rows · {len(d['steps'])} steps")
        with st.expander("Rename or remove"):
            new = st.text_input("New name", value=S().active, key="rename_ds")
            c1, c2 = st.columns(2)
            if c1.button("Rename", width="stretch") and new and new != S().active and new not in S().datasets:
                S().datasets = {(new if k == S().active else k): v for k, v in S().datasets.items()}
                S().active = new
                bump()
                st.rerun()
            if c2.button("Remove", width="stretch"):
                S().datasets.pop(S().active)
                S().active = next(iter(S().datasets), None)
                bump()
                st.rerun()
    st.divider()
    st.markdown("**Cleaning rules**")
    S().domain = st.selectbox("Role (which guide applies)", list(DOMAINS), index=list(DOMAINS).index(S().domain),
                              help="Changes the recommendations, e.g. accounting never imputes, quant never caps outliers.")
    S().analysis = st.selectbox("Analysis type", ANALYSIS_TYPES, index=ANALYSIS_TYPES.index(S().analysis),
                                help="The question decides the cleaning: missing values are treated differently for "
                                     "dashboards, ML and statistics.")
    if S().datasets:
        cols = [None] + list(result().df.columns)
        S().target = st.selectbox("Target / label column (optional)", cols,
                                  index=cols.index(S().target) if S().target in cols else 0,
                                  help="Never imputed; missing labels are escalated.")
    st.caption(DOMAINS[S().domain]["note"])
    st.divider()
    st.markdown("**Data protection**")
    enc = st.toggle("Encrypt downloads", value=bool(S().get("enc_pw")),
                    help="Every file you download is encrypted with AES-256-GCM using your passphrase. "
                         "Decrypt with: python -m core.secure decrypt <file.enc> <output>")
    if enc:
        pw1 = st.text_input("Passphrase (8+ characters)", type="password", key="pw1")
        pw2 = st.text_input("Repeat passphrase", type="password", key="pw2")
        if pw1 and pw1 == pw2 and len(pw1) >= 8:
            if S().get("enc_pw") != pw1:
                S()["enc_pw"], S()["enc_salt"] = pw1, os.urandom(16)
            st.caption("🔒 Downloads are encrypted (.enc). The passphrase is kept in memory only and can't be recovered.")
        else:
            S()["enc_pw"] = None
            st.caption("Enter a matching passphrase of at least 8 characters to turn encryption on.")
    else:
        S()["enc_pw"] = None
    if S().llm:
        st.success(f"AI model loaded: {S().llm.name}", icon="🧠")

if S().flash:
    kind, msg = S().flash
    getattr(st, kind)(msg)
    S().flash = None

if S().datasets:
    _r = result()
    st.markdown(skins.hero(len(S().datasets[S().active]["raw"]), sum(x.enabled for x in steps_of()), len(_r.df),
                           len(_r.quarantine), S().active), unsafe_allow_html=True)
else:
    st.markdown(skins.hero(None, 0, None, 0, None), unsafe_allow_html=True)
tabs = st.tabs(["Load data", "Profile & recommendations", "Clean (Applied Steps)", "AI assistant",
                "SQL database", "Compare & drift", "Export & report", "Guides", "AI connections (MCP)"])


# ====================================================================== 1. load
with tabs[0]:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Files")
        st.caption("CSV, TSV, TXT, Excel (every sheet), JSON / JSON Lines, Parquet, Feather.")
        ups = st.file_uploader("Choose files", type=[t for t in sources.FILE_TYPES if t not in ("sqlite", "sqlite3", "db", "duckdb")],
                               accept_multiple_files=True)
        c1, c2, c3 = st.columns(3)
        detect = c1.checkbox("Detect types", value=True, help="Only converts a text column when every value converts "
                                                                "losslessly. IDs like 00123 stay text.")
        header_row = c2.number_input("Header row", min_value=-1, value=0, help="0 = first row. -1 = no header.")
        delim = c3.selectbox("Delimiter", ["auto", ",", ";", "\\t", "|"])
        if st.button("Load files", type="primary", disabled=not ups):
            for up in ups:
                try:
                    got = sources.read_file(up.name, up.getvalue(), detect, None,
                                            None if delim == "auto" else delim.replace("\\t", "\t"), int(header_row))
                    for nm, df in got.items():
                        add_dataset(nm, df, {"type": "file", "label": up.name, "file": up.name})
                    flash(f"Loaded {', '.join(got)}" + health_note(S().active))
                except Exception as e:
                    st.error(f"{up.name}: {e}")
            st.rerun()
        if st.button("Load sample data"):
            got = sources.read_file("messy_customers.csv", (APP_DIR / "samples" / "messy_customers.csv").read_bytes())
            for nm, df in got.items():
                add_dataset(nm, df, {"type": "file", "label": "sample: messy_customers.csv"})
            flash("Loaded the sample." + health_note(S().active))
            st.rerun()

    with right:
        st.subheader("SQL database or warehouse")
        dialect = st.selectbox("Database", list(sources.DIALECTS))
        drv, port, pkg, template = sources.DIALECTS[dialect]
        st.caption(f"Driver: `pip install {pkg}`")
        mode = "file" if drv in ("sqlite", "duckdb") else st.radio(
            "Connect with", ["Fields", "Connection URL"], horizontal=True,
            index=1 if drv in ("snowflake", "bigquery", "databricks") else 0)
        url = None
        if mode == "file":
            sample_db = APP_DIR / "samples" / "sample_warehouse.sqlite"
            if drv == "sqlite" and not sample_db.exists():
                sources.make_sample_db(APP_DIR / "samples" / "messy_customers.csv", sample_db)
            path = st.text_input("Database file path", value=str(APP_DIR / "samples" / "sample_warehouse.sqlite")
                                 if drv == "sqlite" else "")
            dbfile = st.file_uploader("…or upload a SQLite file (kept in memory only, never saved to disk)",
                                      type=["sqlite", "sqlite3", "db"], key="dbup") if drv == "sqlite" else None
            if dbfile is not None:
                url = "upload"
            elif path:
                url = sources.build_url(dialect, path=path)
        elif mode == "Fields":
            c1, c2 = st.columns([3, 1])
            host = c1.text_input("Host", value="localhost")
            prt = c2.number_input("Port", value=port or 0, step=1)
            database = st.text_input("Database")
            c1, c2 = st.columns(2)
            user = c1.text_input("User")
            pw = c2.text_input("Password", type="password", help="Used for this session only; never saved or logged.")
            extra = {}
            if drv.startswith("mssql"):
                extra = {"driver": st.text_input("ODBC driver", value="ODBC Driver 18 for SQL Server")}
                if st.checkbox("Windows authentication (Trusted_Connection)"):
                    extra["Trusted_Connection"] = "yes"
                    user = pw = ""
            url = sources.build_url(dialect, host, int(prt) or None, database, user, pw, extra)
        else:
            raw_url = st.text_input("SQLAlchemy URL", value=template, type="password",
                                    help="Hidden because URLs often contain passwords or tokens.")
            url = raw_url or None
        require_tls, verify, ca_file = True, True, ""
        if mode != "file" and drv not in ("snowflake", "bigquery", "databricks"):
            c1, c2 = st.columns(2)
            require_tls = c1.checkbox("Require encrypted connection (TLS)", value=True,
                                      help="Data read from and written to the database is encrypted in transit. "
                                           "The connection is refused if the server can't encrypt it.")
            verify = c2.checkbox("Verify server certificate", value=True, disabled=not require_tls,
                                 help="Untick only for servers with self-signed certificates. Traffic stays encrypted.")
            ca_file = st.text_input("CA certificate file (optional)", placeholder=r"e.g. C:\certs\rds-global-bundle.pem",
                                    help="For servers signed by a private CA, such as Amazon RDS or a company CA.",
                                    disabled=not (require_tls and verify))
            if not require_tls:
                st.warning("Data will travel unencrypted. Use only on a network you fully trust.")
        elif mode != "file":
            st.caption("🔒 This service only accepts HTTPS (TLS) connections.")
        if st.button("Connect", type="primary", disabled=url is None):
            try:
                if url == "upload":
                    eng, transport = sources.sqlite_from_bytes(dbfile.getvalue()), "In memory: the uploaded file is not saved to disk"
                    label = f"{dialect} · uploaded {dbfile.name} (in memory)"
                else:
                    eng, transport = sources.connect(url, require_tls, verify, ca_file.strip() or None)
                    label = f"{dialect} · {eng.url.render_as_string(hide_password=True)}"
                S().setdefault("transport", {})[label] = transport
                S().engines[label] = eng
                S()["active_engine"] = label
                flash(f"Connected: {label}")
                st.rerun()
            except sources.SourceError as e:
                st.error(str(e))

        if S().engines:
            st.divider()
            ek = st.selectbox("Connection", list(S().engines),
                              index=list(S().engines).index(S().get("active_engine")) if S().get("active_engine") in S().engines else 0)
            eng = S().engines[ek]
            tr = S().get("transport", {}).get(ek, "")
            (st.warning if tr.startswith("NOT") else st.caption)(("🔓 " if tr.startswith("NOT") else "🔒 ") + tr)
            try:
                objs = sources.list_objects(eng)
            except Exception as e:
                objs = {}
                st.error(f"Could not list tables: {sources._scrub(str(e))}")
            how = st.radio("Load", ["Table or view", "Read-only SQL query"], horizontal=True)
            limit = st.number_input("Row limit (0 = all rows)", min_value=0, value=100_000, step=10_000,
                                    help="Profiling and in-app cleaning use these rows. In-database SQL (SQL tab) "
                                         "always runs on the full table.")
            if how == "Table or view":
                schema = st.selectbox("Schema", list(objs) or [""])
                table = st.selectbox("Table", objs.get(schema, []))
                c1, c2 = st.columns(2)
                if c1.button("Count rows", disabled=not table):
                    try:
                        st.info(f"{sources.row_count(eng, table, schema or None):,} rows")
                    except Exception as e:
                        st.error(sources._scrub(str(e)))
                if c2.button("Load table", type="primary", disabled=not table):
                    try:
                        df = sources.read_table(eng, table, schema or None, limit or None)
                        nm = table.replace(" (view)", "")
                        add_dataset(nm, df, {"type": "db", "engine": ek, "schema": schema or None, "table": nm,
                                             "dialect": eng.dialect.name, "limit": limit, "label": f"{ek} → {schema}.{nm}"})
                        flash(f"Loaded {len(df):,} rows from {nm}" + (" (row limit reached)" if limit and len(df) >= limit else "")
                              + health_note(S().active))
                        st.rerun()
                    except Exception as e:
                        st.error(sources._scrub(str(e)))
            else:
                q = st.text_area("SELECT query", height=120, placeholder="SELECT * FROM sales.orders WHERE order_date >= '2024-01-01'")
                qname = st.text_input("Dataset name", value="query_result")
                if st.button("Run query", type="primary", disabled=not q.strip()):
                    try:
                        df = sources.read_query(eng, q, limit or None)
                        add_dataset(qname, df, {"type": "query", "engine": ek, "sql": sources.validate_select(q),
                                                "dialect": eng.dialect.name, "label": f"{ek} → query"})
                        flash(f"Loaded {len(df):,} rows" + health_note(S().active))
                        st.rerun()
                    except Exception as e:
                        st.error(sources._scrub(str(e)))
            st.caption("Tip: connect with a read-only database user. Write-back always creates new tables.")

    if S().datasets:
        health_panel(S().active)


# ====================================================================== 2. profile
with tabs[1]:
    if not dataset_picker_needed():
        name = S().active
        res = result(name)
        raw_s, raw_p, raw_q = prof_of(S().datasets[name]["raw"], f"raw:{name}")
        s, p, q = prof_of(res.df, f"out:{name}")
        m = st.columns(6)
        m[0].metric("Rows", f"{s['rows']:,}", delta=f"{s['rows'] - raw_s['rows']:,}" if s['rows'] != raw_s['rows'] else None)
        m[1].metric("Columns", s["columns"])
        m[2].metric("Quality score", q, delta=round(q - raw_q, 1) if q != raw_q else None,
                    help="50% completeness, 25% uniqueness, 25% validity (whitespace, null tokens, encoding).")
        m[3].metric("Duplicate rows", f"{s['duplicate_rows']:,}")
        m[4].metric("Empty cells", f"{s['null_cells_pct']}%")
        m[5].metric("Quarantined", f"{len(res.quarantine):,}")
        if s["sampled"]:
            st.caption(f"Profiled a random sample of {s['profiled_rows']:,} rows.")
        st.caption("Everything here describes the data **after** your Applied Steps. Add a fix, and the profile updates.")

        recs = recs_for(name)
        left, right = st.columns([3, 2], gap="large")
        with left:
            st.subheader(f"Recommendations ({len(recs)})")
            safe_ids = ("blank_rows", "invis:", "ws:", "enc:", "nulltok:", "names")
            # header cleanup renames columns, so it goes last or the other fixes would point at old names
            safe = sorted([r for r in recs if r.action and r.id.startswith(safe_ids)], key=lambda r: r.id == "names")
            c1, c2 = st.columns([2, 3])
            if c1.button(f"Apply {len(safe)} safe fixes", type="primary", disabled=not safe,
                         help="Header cleanup, whitespace, invisible characters, encoding, null tokens, blank rows. "
                              "Nothing that removes, imputes or merges values."):
                for r in safe:
                    add_step(r.action["op"], r.action["params"], note=f"Recommendation: {r.title}")
                flash(f"Added {len(safe)} steps. Review them in the Clean tab.")
                st.rerun()
            sev = c2.multiselect("Show", ["high", "medium", "low", "info"], default=["high", "medium", "low", "info"],
                                 label_visibility="collapsed")
            for i, r in enumerate([r for r in recs if r.severity in sev]):
                with st.expander(f"{SEV_ICON[r.severity]} {r.title}" + ("  ·  needs a human" if r.escalate else "")):
                    st.markdown(r.why)
                    st.caption(f"{r.category} · Guide: `{r.guide}`")
                    if r.action:
                        o = OPS[r.action["op"]]
                        with st.popover(f"Add step: {o.label}"):
                            vals = param_form(o.key, res.df, f"rec{i}", r.action["params"])
                            if st.button("Add", key=f"recadd{i}", type="primary"):
                                if add_step(o.key, vals, note=f"Recommendation: {r.title}"):
                                    flash(f"Added: {o.label}")
                                st.rerun()
        with right:
            st.subheader("Column profile")
            if not p.empty:
                nulls = p[["column", "null_pct"]].query("null_pct > 0").sort_values("null_pct", ascending=False).head(25)
                if len(nulls):
                    bar_chart(nulls.rename(columns={"null_pct": "Missing %"}), "Missing %", "column",
                              "Missing values by column (%)", fmt=".1f")
                show = [c for c in ["column", "role", "dtype", "null_pct", "completeness", "n_unique", "top_values",
                                    "min", "median", "max", "ws_issues", "null_tokens"] if c in p.columns]
                st.dataframe(p[show], hide_index=True, height=360)
                col = st.selectbox("Distribution of", list(res.df.columns), key="distcol")
                sr = res.df[col]
                if pd.api.types.is_numeric_dtype(sr) and not pd.api.types.is_bool_dtype(sr) and sr.notna().any():
                    h = (alt.Chart(pd.DataFrame({col: sr.dropna().astype(float)}))
                         .mark_bar(color=ACCENT).encode(x=alt.X(f"{col}:Q", bin=alt.Bin(maxbins=40), title=None),
                                                        y=alt.Y("count():Q", title=None),
                                                        tooltip=[alt.Tooltip("count():Q", title="rows")])
                         .properties(height=200, title=alt.TitleParams(f"{col}: distribution", anchor="start"))
                         .configure_view(stroke=None))
                    st.altair_chart(h, width="stretch")
                else:
                    vc = sr.astype(str).value_counts(dropna=False).head(15).rename_axis("value").reset_index(name="rows")
                    bar_chart(vc, "rows", "value", f"{col}: top values")


# ====================================================================== 3. clean
with tabs[2]:
    if not dataset_picker_needed():
        name = S().active
        steps = steps_of(name)
        sel = S().selected_step.get(name)
        if sel is not None and sel >= len(steps):
            sel = S().selected_step[name] = None
        upto = None if sel is None else sel + 1
        res = result(name, upto)
        grid, pane = st.columns([3, 1.15], gap="medium")

        with pane:
            st.markdown("#### Applied steps")
            st.markdown(f"<div class='step-row {'step-sel' if sel == -1 else ''}'>Source <span class='muted'>"
                        f"({len(S().datasets[name]['raw']):,} rows)</span></div>", unsafe_allow_html=True)
            full = result(name)
            fail_at = full.failed_step
            for i, stp in enumerate(steps):
                o = OPS[stp.op]
                cls = "step-row" + ("" if stp.enabled else " step-off") + (" step-sel" if sel == i else "")
                icon = "⛔ " if fail_at == i else ""
                logrow = next((l for l in full.log if l["step"] == i + 1), None)
                warn = " ⚠️" if logrow and logrow["warnings"] else ""
                st.markdown(f"<div class='{cls}'>{icon}{i + 1}. {o.label}{warn}<br><span class='muted'>"
                            f"{stp.describe().split(' — ', 1)[-1][:90] if ' — ' in stp.describe() else ''}</span></div>",
                            unsafe_allow_html=True)
                b = st.columns(5)
                if b[0].button("👁", key=f"v{name}{i}", help="Preview the data at this step"):
                    S().selected_step[name] = None if sel == i else i
                    st.rerun()
                if b[1].button("⏯" if stp.enabled else "▶", key=f"t{name}{i}", help="Turn this step on/off"):
                    ns = [Step.from_dict(x.to_dict()) for x in steps]
                    ns[i].enabled = not ns[i].enabled
                    set_steps(ns)
                    st.rerun()
                if b[2].button("↑", key=f"u{name}{i}", disabled=i == 0, help="Move up"):
                    ns = list(steps)
                    ns[i - 1], ns[i] = ns[i], ns[i - 1]
                    set_steps(ns)
                    st.rerun()
                if b[3].button("↓", key=f"d{name}{i}", disabled=i == len(steps) - 1, help="Move down"):
                    ns = list(steps)
                    ns[i + 1], ns[i] = ns[i], ns[i + 1]
                    set_steps(ns)
                    st.rerun()
                if b[4].button("✕", key=f"x{name}{i}", help="Delete step"):
                    set_steps([x for j, x in enumerate(steps) if j != i])
                    st.rerun()
                if fail_at == i:
                    st.error(full.error)
                elif logrow and logrow["warnings"]:
                    for w in logrow["warnings"]:
                        st.warning(w)
            c1, c2 = st.columns(2)
            if c1.button("Undo", disabled=not S().history.get(name), width="stretch"):
                S().datasets[name]["steps"] = S().history[name].pop()
                bump()
                st.rerun()
            if c2.button("Clear all", disabled=not steps, width="stretch"):
                set_steps([])
                st.rerun()
            if sel is not None:
                st.info(f"Previewing step {sel + 1}. New steps are inserted after it.")
            with st.expander("Recipe (save / load)"):
                download(st, "Download recipe.json", recipe_json(steps, name, S().datasets[name]["source"]),
                                   f"{name}_recipe.json", "application/json", width="stretch")
                rf = st.file_uploader("Load a recipe", type=["json"], key=f"recipe{name}")
                if rf is not None and st.button("Replace steps with this recipe"):
                    try:
                        set_steps(load_recipe(rf.getvalue().decode("utf-8")))
                        flash("Recipe loaded")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Invalid recipe: {e}")

        with grid:
            cats = list(dict.fromkeys(o.category for o in OPS.values()))
            c1, c2 = st.columns([1, 2])
            cat = c1.selectbox("Tool group", cats, key="cat")
            ops_in = [o for o in OPS.values() if o.category == cat]
            ok = c2.selectbox("Operation", [o.key for o in ops_in], format_func=lambda k: OPS[k].label, key="opsel")
            with st.expander(f"➕ {OPS[ok].label}", expanded=True):
                st.caption(OPS[ok].help)
                with st.form(f"form_{ok}", border=False):
                    vals = param_form(ok, res.df, "clean")
                    note = st.text_input("Why (goes in the cleaning log)", key=f"note_{ok}")
                    if st.form_submit_button("Add step", type="primary"):
                        if add_step(ok, vals, note):
                            flash(f"Added: {OPS[ok].label}")
                        st.rerun()

            r = res
            s_rows, s_cols = r.df.shape
            st.markdown(f"**{'Preview at step ' + str(sel + 1) if sel is not None else 'Result'}** · {s_rows:,} rows × "
                        f"{s_cols} columns · {len(r.quarantine):,} quarantined")
            search = st.text_input("Filter preview (contains)", key="gridsearch", placeholder="type to filter rows…")
            view = r.df
            if search:
                mask = view.astype(str).apply(lambda col: col.str.contains(search, case=False, regex=False)).any(axis=1)
                view = view[mask]
            st.dataframe(view.head(1000), height=420)
            st.caption("Showing up to 1,000 rows. The whole dataset is cleaned on export.")
            with st.expander("Column quality (Power Query style)"):
                cq = pd.DataFrame({"column": r.df.columns,
                                   "valid %": [round(100 * r.df[c].notna().mean(), 1) for c in r.df.columns],
                                   "empty %": [round(100 * r.df[c].isna().mean(), 1) for c in r.df.columns],
                                   "distinct": [int(r.df[c].astype(str).nunique()) for c in r.df.columns],
                                   "type": [str(r.df[c].dtype) for c in r.df.columns]})
                st.dataframe(cq, hide_index=True, column_config={
                    "valid %": st.column_config.ProgressColumn("valid %", min_value=0, max_value=100, format="%.1f")})
            if len(r.quarantine):
                with st.expander(f"Quarantine ({len(r.quarantine):,} rows with reason codes)"):
                    st.dataframe(r.quarantine.head(1000))


# ====================================================================== 4. AI assistant
with tabs[3]:
    st.subheader("Local AI model (GGUF)")
    st.caption("Runs entirely on this computer with llama.cpp. Nothing is sent anywhere. Small instruct models "
               "(3–8B, Q4_K_M) work well, e.g. Qwen2.5-Instruct, Llama-3.x-Instruct, Phi-3.5/4-mini, Mistral-Instruct.")
    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        extra_dir = st.text_input("Extra model folder (optional)", key="modeldir", placeholder=r"C:\models")
        models = list_models([extra_dir])
        choice = st.selectbox("Models found", [str(m) for m in models] or ["(none yet: upload one or type a path)"])
        custom = st.text_input("…or full path to a .gguf file", key="modelpath")
        up = st.file_uploader("…or upload a .gguf file (copied into the models folder)", type=["gguf"], key="gguf")
        if up is not None and st.button("Save uploaded model"):
            try:
                path = save_upload(up.name, iter(lambda b=io.BytesIO(up.getbuffer()): b.read(1 << 24), b""))
                flash(f"Saved {path.name} to {MODELS_DIR}")
                st.rerun()
            except LLMError as e:
                st.error(str(e))
        st.caption(f"Models folder: `{MODELS_DIR}`. For multi-GB models, copying the file there is faster than uploading.")
    with c2:
        n_ctx = st.select_slider("Context window (tokens)", [2048, 4096, 8192, 16384, 32768], value=8192)
        gpu = st.number_input("GPU layers (0 = CPU only, -1 = all)", value=0, min_value=-1, step=1)
        threads = st.number_input("CPU threads (0 = auto)", value=0, min_value=0, step=1)
        path = custom.strip() or (choice if models else "")
        if st.button("Load model", type="primary", disabled=not path):
            with st.spinner("Loading model…"):
                try:
                    S().llm = LocalLLM(path, int(n_ctx), int(gpu), int(threads) or None)
                    flash(f"Model loaded: {S().llm.name}")
                    st.rerun()
                except LLMError as e:
                    st.error(str(e))
        if S().llm and st.button("Unload model"):
            S().llm = None
            st.rerun()
        try:
            import llama_cpp  # noqa: F401
        except ImportError:
            st.warning(f"llama-cpp-python is not installed yet. {INSTALL_HINT}")

    st.divider()
    if not dataset_picker_needed():
        name = S().active
        res = result(name)
        s, p, _ = prof_of(res.df, f"out:{name}")
        pii = pii_columns(name)
        allow_pii = st.checkbox(f"Allow possible-PII columns in prompts ({', '.join(map(str, pii)) or 'none found'})",
                                value=False, help="Governance guide: mask personal data before any AI use.")
        blocked = set() if allow_pii else pii
        gl = guides()
        folders = [DOMAINS[S().domain]["folder"], DOMAINS["General / Data science"]["folder"]]
        t1, t2, t3 = st.tabs(["Normalize categories", "Suggest a cleaning plan", "Ask about this data"])

        with t1:
            st.caption("Clean distinct values, not rows: the result is a reviewed mapping table applied as one "
                       "'Map values' step. Fuzzy grouping needs no model.")
            text_cols = [c for c in res.df.columns if not pd.api.types.is_numeric_dtype(res.df[c])]
            col = st.selectbox("Column", text_cols, key="normcol")
            method = st.radio("Method", ["Fuzzy grouping (no AI)", "Local AI model"], horizontal=True)
            canon = st.text_input("Canonical values (optional, comma separated)", placeholder="USA, Canada, Mexico",
                                  help="With a list, outputs are restricted to it plus UNKNOWN.")
            thr = st.slider("Fuzzy similarity threshold", 70, 99, 88) if method.startswith("Fuzzy") else None
            if col and st.button("Build mapping", type="primary",
                                 disabled=method == "Local AI model" and (S().llm is None or col in blocked)):
                vals = distinct_values(res.df[col])
                canonical = [x.strip() for x in canon.split(",") if x.strip()]
                if method.startswith("Fuzzy"):
                    groups = near_duplicate_labels(res.df[col], threshold=thr, max_unique=2000)
                    rows = []
                    for g in groups:
                        target = g[0]
                        if canonical:
                            from rapidfuzz import fuzz, process
                            best = process.extractOne(target, canonical, scorer=fuzz.WRatio)
                            target = best[0] if best and best[1] >= thr else target
                        rows += [{"raw": w, "clean": target, "confidence": 1.0, "reason": "fuzzy group", "route": "review",
                                  "accept": True} for w in g if w != target]
                    S()["mapping_df"] = pd.DataFrame(rows, columns=["raw", "clean", "confidence", "reason", "route", "accept"])
                else:
                    with st.spinner(f"Mapping {len(vals)} distinct values…"):
                        try:
                            S()["mapping_df"] = normalize_values(S().llm, vals, canonical, col, S().ai_cache)
                        except LLMError as e:
                            st.error(str(e))
                S()["mapping_col"] = col
            if method == "Local AI model" and S().llm is None:
                st.info("Load a GGUF model above to use AI normalization.")
            if col in blocked and method == "Local AI model":
                st.warning("This column may contain personal data. Mask it first, or allow PII above.")
            mdf = S().get("mapping_df")
            if mdf is not None and S().get("mapping_col") == col:
                st.caption("Routing: ≥0.9 auto-accepted, 0.6–0.9 review, below 0.6 left raw. Edit 'clean' or 'accept' freely.")
                edited = st.data_editor(mdf, hide_index=True, key="mapedit", column_config={
                    "accept": st.column_config.CheckboxColumn("accept"),
                    "confidence": st.column_config.ProgressColumn("confidence", min_value=0, max_value=1, format="%.2f")},
                    disabled=["raw", "confidence", "reason", "route"])
                chosen = edited[edited["accept"] & (edited["clean"] != "UNKNOWN") & (edited["raw"] != edited["clean"])]
                newcol = st.checkbox("Write to a new <column>_clean column (keep original)", value=True)
                if st.button(f"Add 'Map values' step ({len(chosen)} mappings)", disabled=chosen.empty):
                    add_step("map_values", {"column": col, "mapping": dict(zip(chosen["raw"], chosen["clean"])),
                                            "new_column": newcol}, note=f"Reviewed mapping via {method}")
                    flash("Mapping step added")
                    st.rerun()

        with t2:
            st.caption("The model proposes steps from the app's operation catalog, guided by your role's guide. "
                       "You approve each one. Nothing runs automatically.")
            if st.button("Suggest plan", type="primary", disabled=S().llm is None):
                ctxt = dataset_context(res.df, p, blocked)
                guidance = gl.context(f"{S().analysis} missing values duplicates outliers types categories", folders, k=4,
                                      max_chars=min(6000, S().llm.n_ctx * 2))
                with st.spinner("Thinking…"):
                    try:
                        S()["plan"] = suggest_plan(S().llm, ctxt, guidance, S().domain, S().analysis, res.df)
                    except LLMError as e:
                        st.error(str(e))
            for i, (stp, why, issue) in enumerate(S().get("plan") or []):
                with st.container(border=True):
                    if stp is None:
                        st.caption(f"Skipped: {issue}")
                        continue
                    st.markdown(f"**{OPS[stp.op].label}** — {why}")
                    st.caption(stp.describe())
                    if issue:
                        st.warning(issue)
                    if st.button("Add this step", key=f"plan{i}"):
                        if add_step(stp.op, stp.params, stp.note):
                            flash(f"Added: {OPS[stp.op].label}")
                        st.rerun()
            if S().llm is None:
                st.info("Load a GGUF model above to get AI suggestions. Rule-based recommendations are always on the "
                        "Profile tab.")

        with t3:
            for m in S().chat:
                st.chat_message(m["role"]).markdown(m["content"])
            qtext = st.chat_input("Ask, e.g. 'Which columns should I check before building a churn model?'",
                                  disabled=S().llm is None)
            if qtext:
                guidance = gl.context(qtext, folders, k=3, max_chars=min(4500, S().llm.n_ctx * 2))
                with st.spinner("Thinking…"):
                    try:
                        ans = ask(S().llm, qtext, dataset_context(res.df, p, blocked), guidance, S().chat)
                    except LLMError as e:
                        ans = f"⚠️ {e}"
                S().chat += [{"role": "user", "content": qtext}, {"role": "assistant", "content": ans}]
                st.rerun()


# ====================================================================== 5. SQL database
with tabs[4]:
    if not dataset_picker_needed():
        name = S().active
        d = S().datasets[name]
        src = d["source"]
        steps = steps_of(name)
        st.subheader("Clean inside the database")
        is_db = src.get("type") in ("db", "query")
        if is_db and src.get("engine") not in S().engines:
            st.warning("The connection for this dataset was closed. Reconnect on the Load tab to run SQL.")
        default_dialect = dialect_key(src.get("dialect", "postgresql")) if is_db else "postgresql"
        c1, c2, c3 = st.columns(3)
        dk = c1.selectbox("SQL dialect", DIALECT_KEYS, index=DIALECT_KEYS.index(default_dialect), disabled=is_db,
                          help="Fixed to the connected database for database datasets.")
        if is_db and src["type"] == "db":
            s_schema, s_table = src.get("schema"), src["table"]
            st.caption(f"Source: `{s_schema + '.' if s_schema else ''}{s_table}` (never modified)")
        elif is_db:
            s_schema, s_table = None, "(query)"
        else:
            s_schema = c2.text_input("Source schema", value="", key=f"srcsch:{name}") or None
            s_table = c3.text_input("Source table name in the database", value=name.replace(" ", "_"), key=f"srctbl:{name}")
        c1, c2, c3 = st.columns(3)
        t_schema = c1.text_input("Target schema", value=s_schema or "", key=f"tsch:{name}") or None
        t_table = c2.text_input("Target table / view", value=f"{(s_table if s_table != '(query)' else name)}_clean".replace(" ", "_"),
                                key=f"ttbl:{name}")
        mode = c3.radio("Create", ["table", "view"], horizontal=True)
        replace = st.checkbox("Replace the target if it already exists (DROP … IF EXISTS first)")
        plan = compile_recipe(steps, list(d["raw"].columns), pandas_types(d["raw"]), dk,
                              (s_schema, s_table) if s_table != "(query)" else (None, "__query__"),
                              (t_schema, t_table), mode, replace)
        query_src = src.get("type") == "query"

        def materialize(sql: str) -> str:   # queries become the src CTE
            return sql.replace('SELECT * FROM "__query__"', src["sql"]).replace("SELECT * FROM `__query__`", src["sql"]) \
                .replace("SELECT * FROM [__query__]", src["sql"]).replace("SELECT * FROM __query__", src["sql"]) if query_src else sql
        if plan.unsupported:
            for n, label, why in plan.unsupported:
                st.warning(f"Step {n} ({label}): {why}. The SQL below covers the steps before it. "
                           "Use **Write cleaned data** below to run every step in the app and load the result.")
        for n in plan.notes:
            st.caption(f"ℹ️ {n}")
        if any(stp.params.get("fitted") for stp in steps) and src.get("limit"):
            st.caption("ℹ️ Fitted values (medians, outlier bounds) were learned from the loaded rows, not the full table.")
        if not plan.unsupported or len(plan.statements):
            sql_text = ";\n\n".join(materialize(x) for x in plan.statements) + ";"
            st.code(sql_text, language="sql")
            c1, c2, c3 = st.columns(3)
            download(c1, "Download .sql", sql_text, f"{t_table}.sql", width="stretch")
            if is_db and src.get("engine") in S().engines:
                eng = S().engines[src["engine"]]
                if c2.button("Preview result in database (200 rows)", width="stretch"):
                    try:
                        st.dataframe(sources.read_query(eng, materialize(plan.preview_sql), 200))
                    except Exception as e:
                        st.error(sources._scrub(str(e)))
                ok = c3.checkbox("I reviewed this SQL", key="sqlok")
                if st.button(f"Run in database: create {mode} {t_table}" + (" + reject tables" if len(plan.statements) > 1 else ""),
                             type="primary", disabled=not ok):
                    try:
                        sources.execute_statements(eng, [materialize(x) for x in plan.statements])
                        flash(f"Created {t_table} in the database")
                        st.rerun()
                    except sources.SourceError as e:
                        st.error(str(e))

        st.divider()
        st.subheader("Write cleaned data to a database table")
        st.caption("Runs every Applied Step in the app (including ones with no SQL equivalent), then loads the result "
                   "into a new table in one transaction, plus a `<table>_quarantine` table and an `_cleaning_audit` row.")
        if not S().engines:
            st.info("Connect to a database on the Load tab first.")
        else:
            ek = st.selectbox("Write to connection", list(S().engines),
                              index=list(S().engines).index(src["engine"]) if src.get("engine") in S().engines else 0,
                              key=f"wbeng:{name}")
            c1, c2, c3 = st.columns(3)
            w_schema = c1.text_input("Schema", value=t_schema or "", key=f"wbsch:{name}") or None
            w_table = c2.text_input("Table", value=t_table, key=f"wbtbl:{name}")
            how = c3.selectbox("If the table exists", ["fail", "replace", "append"])
            if src.get("limit") and len(d["raw"]) >= src["limit"]:
                st.warning(f"Only the {len(d['raw']):,} loaded rows will be written (row limit). "
                           "Use 'Run in database' above for the full table, or reload with limit 0.")
            incl_q = st.checkbox("Also write quarantine rows", value=True)
            ok2 = st.checkbox("Write to this table", key="wbok")
            if st.button("Write cleaned data", type="primary", disabled=not ok2):
                full = result(name)
                if full.error:
                    st.error(f"Step {full.failed_step + 1} fails: {full.error}. Fix it before writing.")
                else:
                    try:
                        out = sources.write_table(S().engines[ek], full.df, w_table, w_schema, how,
                                                  (src.get("schema"), src.get("table")) if src.get("type") == "db" and ek == src.get("engine") else None,
                                                  full.quarantine if incl_q else None,
                                                  {"source": src.get("label"), "rows_in": len(d["raw"]), "rows_out": len(full.df),
                                                   "rows_quarantined": len(full.quarantine), "domain": S().domain,
                                                   "recipe": json.loads(recipe_json(steps, name))})
                        flash(f"Wrote {out['rows']:,} rows to {w_table} (run {out['run_id']})")
                        st.rerun()
                    except sources.SourceError as e:
                        st.error(str(e))


# ====================================================================== 6. compare & drift
with tabs[5]:
    if not dataset_picker_needed():
        st.caption("Compare two datasets (last month vs this month, raw vs clean, training vs production). PSI below 0.1 "
                   "is stable, 0.1–0.25 moderate, above 0.25 significant. First ask: data-quality failure or real change?")
        names = list(S().datasets)
        c1, c2, c3 = st.columns(3)
        ref = c1.selectbox("Reference", names, key="ref")
        cur = c2.selectbox("Current", names, index=min(1, len(names) - 1), key="cur")
        stage = c3.radio("Compare", ["cleaned", "raw"], horizontal=True)
        if st.button("Compare", type="primary"):
            rdf = result(ref).df if stage == "cleaned" else S().datasets[ref]["raw"]
            cdf = result(cur).df if stage == "cleaned" else S().datasets[cur]["raw"]
            table, schema = drift.compare(rdf, cdf)
            if schema["added"] or schema["removed"] or schema["type_changed"]:
                st.warning(f"Schema drift. Added: {schema['added'] or '—'}. Removed: {schema['removed'] or '—'}. "
                           f"Type changes: {schema['type_changed'] or '—'}")
            if not table.empty:
                bar_chart(table.dropna(subset=["psi"]).head(20)[["column", "psi"]], "psi", "column",
                          "Population Stability Index by column", fmt=".2f")
                st.dataframe(table, hide_index=True)


# ====================================================================== 7. export
with tabs[6]:
    if not dataset_picker_needed():
        name = S().active
        full = result(name)
        if full.error:
            st.error(f"Step {full.failed_step + 1} fails: {full.error}. The export contains the steps before it.")
        raw = S().datasets[name]["raw"]
        bs, bp, bq = prof_of(raw, f"raw:{name}")
        as_, ap, aq = prof_of(full.df, f"out:{name}")
        recipe = recipe_json(steps_of(name), name, S().datasets[name]["source"])
        open_items = [f"{r.title}: {r.why.split('.')[0]}." for r in recs_for(name) if r.escalate]
        md = report.cleaning_log_md(name, S().datasets[name]["source"].get("label", ""), S().domain, S().analysis,
                                    full.log, bs, as_, full.quarantine, open_items, bq, aq)
        st.subheader("Deliverables")
        st.caption("The guides' output contract: clean dataset, cleaning log, quality report before/after, open "
                   "questions, and a recipe that reproduces everything from raw.")
        c = st.columns(4)
        download(c[0], "Clean data (CSV)", full.df.to_csv(index=False).encode("utf-8-sig"), f"{name}_clean.csv",
                             width="stretch", type="primary")
        if c[1].button("Build Excel workbook", width="stretch"):
            data, notes = report.excel_bytes(full.df, full.log, full.quarantine, bp, ap, recipe)
            S()["xlsx"] = data
            for n in notes:
                st.warning(n)
        if S().get("xlsx"):
            download(c[1], "Download .xlsx", S()["xlsx"], f"{name}_clean.xlsx", width="stretch")
        try:
            pq = io.BytesIO()
            full.df.to_parquet(pq, index=False)
            download(c[2], "Clean data (Parquet)", pq.getvalue(), f"{name}_clean.parquet", width="stretch")
        except Exception as e:
            c[2].caption(f"Parquet unavailable: {e}")
        download(c[3], "Clean data (JSON)", full.df.to_json(orient="records", date_format="iso", force_ascii=False),
                             f"{name}_clean.json", width="stretch")
        c = st.columns(4)
        download(c[0], "Quarantine (CSV)", full.quarantine.to_csv(index=False).encode("utf-8-sig"),
                             f"{name}_quarantine.csv", width="stretch", disabled=full.quarantine.empty)
        download(c[1], "Cleaning log (.md)", md, f"{name}_cleaning_log.md", width="stretch")
        download(c[2], "Recipe (.json)", recipe, f"{name}_recipe.json", width="stretch")
        download(c[3], "Profile before/after (CSV)",
                             pd.concat([bp.assign(stage="before"), ap.assign(stage="after")]).to_csv(index=False),
                             f"{name}_profile.csv", width="stretch")
        st.markdown("**Reproduce from raw** (command line, same machine or a server):")
        st.code(f'python run_recipe.py "{name}_recipe.json" "<raw input file>" "{name}_clean.csv"', language="bash")
        with st.expander("Automate it: add to a pipeline (dbt-style, for schedulers)"):
            from core import pipeline as pl
            src = S().datasets[name]["source"]
            st.caption("A pipeline re-runs this recipe on fresh data, checks data tests and saves the result. "
                       "Run it from the command line or any scheduler (cron, Task Scheduler, Airflow, Dagster, Prefect, "
                       "GitHub Actions).")
            c1, c2 = st.columns(2)
            pdir = c1.text_input("Project folder", value=str(Path(__file__).resolve().parent / "workspace" / "pipelines" / "main"))
            mname = c2.text_input("Model name", value=pl.re.sub(r"\W+", "_", name).strip("_").lower() or "model")
            if src.get("type") == "db" or src.get("type") == "query":
                st.markdown("Source: the same database. The URL comes from an environment variable, so no password is saved.")
                env = st.text_input("Environment variable holding the database URL", value="DATABASE_URL")
                scfg = {"url": f"${{{env}}}", **({"table": src["table"], **({"schema": src["schema"]} if src.get("schema") else {})}
                                                 if src.get("type") == "db" else {"query": src["sql"]})}
            else:
                default = str(Path(__file__).resolve().parent / "samples" / "messy_customers.csv") if "sample" in src.get("label", "") else ""
                scfg = {"file": st.text_input("Where the raw file lives (the pipeline reads it fresh every run)", value=default,
                                              placeholder=f"e.g. C:/data/{src.get('file', 'input.csv')}")}
            tgt = st.text_input("Save output to (.parquet, .csv, .xlsx, .json)", value=f"out/{mname}.parquet")
            tests = []
            tc = st.columns(3)
            if nn := tc[0].multiselect("Must not be empty", list(full.df.columns)):
                tests += [{"not_null": c} for c in nn]
            if uq := tc[1].multiselect("Must be unique", list(full.df.columns)):
                tests += [{"unique": c} for c in uq]
            if (mq := tc[2].number_input("Max % quarantined", 0.0, 100.0, 5.0)) < 100:
                tests.append({"max_quarantine_pct": mq})
            if st.button("Save to pipeline", type="primary", disabled=not all(scfg.values())):
                try:
                    f = pl.add_model(pdir, mname, f"{mname}_raw", scfg, recipe, {"file": tgt}, tests)
                    st.session_state.pipe_dir = pdir
                    st.success(f"Saved model '{mname}' in {f}")
                except pl.ProjectError as e:
                    st.error(str(e))
            if st.session_state.get("pipe_dir"):
                pd_ = st.session_state.pipe_dir
                cli_ = Path(__file__).resolve().parent / "pipeline.py"
                if st.button("Run pipeline now"):
                    try:
                        proj = pl.Project.load(pd_)
                        lines = []
                        ok = proj.execute("build", log=lines.append)
                        (st.success if ok else st.error)("All models and tests passed." if ok else "Some models or tests failed.")
                        st.code("\n".join(lines), language=None)
                    except pl.ProjectError as e:
                        st.error(str(e))
                st.code(f'python "{cli_}" build --project "{pd_}"', language="bash")
                kind = st.selectbox("Scheduler", ["cron", "windows", "airflow", "dagster", "prefect", "github"],
                                    format_func={"cron": "cron (macOS/Linux)", "windows": "Windows Task Scheduler",
                                                 "airflow": "Apache Airflow DAG", "dagster": "Dagster job + schedule",
                                                 "prefect": "Prefect flow", "github": "GitHub Actions workflow"}.get)
                st.code(pl.schedule_snippet(kind, pd_, os.sys.executable, str(cli_)),
                        language={"cron": "bash", "windows": "bat", "github": "yaml"}.get(kind, "python"))
        with st.expander("Preview cleaning log"):
            st.markdown(md)


# ====================================================================== 8. guides
with tabs[7]:
    gl = guides()
    st.caption(f"{len(gl.folders())} role guides bundled from your zip. The recommendations and the AI assistant cite them.")
    qtxt = st.text_input("Search the guides", placeholder="e.g. duplicate invoices, -999 sentinel, PSI threshold, SCD2")
    if qtxt:
        for score, ch in gl.search(qtxt, k=8):
            with st.expander(f"{ch.heading} — {ch.folder.replace('_', ' ')} / {ch.file}"):
                st.markdown(ch.text[:4000])
    st.divider()
    c1, c2 = st.columns([1, 2])
    folder = c1.selectbox("Guide", gl.folders(), index=gl.folders().index(DOMAINS[S().domain]["folder"])
                          if DOMAINS[S().domain]["folder"] in gl.folders() else 0, format_func=lambda f: f.replace("_", " "))
    file = c2.selectbox("Chapter", gl.files(folder))
    st.markdown(gl.read(folder, file))


# ====================================================================== 9. MCP: AI assistants push views here
@st.cache_resource
def view_store() -> mcpviews.Store:
    return mcpviews.Store()


@st.cache_resource
def mcp_proc() -> dict:
    return {"p": None}     # the optional local HTTP server, shared across reruns


def view_frame(v: dict) -> tuple[pd.DataFrame, dict]:
    df = pd.DataFrame(v["records"], columns=["_id"] + [f["key"] for f in v["fields"]])
    cfg = {"_id": None}
    for f in v["fields"]:
        k, fmt, lab = f["key"], f["format"], f["label"]
        if fmt == "currency":
            cfg[k] = st.column_config.NumberColumn(lab, format=f"%,.{f.get('decimals', 2)}f {f.get('currency_code', '')}".rstrip())
        elif fmt == "percent":
            df[k] = df[k] * 100
            cfg[k] = st.column_config.NumberColumn(lab, format=f"%.{f.get('decimals', 1)}f%%")
        elif fmt == "date":
            df[k] = pd.to_datetime(df[k], errors="coerce")
            cfg[k] = st.column_config.DateColumn(lab, format="YYYY-MM-DD")
        elif fmt == "number":
            cfg[k] = st.column_config.NumberColumn(lab)
        else:
            cfg[k] = st.column_config.TextColumn(lab)
    return df, cfg


with tabs[8]:
    vs = view_store()
    st.caption("Claude, ChatGPT, Copilot and Gemini can push clean, typed tables (views) into this app through MCP. "
               "Views are stored encrypted on this computer and refresh here as the assistant changes them.")

    @st.fragment(run_every="2s")
    def live_views():
        all_v = vs.list_views()
        if not all_v:
            st.info("No views yet. Connect an assistant below, then ask it to push a table, e.g. "
                    "\"Clean this spreadsheet and push it to DataClean Studio\".")
            return
        ids = [v["view_id"] for v in all_v]
        want = st.query_params.get("view")
        pick = st.selectbox("View", ids, index=ids.index(want) if want in ids else 0, key="mcp_view",
                            format_func=lambda i: next(f"{v['title']}  ·  v{v['version']}" for v in all_v if v["view_id"] == i))
        v = vs.get_view(pick)
        df, cfg = view_frame(v)
        st.dataframe(df, column_config=cfg, hide_index=True, width="stretch", height=min(560, 38 + 35 * len(df)))
        if v.get("formulas"):
            st.caption("Formulas: " + "; ".join(f"`{f['target_field']} = {f['expression']}`" for f in v["formulas"]))
        c1, c2, _ = st.columns([1, 1, 3])
        if c1.button("Open in cleaner", key="mcp_open", type="primary"):
            raw = pd.DataFrame(v["records"]).drop(columns="_id").rename(columns={f["key"]: f["label"] for f in v["fields"]})
            name = add_dataset(v["title"], raw, {"kind": "mcp", "view_id": pick})
            flash(f"Loaded view '{v['title']}' as dataset '{name}'. Open the Clean tab.")
            st.rerun()
        if c2.button("Delete view", key="mcp_del"):
            vs.delete_view(pick)
            st.rerun(scope="fragment")
    live_views()

    st.divider()
    st.subheader("Connect an assistant")
    py, srv = Path(os.sys.executable).as_posix(), (Path(__file__).resolve().parent / "mcp_server.py").as_posix()
    local_tab, remote_tab, sec_tab = st.tabs(["On this computer (recommended)", "Web apps: Claude.ai, ChatGPT, Copilot Studio",
                                              "Tokens & security"])
    with local_tab:
        st.markdown("Desktop assistants start the server themselves over **stdio**: nothing listens on the network.")
        stdio = {"command": py, "args": [srv, "stdio"]}
        st.markdown("**Claude Desktop**: Settings → Developer → Edit Config, add to `claude_desktop_config.json`:")
        st.code(json.dumps({"mcpServers": {"dataclean-studio": stdio}}, indent=2), language="json")
        st.markdown("**Claude Code** (terminal):")
        st.code(f'claude mcp add dataclean-studio -- "{py}" "{srv}" stdio', language="bash")
        st.markdown("**GitHub Copilot in VS Code**: `.vscode/mcp.json` (or MCP: Add Server):")
        st.code(json.dumps({"servers": {"dataclean-studio": {"type": "stdio", **stdio}}}, indent=2), language="json")
        st.markdown("**Gemini CLI**: `~/.gemini/settings.json`:")
        st.code(json.dumps({"mcpServers": {"dataclean-studio": stdio}}, indent=2), language="json")
    with remote_tab:
        st.markdown("Web apps reach your computer through an **HTTPS tunnel** you run (for example "
                    "`cloudflared tunnel --url http://127.0.0.1:8765`). The server itself only listens on 127.0.0.1. "
                    "They sign in with OAuth 2.1 and you approve each one with a one-time code from this page.")
        pub = st.text_input("Your tunnel's https URL", placeholder="https://something.trycloudflare.com", key="mcp_pub")
        st_ = mcp_proc()
        running = st_["p"] is not None and st_["p"].poll() is None
        c1, c2 = st.columns(2)
        if not running and c1.button("Start MCP server (HTTP)", type="primary", disabled=bool(pub) and not pub.startswith("https://")):
            import subprocess
            cmd = [os.sys.executable, srv, "http", "--port", "8765"] + (["--public-url", pub] if pub else [])
            st_["p"] = subprocess.Popen(cmd, cwd=Path(srv).parent)
            st.rerun()
        if running:
            c1.success("Running on 127.0.0.1:8765", icon="🟢")
            if c2.button("Stop server"):
                st_["p"].terminate()
                st_["p"] = None
                st.rerun()
        endpoint = (pub.rstrip("/") if pub else "https://<your tunnel>") + "/mcp"
        st.markdown(f"Endpoint to paste into the app: `{endpoint}`")
        st.markdown("- **Claude.ai**: Settings → Connectors → Add custom connector → paste the endpoint.\n"
                    "- **ChatGPT**: Settings → Apps & Connectors → Developer mode → Create → paste the endpoint, OAuth.\n"
                    "- **Copilot Studio**: Tools → Add tool → Model Context Protocol → paste the endpoint, OAuth 2.0 "
                    "(dynamic discovery).\n"
                    "- **Gemini CLI over HTTP**: `{\"mcpServers\": {\"dataclean-studio\": {\"httpUrl\": \"" + endpoint +
                    "\", \"headers\": {\"Authorization\": \"Bearer <API token>\"}}}}`")
        if st.button("Show a connection code"):
            st.session_state.mcp_code = vs.new_pairing_code()
        if st.session_state.get("mcp_code"):
            st.markdown(f"### `{st.session_state.mcp_code}`")
            st.caption("Type this on the approval page your AI app opens. Works once, for 10 minutes.")
    with sec_tab:
        st.markdown("API tokens let a client connect without OAuth (header `Authorization: Bearer dcs_…`). "
                    "Only a hash is stored; a token is shown once.")
        c1, c2 = st.columns([3, 1])
        tname = c1.text_input("Token name", placeholder="e.g. work laptop · Gemini CLI", key="mcp_tname")
        if c2.button("Create token", disabled=not tname):
            st.session_state.mcp_new_token = vs.create_token(tname)
        if st.session_state.get("mcp_new_token"):
            st.code(st.session_state.mcp_new_token, language=None)
            st.warning("Copy it now; it won't be shown again.", icon="🔑")
        for t in vs.list_tokens():
            c1, c2 = st.columns([4, 1])
            c1.write(f"**{t['name']}** · created {pd.to_datetime(t['created'], unit='s'):%Y-%m-%d}")
            if c2.button("Revoke", key=f"rev_{t['id']}"):
                vs.revoke_token(t["id"])
                st.rerun()
        st.caption("Views and OAuth records are encrypted at rest (AES-256-GCM, key in workspace/views.key). "
                   "Every write is validated; bad values come back to the assistant as fixable errors.")
