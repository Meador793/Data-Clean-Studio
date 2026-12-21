# Data Scientist / ML Engineer / Analyst — Data Cleaning Guide for AI

> **Purpose:** A decision framework an AI agent (or a human) can load into context to clean *any* messy tabular dataset correctly, where "correctly" depends on **the question being answered**. It is not a list of tricks. Every step asks *why* the data is messy and *what the analysis needs*.

## How to attach this to an agent
1. Load `00_agent_operating_rules.md` first. It is the system-prompt layer: non-negotiable behaviors.
2. Load `01_triage_and_profiling.md` next. Every job starts there.
3. Load the topic files as needed, or attach the whole folder if context allows (roughly 15–20k tokens).
4. Tell the agent the **analysis type** up front (see `10_analysis_type_playbooks.md`). Most cleaning decisions depend on it.

## Folder map
| Path | What it decides |
|---|---|
| `00_agent_operating_rules.md` | Guardrails: never silently drop, log everything, raw is immutable, when to stop and ask |
| `01_triage_and_profiling.md` | First-pass profiling checklist and severity triage |
| `02_missing_data/01_missingness_mechanisms.md` | MCAR vs MAR vs MNAR, plus how to test for each |
| `02_missing_data/02_missing_value_decision_tree.md` | **The master decision tree** for nulls |
| `02_missing_data/03_imputation_methods_reference.md` | Every method with when to use, when not to, and code |
| `02_missing_data/04_disguised_and_structural_missing.md` | -999, "N/A", 0-as-null, and "not applicable" vs "unknown" |
| `03_duplicates/01_duplicate_types.md` | Exact, key, near, entity-level, and legitimate repeats |
| `03_duplicates/02_dedup_decision_by_analysis_type.md` | Keep/drop/merge depending on the question |
| `03_duplicates/03_fuzzy_matching_entity_resolution.md` | Blocking, similarity, Fellegi-Sunter, survivorship |
| `04_outliers_and_anomalies.md` | Error vs. rare-but-real; detect, then decide |
| `05_consistency_types_formats.md` | Types, units, encodings, whitespace, numeric parsing |
| `06_dates_and_times.md` | Time zones, formats, impossible dates, granularity |
| `07_categorical_and_text.md` | Label harmonization, rare levels, free text, LLM normalization |
| `08_leakage_and_split_hygiene.md` | Cleaning without contaminating your evaluation |
| `09_validation_and_tests.md` | Assertions, expectation suites, reconciliation checks |
| `10_analysis_type_playbooks.md` | End-to-end recipes per analysis type |
| `11_ai_assisted_cleaning_patterns.md` | Where LLMs help, where they hurt, and caching/routing patterns |
| `templates/` | Cleaning log, data quality report, and decision record templates |

## The single most important principle
> **Cleaning is modeling.** Every imputation, dedup, or outlier rule encodes an assumption about how the data was generated. Make the assumption explicit, choose it based on the analysis, and record it so it can be reversed.

## Order of operations (default pipeline)
```
0. Snapshot raw (immutable)            → never edit in place
1. Profile & triage                    → 01
2. Fix structure: types, parsing, encoding, schema → 05, 06
3. Resolve disguised missing values    → 02/04
4. Standardize categories & text       → 07
5. Deduplicate (exact → key → fuzzy)   → 03
6. Split train/test (if modeling)      → 08  ← BEFORE any fitted step
7. Outlier handling                    → 04
8. Missing-value strategy + indicators → 02
9. Validate & reconcile                → 09
10. Write cleaning log + DQ report     → templates/
```
Why this order: parsing errors create fake nulls and fake outliers, so fix structure first. Duplicates distort imputation statistics, so dedup before imputing. Fitted steps (imputers, scalers, outlier thresholds) must be learned from training data only.
