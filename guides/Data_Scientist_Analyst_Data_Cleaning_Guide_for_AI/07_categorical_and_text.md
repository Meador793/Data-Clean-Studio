# 07 — Categorical & Free-Text Cleaning

## 1. Harmonizing labels
Typical mess: `"NY"`, `"N.Y."`, `"New York"`, `"new york "`, `"Nueva York"`, `"NYC"` (a city, not the state!).

**Pattern: mapping table, not inline code.**
```
raw_value | clean_value | method        | confidence | reviewed_by | version
"N.Y."    | "NY"        | rule:regex    | 1.00       | —           | v3
"Nueva York"| "NY"      | llm:haiku     | 0.93       | analyst_jd  | v3
"NYC"     | NEEDS_REVIEW| llm           | 0.51       | —           | v3
```
Steps:
1. Normalize (case, whitespace, punctuation, NFKC).
2. Exact match against the canonical list.
3. Fuzzy match (RapidFuzz `token_set_ratio` ≥ 90) → auto; 75–90 → review.
4. LLM for the residue, with a constrained output (enum of allowed values + `"UNKNOWN"`).
5. Persist the mapping; apply via join. Next run only processes **unseen** values.

## 2. Rare categories
- Group levels with < N occurrences (or < 1%) into `"Other"`, **computed on train**.
- sklearn: `OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=...)`.
- Don't group rare levels in fraud/medical contexts where the rare level is the signal.

## 3. Unseen categories at inference
Plan for them: `handle_unknown="ignore"` / an `"__UNSEEN__"` bucket, and monitor their rate (a drift signal).

## 4. High cardinality
Options: target encoding (**out-of-fold**, with smoothing, to prevent leakage), frequency encoding, hashing, embeddings, CatBoost's ordered target statistics.

## 5. Ordinal vs nominal
- Encode ordinal levels with an explicit order map (`low < medium < high`), never alphabetical.
- Check for inconsistent scales across sources (1–5 vs 1–10 Likert). Rescale, or keep the source as a feature.

## 6. Free text
| Task | Approach |
|---|---|
| Typos in short labels | Fuzzy match to the canonical list |
| Extract structured fields (size, color, dosage) | Regex first; LLM with JSON schema for the residue |
| Classify into a taxonomy | Embeddings + kNN to labeled examples; LLM for ambiguous cases |
| PII in free text | Detect (Presidio, regex); redact before any external model call |
| Language detection | `fasttext lid` / `langdetect`; route by language |
| Boilerplate/signatures | Strip with rules before analysis |

## 7. Multi-value cells
`"red;blue, green"` → split on normalized delimiters into a bridge table (one row per value), not multiple columns `color_1`, `color_2`.
