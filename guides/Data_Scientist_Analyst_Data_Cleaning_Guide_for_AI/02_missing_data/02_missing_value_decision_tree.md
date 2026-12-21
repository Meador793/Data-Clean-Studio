# 02.02 — Missing Value Decision Tree (master)

Walk the tree **per column**, and again for the dataset as a whole.

```
START: column C has nulls
│
├─ Q1. Is the null REAL? (not a sentinel, parse error, blank string, join miss)
│     NO → fix upstream/parse/convert sentinels (see 04_disguised...) → re-profile → restart
│     YES ↓
│
├─ Q2. Is it STRUCTURALLY not applicable? (field doesn't apply to this row)
│     YES → encode as explicit category "N/A" / 0-with-flag / separate feature. DO NOT IMPUTE.
│     NO ↓
│
├─ Q3. Is C the TARGET / LABEL?
│     YES → never impute the target for training. Drop those rows from TRAINING only,
│           OR use semi-supervised methods; investigate whether missing labels are
│           MNAR (e.g., unlabeled = not reviewed = lower risk). Log and escalate.
│     NO ↓
│
├─ Q4. What % is missing?
│     >60–70% and no strong signal in missingness → consider DROPPING THE COLUMN
│                  (keep C_was_missing indicator if it predicts the target)
│     otherwise ↓
│
├─ Q5. What is the mechanism? (see 01_missingness_mechanisms)
│     MCAR & <5% & inference not power-limited → complete-case OK (log it)
│     MCAR & ≥5%           → go to Q6
│     MAR                  → go to Q6 (must include drivers of missingness)
│     MNAR / censored      → go to Q8
│
├─ Q6. What is the ANALYSIS TYPE?
│     Predictive ML with tree boosting (XGBoost/LightGBM/CatBoost/HistGB)
│        → Leave NaN; let the model learn the default split direction.
│          Add indicator if missingness may be informative. Done.
│     Predictive ML, other models (linear, NN, SVM, KNN, k-means)
│        → Q7
│     Inferential statistics (coefficients, p-values, CIs)
│        → MULTIPLE IMPUTATION (MICE, m ≥ 20 or m ≥ % missing), pool with Rubin's rules
│          OR likelihood methods (FIML, mixed models for longitudinal)
│     Descriptive / BI reporting
│        → Usually DO NOT impute. Report counts of missing explicitly ("Unknown" bucket).
│          Impute only if the metric definition requires it and say so in the footnote.
│     Time series
│        → see Q9
│
├─ Q7. Choose the imputer for ML (fit on TRAIN only)
│     Few missing, weakly related features            → Median (numeric) / Mode or "Missing" category (categorical) + indicator
│     Features correlated with C, n < ~100k            → KNNImputer (scale first, k=5–15)
│     Complex relationships, mixed types               → IterativeImputer (MICE) w/ BayesianRidge or ExtraTrees; or MissForest
│     Very large data                                  → IterativeImputer w/ HistGB estimator, or tree-native model, or learned (autoencoder/GAIN) imputers
│     ALWAYS: compare against a simple baseline via CV; keep the simplest that's not worse.
│
├─ Q8. MNAR / censored
│     Add C_was_missing indicator (essential).
│     Censored at a limit → Tobit/censored model or survival analysis.
│     Self-selection      → Heckman selection model / pattern-mixture model.
│     Inference           → Delta-adjusted MI + tipping-point sensitivity analysis.
│     Escalate: report that conclusions depend on untestable assumptions.
│
└─ Q9. Time series
      Gap in a continuous physical signal       → time-based interpolation (linear/spline), limit gap length
      Gap = no event happened (sales on closed day) → it's a ZERO or a calendar exclusion, not a null
      Gap in a slowly varying state (price, status) → forward fill with a MAX staleness limit + staleness flag
      Long gaps                                 → do NOT interpolate; segment the series or model with state-space (Kalman) methods
      Never use future values (backfill/centered interpolation) in features for forecasting.
```

## Hard rules
1. **Dropping rows with nulls is the lazy default and usually introduces bias.** If the missing data isn't random (e.g., richer people refusing to share income), dropping it distorts every estimate downstream.
2. **Never mean-impute and then report correlations or variances** without noting it. Mean imputation shrinks variance and pulls correlations toward zero.
3. **Indicator before fill.** Missingness is often information.
4. **One strategy does not fit all columns.** Decide per column, then check the joint result.
5. **Sensitivity check:** rerun the key result with (a) complete-case and (b) the chosen imputation. If the conclusion flips, report both.

## Quick-pick table
| Situation | Pick |
|---|---|
| Gradient boosting model | Leave NaN (+ indicator optional) |
| Linear/logistic regression for prediction | Median + indicator, or IterativeImputer |
| Regression for inference | MICE (multiple), Rubin's rules |
| Clustering | KNNImputer or IterativeImputer; then check cluster stability with/without |
| Dashboard metric | No imputation; show "Unknown" |
| Survey with skip logic | Structural N/A category; MI for true nonresponse |
| Sensor time series | Time interpolation with gap limit + flag |
| Income / sensitive self-reports | Assume possible MNAR: indicator + MI + delta sensitivity |
| Categorical with many nulls | "Missing" as its own level |
