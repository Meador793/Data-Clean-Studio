# 05 — Consistency: Types, Formats, Units, Encodings

## 1. Data types
| Problem | Fix | Gotcha |
|---|---|---|
| Numbers as text | Strip currency/thousand separators, then `to_numeric` | Parentheses mean negative in accounting: `(1,234)` → −1234 |
| European decimals | `1.234,56` → swap separators by locale | Detect locale per source, not per value |
| Percent strings | `"12%"` → 0.12 (decide the convention and document it) | Mixed `12` and `0.12` in one column, so check the range |
| Booleans | Map `{Y, Yes, TRUE, 1, T}` → True | Don't map unknowns to False |
| IDs as numbers | Keep IDs as **strings** | Leading zeros lost; float conversion → `1.23e+15` |
| Scientific notation from Excel | Re-export as text or recover from the source | Precision may be irrecoverable |
| Mixed types in one column | Split into value + type columns | e.g., "5 days" vs "2 weeks" |

## 2. Units and scales
- Build a **unit registry** per column (`expected_unit`, `allowed_range`).
- Detect mixed units with bimodal distributions or range clusters (lb vs kg ≈ ×2.2; cm vs m ×100; cents vs dollars ×100; thousands vs units ×1000).
- Convert to one canonical unit; keep `original_unit`.
- Currency: convert with the **rate as of the transaction date**, store the rate used and the source; never sum mixed currencies.

## 3. Strings
```python
import unicodedata, re
def clean_str(s):
    if s is None: return None
    s = unicodedata.normalize("NFKC", s)          # full-width chars, ligatures
    s = s.replace(" ", " ")                   # non-breaking space
    s = re.sub(r"[​-‍﻿]", "", s)    # zero-width chars / BOM
    s = re.sub(r"\s+", " ", s).strip()
    return s
```
- Case: lowercase for matching keys; keep the display version separately.
- Encoding: detect with `charset-normalizer`; fix mojibake with `ftfy.fix_text`.
- Smart quotes, en/em dashes: normalize for matching.

## 4. Structured fields
| Field | Standard |
|---|---|
| Phone | E.164 via `phonenumbers` |
| Email | Lowercase, trim; validate syntax; don't "fix" domains automatically |
| Address | Parse with `usaddress`/`libpostal`; standardize via a postal service (CASS in the US) |
| Country | ISO 3166-1 alpha-2/3 |
| Currency | ISO 4217 |
| Language | BCP-47 |
| Industry | NAICS/SIC; map free text with a lookup table, LLM only for the residue |
| Names | Separate given/family when possible; don't force Western ordering |

## 5. Schema consistency
- Enforce with contracts (`pandera`, `pydantic`, dbt contracts, Great Expectations).
- Columns renamed or split upstream: maintain an alias map per source version.
- Cross-field rules: `total == sum(parts)` within tolerance; `start <= end`; `discount <= price`.

## 6. Derived fields
Recompute derived fields (totals, ages, durations, BMI) **from cleaned components** rather than cleaning them separately. Flag rows where the stored value disagrees with the recomputed one. That disagreement is itself a quality signal.
