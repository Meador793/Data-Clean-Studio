# 10 — Analysis-Type Playbooks

Pick the playbook matching the task. Each lists the **priority order** and the **default choices** for nulls, duplicates, and outliers.

## A. Descriptive / BI dashboard
- **Nulls:** do not impute; show an "Unknown" bucket; report the completeness %.
- **Duplicates:** remove load dups; resolve entities for distinct counts; keep real repeats for volume metrics.
- **Outliers:** keep; show medians/percentiles; exclude test/internal accounts by documented filter.
- **Priority:** grain correctness → reconciliation to source → consistent categories → freshness.

## B. Inferential statistics / research
- **Nulls:** MCAR test → MI (MICE, m ≥ % missing) with auxiliary variables; FIML/mixed models for longitudinal; sensitivity analysis (complete-case + delta-adjusted).
- **Duplicates:** strict; independence matters. Repeated measures → mixed models or cluster-robust SEs.
- **Outliers:** diagnostics (Cook's D, leverage); robust regression; report both.
- **Pre-register** cleaning rules when possible; avoid forking-paths (trying many cleanings until p < 0.05).

## C. Predictive ML (tabular)
- **Nulls:** tree boosters → native NaN; others → pipeline imputer (median+indicator baseline vs KNN vs Iterative, chosen by CV).
- **Duplicates:** one row per prediction unit; group split on entity.
- **Outliers:** fix errors; winsorize/transform for linear/NN; trees mostly robust.
- **Must:** everything inside a Pipeline; point-in-time features; monitor in production (see ML Drift guide).

## D. Causal inference / uplift
- **Nulls:** missingness in confounders is dangerous. MI including the treatment and outcome; never drop rows conditional on post-treatment variables.
- **Duplicates:** unit = treatment assignment unit.
- **Outliers:** check overlap/positivity; trim extreme propensity scores (e.g., outside [0.05, 0.95]) with a reported estimand change.
- Don't "clean" post-treatment variables into covariates.

## E. Time series forecasting
- **Nulls:** calendar spine; zeros vs no-data vs closed; interpolate short gaps with a flag; never backfill features.
- **Duplicates:** aggregate per period (sum flows, last stock).
- **Outliers:** clean for training + event regressors; keep recurring events (holidays, promotions).
- **Also:** structural breaks (definition changes) → segment or add break dummies; stockouts censor demand (see Supply Chain guide).

## F. Clustering / segmentation
- **Nulls:** KNN/Iterative; check stability with and without imputed rows.
- **Duplicates:** remove dup entities.
- **Outliers:** remove or use robust algorithms; outliers can form their own "segment of one."
- Scale after cleaning; document the feature weighting.

## G. NLP / LLM datasets
- **Nulls:** empty documents removed; truncated text flagged.
- **Duplicates:** exact hash + MinHash/LSH near-dup removal; dedup **across** train/eval.
- **Outliers:** length extremes, wrong language, boilerplate, toxic/PII content filtered by policy.

## H. Data for LLM/RAG retrieval
- Dedup chunks; keep source + timestamp metadata; strip navigation boilerplate; standardize dates/units in text; keep superseded docs out of the index or mark them `superseded=true`.
