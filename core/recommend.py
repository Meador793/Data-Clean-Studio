"""Rule-based cleaning recommendations distilled from the bundled guides.

Each recommendation says what is wrong, *why it is messy* (guide rule R3), what to do,
where the rule comes from, and a ready-to-add step. The role (domain) and the analysis
type change the advice, because "the question decides the cleaning".
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .profile import date_sentinels, near_duplicate_labels, numeric_sentinels
from .steps import is_text

DS = "Data_Scientist_Analyst_Data_Cleaning_Guide_for_AI"
WH = "Data_Warehouse_Cleaning_Guide_for_Data_Engineers"
GOV = "Data_Governance_Data_Cleaning_Guide_for_AI"

DOMAINS = {
    "General / Data science": dict(folder=DS, impute=True, dedup="quarantine extras", outlier="flag",
                                    note="Cleaning is modeling: state the analysis type and unit of analysis first."),
    "Data engineering (warehouse)": dict(folder=WH, impute=False, dedup="quarantine extras", outlier="flag",
                                          note="Raw is immutable, pipelines idempotent, bad rows quarantined with reason codes. "
                                               "No mean/median imputation in shared silver/gold tables."),
    "Data governance": dict(folder=GOV, impute=False, dedup="flag only", outlier="flag",
                            note="Tier 1 / restricted data: imputation prohibited in records of reference; flag outliers only."),
    "Accountant / Controller": dict(folder="Accountant_Controller_Data_Cleaning_Guide_for_AI", impute=False,
                                    dedup="flag only", outlier="flag",
                                    note="Never impute or edit the books. Duplicates and anomalies are routed as exceptions. "
                                         "Cleaned extracts must tie to the trial balance."),
    "Biostatistician (clinical)": dict(folder="Biostatistician_Data_Cleaning_Guide_for_AI", impute=False,
                                       dedup="flag only", outlier="flag",
                                       note="Missing-data handling is pre-specified in the SAP (estimands). "
                                            "Source data is corrected by site queries, not edited."),
    "Quant analyst (markets)": dict(folder="Quantitative_Analyst_Banking_Data_Cleaning_Guide_for_AI", impute=False,
                                    dedup="quarantine extras", outlier="flag",
                                    note="Fat tails are real: separate bad ticks from crashes. No look-ahead (no backfill)."),
    "Ecommerce / Supply chain": dict(folder="Ecommerce_Supply_Chain_Analyst_Data_Cleaning_Guide_for_AI", impute=True,
                                     dedup="quarantine extras", outlier="flag",
                                     note="Sales ≠ demand: zero sales during stockouts are censored demand. "
                                          "Returns and cancellations are legitimate negatives."),
    "Government / Policy statistician": dict(folder="Government_Public_Policy_Statistician_Demographer_Data_Cleaning_Guide_for_AI",
                                             impute=True, dedup="flag only", outlier="flag",
                                             note="Check subgroup impact before dropping or collapsing; never increase disclosure risk."),
    "Private financial advisor": dict(folder="Private_Financial_Advisor_Data_Cleaning_Guide_for_AI", impute=False,
                                      dedup="flag only", outlier="flag",
                                      note="Client-facing numbers: never impute vendor fields; #N/A codes are distinct states."),
    "ML engineer (drift)": dict(folder="ML_Engineer_Data_Drift_Data_Cleaning_Guide_for_AI", impute=True,
                                dedup="quarantine extras", outlier="flag",
                                note="Tell quality failures from real drift: fix data for the first, adapt the model for the second."),
}

ANALYSIS_TYPES = ["Descriptive / BI reporting", "Predictive ML (tree models)", "Predictive ML (linear / NN / KNN)",
                  "Inferential statistics", "Time series / forecasting", "Records of reference (no imputation)"]
SEV_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}


@dataclass
class Rec:
    id: str
    severity: str
    category: str
    column: str | None
    title: str
    why: str
    guide: str
    action: dict | None = None       # {"op": key, "params": {...}}
    escalate: bool = False
    tags: list = field(default_factory=list)


def _g(folder: str, file: str) -> str:
    return f"{folder}/{file}"


def recommend(df: pd.DataFrame, summary: dict, prof: pd.DataFrame, domain: str = "General / Data science",
              analysis: str = ANALYSIS_TYPES[0], target: str | None = None) -> list[Rec]:
    pol = DOMAINS.get(domain, DOMAINS["General / Data science"])
    no_impute = (not pol["impute"]) or analysis == ANALYSIS_TYPES[5]
    recs: list[Rec] = []
    add = recs.append
    p = {r["column"]: {k: (int(v) if isinstance(v, float) and v.is_integer() and k not in ('null_pct', 'unique_ratio', 'top_share')
                          else v) for k, v in r.items() if not (isinstance(v, float) and v != v)} for r in prof.to_dict("records")}

    # ---- structure
    bad_names = [c for c in df.columns if str(c) != str(c).strip() or " " in str(c) or str(c) != str(c).lower()
                 or not str(c)]
    dup_names = len(df.columns) != len(set(map(str, df.columns)))
    if bad_names or dup_names:
        add(Rec("names", "low", "Structure", None, "Clean up column headers",
                f"{len(bad_names)} header(s) have spaces, capitals or padding"
                + (" and some names repeat" if dup_names else "") + ". Inconsistent names break joins and code.",
                _g(DS, "01_triage_and_profiling.md"), {"op": "clean_column_names", "params": {}}))
    unnamed = [c for c in df.columns if str(c).lower().startswith("unnamed") or str(c).startswith("column_")]
    if unnamed and len(unnamed) >= len(df.columns) / 2 and len(df):
        add(Rec("headers", "medium", "Structure", None, "Headers may be in the first row",
                "Most columns are unnamed, which usually means the header row was read as data.",
                _g(DS, "01_triage_and_profiling.md"), {"op": "promote_headers", "params": {}}))
    if summary["blank_rows"]:
        add(Rec("blank_rows", "low", "Structure", None, f"Remove {summary['blank_rows']:,} fully blank rows",
                "Rows with no values are export artifacts, not observations.",
                _g(DS, "01_triage_and_profiling.md"), {"op": "remove_blank_rows", "params": {}}))
    if summary["duplicate_rows"]:
        act = pol["dedup"]
        add(Rec("dup_rows", "high" if summary["duplicate_rows"] / max(summary["profiled_rows"], 1) > .01 else "medium",
                "Duplicates", None, f"{summary['duplicate_rows']:,} exact duplicate rows",
                "Exact copies are usually load/retry duplicates. Confirm the grain first: repeated purchases or "
                "multiple visits can be legitimate. "
                + ("In this domain duplicates are flagged as exceptions, not deleted." if act == "flag only" else
                   "Extras are quarantined so they can be restored."),
                _g(DS, "03_duplicates/02_dedup_decision_by_analysis_type.md"),
                {"op": "remove_duplicates", "params": {"columns": [], "action": act}}))

    for c, r in p.items():
        s = df[c]
        role = r.get("role")
        # ---- key uniqueness
        if role == "identifier" and r["unique_ratio"] < 1 and r["null_pct"] < 50 and r["n_unique"] > 1 \
                and r["unique_ratio"] > 0.5:
            add(Rec(f"dupkey:{c}", "medium", "Duplicates", c, f"'{c}' looks like a key but repeats",
                    "If one row should represent one entity, repeated keys mean re-sent records, versions (keep latest), "
                    "or a different grain than expected. Decide survivorship before dropping anything.",
                    _g(DS, "03_duplicates/01_duplicate_types.md"),
                    {"op": "remove_duplicates", "params": {"columns": [c], "action": "flag only"}}))
        if role == "identifier" and pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            add(Rec(f"idnum:{c}", "low", "Types", c, f"Store '{c}' as text",
                    "IDs, ZIPs and codes should be strings: numeric storage drops leading zeros and breaks joins.",
                    _g(WH, "04_nulls_types_and_safe_casting.md"),
                    {"op": "change_type", "params": {"columns": [c], "to": "text"}}))

        if is_text(s):
            if r.get("null_tokens"):
                add(Rec(f"nulltok:{c}", "high", "Missing values", c, f"Disguised nulls in '{c}' ({r['null_tokens']:,})",
                        "Placeholders like 'N/A', 'null', '-', '#N/A' hide missing data from every null check.",
                        _g(DS, "02_missing_data/04_disguised_and_structural_missing.md"),
                        {"op": "standardize_nulls", "params": {"columns": [c]}}))
            if r.get("invisible"):
                add(Rec(f"invis:{c}", "medium", "Text", c, f"Invisible characters in '{c}'",
                        "Non-breaking or zero-width spaces make equal-looking values different; TRIM doesn't remove them.",
                        _g(WH, "02_platform_syntax_crosswalk.md"), {"op": "clean_text", "params": {"columns": [c]}}))
            if r.get("ws_issues"):
                add(Rec(f"ws:{c}", "medium", "Text", c, f"Extra whitespace in '{c}' ({r['ws_issues']:,} values)",
                        "Padding splits one category into several and breaks joins.",
                        _g(DS, "05_consistency_types_formats.md"), {"op": "trim", "params": {"columns": [c]}}))
            if r.get("mojibake"):
                add(Rec(f"enc:{c}", "medium", "Text", c, f"Encoding damage in '{c}'",
                        "Text like 'CafÃ©' is UTF-8 that was read as Windows-1252. Fix the reader if you can; otherwise repair.",
                        _g(DS, "01_triage_and_profiling.md"), {"op": "fix_encoding", "params": {"columns": [c]}}))
            if r.get("numeric_share", 0) >= .9 and role != "identifier":
                op = "parse_numbers" if r.get("currency_like") else "change_type"
                params = {"columns": [c]} if op == "parse_numbers" else {"columns": [c], "to": "decimal"}
                add(Rec(f"num:{c}", "high", "Types", c, f"'{c}' holds numbers stored as text",
                        f"{r['numeric_share']:.0%} of values parse as numbers"
                        + (" after removing currency symbols, separators or parentheses" if r.get("currency_like") else "")
                        + ". Converting with plain coercion would silently create fake missing values; this step "
                          "quarantines the ones that fail instead.",
                        _g(DS, "02_missing_data/04_disguised_and_structural_missing.md"), {"op": op, "params": params}))
            elif r.get("date_share", 0) >= .8:
                add(Rec(f"date:{c}", "high", "Types", c, f"'{c}' holds dates stored as text",
                        f"{r['date_share']:.0%} look like dates. Check whether they are day-first (31/12) or month-first "
                        "(12/31); ambiguous formats are the most common silent date error.",
                        _g(DS, "06_dates_and_times.md"), {"op": "change_type", "params": {"columns": [c], "to": "date"}}))
            elif r.get("bool_share", 0) >= .95 and r["n_unique"] <= 6:
                add(Rec(f"bool:{c}", "low", "Types", c, f"'{c}' is a yes/no field",
                        "Map the explicit truthy/falsy tokens to a boolean; anything else becomes null + quarantine.",
                        _g(WH, "04_nulls_types_and_safe_casting.md"),
                        {"op": "change_type", "params": {"columns": [c], "to": "boolean"}}))
            if r.get("mixed_types"):
                add(Rec(f"mixed:{c}", "medium", "Types", c, f"Mixed value types in '{c}' ({r['mixed_types']})",
                        "One column holding several types usually means a parse problem upstream or merged sources.",
                        _g(DS, "05_consistency_types_formats.md")))
            if r.get("case_variants") and role in ("dimension", "text") and r["n_unique"] <= 5000:
                add(Rec(f"case:{c}", "medium", "Categories", c, f"Same label in different case in '{c}'",
                        f"{r['case_variants']} values differ only by capitalization (e.g. 'USA' vs 'usa'), "
                        "which splits group-by totals.",
                        _g(DS, "07_categorical_and_text.md"),
                        {"op": "change_case", "params": {"columns": [c], "case": "Title"}}))
            if role == "dimension" and 2 < r["n_unique"] <= 400:
                groups = near_duplicate_labels(s)
                if groups:
                    mapping = {w: g[0] for g in groups for w in g[1:]}
                    ex = "; ".join(" ≈ ".join(g[:3]) for g in groups[:3])
                    add(Rec(f"fuzzy:{c}", "medium", "Categories", c, f"Near-duplicate labels in '{c}' ({len(groups)} groups)",
                            f"Spelling variants of the same category: {ex}. Review the mapping before applying "
                            "(Tools → Fuzzy grouping, or the AI normalizer for harder cases).",
                            _g(DS, "07_categorical_and_text.md"),
                            {"op": "map_values", "params": {"column": c, "mapping": mapping, "new_column": True}},
                            tags=["review"]))
            pii = [k for k, lbl in (("email_share", "emails"), ("ssn_share", "SSN-like values"),
                                    ("card_share", "card-number-like values"), ("phone_share", "phone numbers"))
                   if r.get(k, 0) >= .5]
            if pii:
                lbl = {"email_share": "emails", "ssn_share": "SSN-like values", "card_share": "card-number-like values",
                       "phone_share": "phone numbers"}[pii[0]]
                add(Rec(f"pii:{c}", "high", "Privacy", c, f"Possible PII in '{c}' ({lbl})",
                        "Personal data should be masked or hashed before sharing, exporting, or sending to any AI model. "
                        "The local AI assistant excludes columns flagged here unless you allow them.",
                        _g(GOV, "05_privacy_security_compliance.md"),
                        {"op": "mask_column", "params": {"columns": [c], "method": "sha256"}}, escalate=True, tags=["pii"]))

        # ---- sentinels
        for v, cnt in numeric_sentinels(s):
            add(Rec(f"sent:{c}:{v}", "high", "Missing values", c, f"Possible sentinel {v:g} in '{c}' ({cnt:,} rows)",
                    "A spike at a code far from the rest of the data is usually a system default meaning 'missing'. "
                    "Never convert without evidence: 0 and -1 are often real values. Confirm with the data owner.",
                    _g(DS, "02_missing_data/04_disguised_and_structural_missing.md"),
                    {"op": "replace_sentinel", "params": {"column": c, "values": f"{v:g}"}}, tags=["review"]))
        for d, cnt in date_sentinels(s):
            add(Rec(f"dsent:{c}:{d}", "high", "Missing values", c, f"Placeholder date {d} in '{c}' ({cnt:,} rows)",
                    "1900-01-01, 1970-01-01 and 9999-12-31 are default/epoch dates, not real events.",
                    _g(DS, "02_missing_data/04_disguised_and_structural_missing.md"),
                    {"op": "replace_sentinel", "params": {"column": c, "values": d}}))

        # ---- dates in the future
        if pd.api.types.is_datetime64_any_dtype(s) and s.notna().any():
            now = pd.Timestamp.now(tz=s.dt.tz) if s.dt.tz is not None else pd.Timestamp.now()
            fut = int((s > now + pd.Timedelta(days=1)).sum())
            if fut:
                add(Rec(f"future:{c}", "medium", "Dates", c, f"{fut:,} future dates in '{c}'",
                        "Future timestamps in historical data are usually typos, time-zone shifts, or placeholders.",
                        _g(DS, "06_dates_and_times.md"),
                        {"op": "filter_rows", "params": {"column": c, "operator": "<=", "value": str(now.date()),
                                                          "action": "keep matching"}}, tags=["review"]))

        # ---- constant
        if r["n_unique"] <= 1 and len(df) > 1:
            add(Rec(f"const:{c}", "low", "Structure", c, f"'{c}' has a single value",
                    "Constant columns carry no information for analysis or models.",
                    _g(DS, "01_triage_and_profiling.md"), {"op": "remove_columns", "params": {"columns": [c]}}))

        # ---- missing values: the decision tree
        null_pct = r["null_pct"]
        if null_pct > 0 and c != target:
            recs.extend(_missing_rec(c, s, r, null_pct, analysis, no_impute, domain))
        if c == target and null_pct > 0:
            add(Rec(f"target:{c}", "high", "Missing values", c, f"Target '{c}' has {null_pct:.1f}% missing",
                    "Never impute the target for training. Exclude those rows from training only, and check whether "
                    "unlabeled rows differ (MNAR).", _g(DS, "02_missing_data/02_missing_value_decision_tree.md"),
                    escalate=True))

        # ---- outliers
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s) and role == "metric" \
                and r.get("p25") is not None:
            iqr = r["p75"] - r["p25"]
            if iqr > 0:
                lo, hi = r["p25"] - 3 * iqr, r["p75"] + 3 * iqr
                n_out = int(((s < lo) | (s > hi)).sum())
                if n_out:
                    why = (f"{n_out:,} values sit beyond 3×IQR. Decide error vs rare-but-real before acting: "
                           "detect, then flag. ")
                    if "Quant" in domain:
                        why += "In market data extreme returns are often the most important observations — flag only."
                    elif "Ecommerce" in domain:
                        why += "Bulk orders and promotions are real demand; flag and model them separately."
                    add(Rec(f"out:{c}", "medium", "Outliers", c, f"Extreme values in '{c}'", why,
                            _g(DS, "04_outliers_and_anomalies.md"),
                            {"op": "handle_outliers", "params": {"columns": [c], "method": "IQR", "k": 3.0,
                                                                 "action": pol["outlier"]}}))
            if r.get("negatives") and any(k in str(c).lower() for k in ("qty", "quantity", "price", "amount", "units", "age")):
                note = ("Returns, refunds and adjustments are legitimate negatives — keep them, split into their own measure."
                        if "Ecommerce" in domain or "Account" in domain else
                        "Check whether negatives are reversals/returns or entry errors before changing anything.")
                add(Rec(f"neg:{c}", "info", "Validity", c, f"{r['negatives']:,} negative values in '{c}'", note,
                        _g("Ecommerce_Supply_Chain_Analyst_Data_Cleaning_Guide_for_AI", "09_returns_cancellations_negatives.md")))

    if pol.get("note"):
        add(Rec("domain", "info", "Policy", None, f"{domain} rules apply", pol["note"],
                _g(pol["folder"], "00_agent_operating_rules.md")))
    recs.sort(key=lambda x: (SEV_ORDER[x.severity], x.category, str(x.column)))
    return recs


def _missing_rec(c, s, r, null_pct, analysis, no_impute, domain) -> list[Rec]:
    tree = _g(DS, "02_missing_data/02_missing_value_decision_tree.md")
    out = []
    numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
    sev = "high" if null_pct >= 20 else "medium" if null_pct >= 5 else "low"
    esc = null_pct > 40
    if null_pct >= 60:
        out.append(Rec(f"sparse:{c}", "medium", "Missing values", c, f"'{c}' is {null_pct:.0f}% empty",
                       "Decision tree Q4: above 60–70% missing with no signal in the missingness, consider dropping the "
                       "column — keep a was_missing indicator if it predicts the target. Over 40% on a column the "
                       "analysis depends on is an escalation trigger.", tree,
                       {"op": "remove_columns", "params": {"columns": [c]}}, escalate=True))
        return out
    head = f"'{c}' is {null_pct:.1f}% missing"
    if not numeric and max(r.get("numeric_share", 0), r.get("date_share", 0)) >= .8:
        out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                       "Convert this column's type first (see the type recommendation), then decide how to treat the gaps.",
                       tree, escalate=esc))
        return out
    if no_impute:
        out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                       f"{domain} / {analysis}: do not impute values in records of reference. Add an indicator and "
                       "route the gaps as exceptions (or report an explicit 'Unknown' bucket).", tree,
                       {"op": "add_missing_indicator", "params": {"columns": [c]}}, escalate=esc))
    elif analysis.startswith("Descriptive"):
        if numeric:
            out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                           "For dashboards, don't impute measures: report the missing count explicitly. Impute only if the "
                           "metric definition requires it and say so in a footnote.", tree, escalate=esc))
        else:
            out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                           "For reporting, show missing categories as an explicit 'Unknown' bucket rather than dropping rows.",
                           tree, {"op": "fill_nulls", "params": {"columns": [c], "method": "'Unknown' label",
                                                                 "add_indicator": False}}, escalate=esc))
    elif "tree" in analysis:
        out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                       "Gradient-boosted trees handle NaN natively: leave it, and add an indicator in case missingness "
                       "is informative.", tree, {"op": "add_missing_indicator", "params": {"columns": [c]}}, escalate=esc))
    elif "linear" in analysis:
        params = {"columns": [c], "method": "median" if numeric else "'Unknown' label", "add_indicator": True}
        out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                       ("Median + indicator is the simple baseline for linear/NN/KNN models (fit on the training split only). "
                        "If correlated features exist, compare KNN or iterative imputation via cross-validation.")
                       if numeric else "Use 'Missing'/'Unknown' as its own level for categoricals.",
                       tree, {"op": "fill_nulls", "params": params}, escalate=esc))
    elif analysis.startswith("Inferential"):
        out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                       "For coefficients and p-values use multiple imputation (MICE, m ≥ 20, Rubin's rules) or FIML in your "
                       "stats tool — single imputation understates variance. Here: add the indicator and export.",
                       _g(DS, "02_missing_data/03_imputation_methods_reference.md"),
                       {"op": "add_missing_indicator", "params": {"columns": [c]}}, escalate=esc))
    elif analysis.startswith("Time series"):
        if numeric:
            out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                           "Continuous signal: interpolate with a max gap length and a flag. If the gap means 'no event' "
                           "(closed day), it is a zero, not a null. Never use future values in forecasting features.",
                           tree, {"op": "interpolate", "params": {"columns": [c], "limit": 3}}, escalate=esc))
        else:
            out.append(Rec(f"miss:{c}", sev, "Missing values", c, head,
                           "Slowly varying state (status, price tier): forward-fill with a staleness limit.",
                           tree, {"op": "fill_down", "params": {"columns": [c], "limit": 5}}, escalate=esc))
    return out
