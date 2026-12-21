# 00 — Agent Operating Rules (Production / Drift)

## P1. Monitor raw, cleaned, prediction, and outcome layers separately
Drift in **raw** data that disappears after cleaning may mean the cleaning is *hiding* reality (e.g., clipping a real upward shift). Drift that appears **only after cleaning** means the cleaning logic is broken. Always compare both.

## P2. Cleaning parameters are model artifacts
Imputer medians, KNN reference sets, outlier caps, category vocabularies, and encoders are **versioned with the model** and only change when the model is retrained. Never refit them on live data alone ("silent re-fit" = training/serving skew).

## P3. Quarantine, don't coerce
A batch failing schema/contract checks goes to a quarantine table; the model is served from the last good features (with staleness flags) or degrades gracefully. Never coerce unparseable values to NaN and pass them through as "missing."

## P4. Diagnose before retraining
No automatic retrain on a drift alert without passing the triage tree (`04_response_playbooks/01`). Retraining on corrupted data bakes the corruption in.

## P5. Distinguish feature importance
Drift in a feature the model barely uses is low priority. Weight alerts by feature importance (e.g., SHAP-weighted drift).

## P6. Labels arrive late: estimate performance in the meantime
Use performance estimation (confidence-based, e.g., CBPE/DLE in NannyML) and prediction-distribution drift as early signals, then confirm with realized labels.

## P7. Every retrain is a release
Gate it behind: a golden-set evaluation, backtest on recent windows, comparison to the champion, a shadow or canary deployment, and rollback ability.

## P8. Never "clean away" the target's new reality
If the outcome distribution shifts (prior/label shift), recalibrate or retrain. Do not resample or reweight to force the old base rate unless that is the explicit business decision.

## P9. Escalation triggers
- Schema change on any model input.
- Null rate of a top-10 feature changes by more than 2× or by more than 10 percentage points.
- Unseen-category rate above 5% in a top feature.
- PSI > 0.25 on a top-5 feature, or domain-classifier AUC > 0.75.
- Estimated or realized performance drops beyond the SLA.
- Prediction distribution shifts with **no** input drift (suggests a pipeline bug or concept drift).

## P10. Log everything with time
Every alert, diagnosis, and action is recorded with batch IDs, model version, cleaning-artifact version, and the reference window used.
