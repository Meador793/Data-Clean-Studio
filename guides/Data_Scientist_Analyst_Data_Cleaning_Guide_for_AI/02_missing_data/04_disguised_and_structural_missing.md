# 02.04 — Disguised, Structural & Semantic Missing Values

Half of missing-data problems are **not visible as NULL**. Find these before running any missing-data analysis.

## 1. Disguised missing (sentinels and placeholders)
| Pattern | Examples | Detection |
|---|---|---|
| Numeric sentinels | `-999`, `-99`, `-1`, `0`, `9999`, `99999` | Spikes in `value_counts()`; values far outside the plausible range |
| Date sentinels | `1900-01-01`, `1970-01-01` (Unix epoch), `9999-12-31`, `0001-01-01` | Frequency of exact dates |
| String placeholders | `"N/A"`, `"NA"`, `"n/a"`, `"null"`, `"NULL"`, `"None"`, `"-"`, `"?"`, `"."`, `"unknown"`, `"TBD"`, `""`, `" "` | Normalize case/whitespace and check against a list |
| Default dropdown values | First option in a form ("Alabama", "Afghanistan", "January 1") overrepresented | Compare to expected population share |
| Excel artifacts | `#N/A`, `#VALUE!`, `#DIV/0!`, `#REF!` | String match |
| Zero-padded IDs lost | `00123` → `123` | Length distribution of IDs |

```python
NA_TOKENS = {"", "na", "n/a", "null", "none", "nan", "-", "--", "?", ".", "unknown",
             "tbd", "#n/a", "#value!", "#div/0!", "#ref!", "missing", "not available"}
def normalize_nulls(s: pd.Series) -> pd.Series:
    if s.dtype == object:
        mask = s.astype(str).str.strip().str.lower().isin(NA_TOKENS)
        s = s.mask(mask)
    return s
# read-time: pd.read_csv(path, na_values=list(NA_TOKENS), keep_default_na=True)
```
**Agent rule:** never auto-convert numeric sentinels (`0`, `-1`) to null without evidence. Show the spike, explain it, and either confirm with metadata or ask. `0` is often a real value.

## 2. Structural missing ("not applicable")
The value **cannot exist** for that row.
| Example | Correct encoding |
|---|---|
| `spouse_income` for single people | Category "No spouse" or 0 + `has_spouse` flag |
| `pregnancy_status` for males | "Not applicable" |
| `days_since_last_purchase` for never-purchased | Sentinel feature + `ever_purchased=0` |
| Survey skip logic | Code `"Skipped (logic)"` distinct from `"Refused"` / `"Don't know"` |

**Never impute structural missing values.** Imputing a "spouse income" for a single person invents a fact.

## 3. Semantic types of absence (keep them distinct)
| Code | Meaning | Analytical treatment |
|---|---|---|
| Not applicable | Cannot exist | Category / flag |
| Not collected | Field didn't exist yet (schema change) | Period split; don't impute across eras blindly |
| Unknown | Exists, not known | True missing: impute or model |
| Refused | Known by subject, withheld | Likely MNAR: indicator required |
| Below detection limit | Exists, < threshold | Censored: censored-data methods |
| Pending | Will exist later (claims not yet paid) | Right-censoring / development triangles |
| Zero | Real value of zero | Not missing at all |

## 4. Join-induced missing
LEFT JOINs create nulls for unmatched keys. Before imputing a joined column:
- Check key formatting mismatches (case, whitespace, leading zeros, type mismatch int vs string).
- Check for time-validity mismatches (dimension row not effective on that date).
- A null from "no match" usually means **zero** (no transactions) or **unknown entity**. Decide which.

## 5. Coercion-induced missing
`pd.to_numeric(errors="coerce")` and `pd.to_datetime(errors="coerce")` silently produce NaN. Always:
```python
parsed = pd.to_numeric(s, errors="coerce")
failed = s[parsed.isna() & s.notna()]
log(f"{len(failed)} unparseable values in {s.name}: {failed.value_counts().head(20).to_dict()}")
```
Fix the parser (currency symbols, thousands separators, European decimals, parentheses for negatives) before accepting nulls.
