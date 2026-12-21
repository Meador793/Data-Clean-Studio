# ML Engineer — Data Drift + Messy Data — Cleaning Guide for AI

> **Purpose:** Keep a production ML system correct when the incoming data is **both messy and changing** (e.g., shifting every few weeks). This guide assumes the base cleaning framework (missing values, duplicates, outliers) from the Data Scientist guide and focuses on what changes once **time and production** enter the picture.

## The core problem
In production, every anomaly is ambiguous:
> *Is this a **data quality failure** (a broken pipeline, a new sentinel value, a unit change), or **real-world drift** (customers actually changed)?*

The two need **opposite responses**:
| | Data quality failure | Real-world drift |
|---|---|---|
| Right response | **Fix/quarantine the data**; do NOT retrain on it | **Adapt the model** (recalibrate/retrain); do NOT "clean" it away |
| Wrong response | Retraining on broken data → model learns the bug | Clipping/imputing the new reality → model blind to change |

Most of this guide is about telling them apart quickly and automatically.

## Folder map
| Path | Content |
|---|---|
| `00_agent_operating_rules.md` | Guardrails for an agent operating a live pipeline |
| `01_drift_taxonomy.md` | Every kind of drift, including "quality drift" vs "real drift" |
| `02_detection/01_metrics_and_tests.md` | PSI, KS, χ², JS, Wasserstein, classifier tests, MMD, thresholds |
| `02_detection/02_monitoring_architecture.md` | Reference windows, label delay, performance estimation, tooling |
| `03_messy_data_under_drift/01_missing_values_under_drift.md` | Imputers that go stale; missingness-rate drift |
| `03_messy_data_under_drift/02_duplicates_outliers_categories_under_drift.md` | New categories, moving outlier thresholds, dedup drift |
| `03_messy_data_under_drift/03_schema_and_semantic_drift.md` | Renamed fields, unit changes, definition changes |
| `04_response_playbooks/01_drift_triage_decision_tree.md` | **Master decision tree**: alert → diagnosis → action |
| `04_response_playbooks/02_recurring_drift_runbook.md` | A runbook for data that shifts every 2–4 weeks |
| `04_response_playbooks/03_retraining_and_adaptation_strategies.md` | Windowing, weighting, online learning, recalibration |
| `05_pipeline_engineering.md` | Versioned cleaning artifacts, training/serving parity, contracts |
| `06_llm_cleaning_under_drift.md` | Keeping LLM-based normalization stable while data shifts |
| `templates/` | Drift incident report, monitoring config, retrain decision record |

## Default pipeline (production)
```
ingest → contract check (schema/types) → quarantine bad batches
       → deterministic cleaning (versioned rules)
       → fitted cleaning (versioned imputers/encoders from the TRAINING snapshot)
       → drift monitors (raw AND cleaned AND predictions AND outcomes)
       → model → prediction logging → label join (delayed) → performance monitoring
       → triage (04) → fix data | recalibrate | retrain | rollback
```
