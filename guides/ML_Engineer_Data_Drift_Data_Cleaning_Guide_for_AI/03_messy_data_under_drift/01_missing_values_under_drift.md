# 03.01 — Missing Values Under Drift

## Why imputation breaks in production
| Failure | Mechanism | Symptom |
|---|---|---|
| **Stale imputer statistics** | Median fit on last quarter; real median moved | Imputed rows biased; model errors concentrate in imputed rows |
| **Missingness-rate drift** | Field now null 40% vs 5% in training | The model leans on the imputed value far more than it was trained to |
| **Missingness-mechanism drift** | Nulls used to be random; now an entire segment is null (an upstream integration dropped) | Indicator feature means something different; tree default directions learned for the old pattern now misroute |
| **Indicator flip** | `X_was_missing` was predictive in training ("never filled = low engagement"); now missing due to a bug | Large score shifts for affected rows |
| **KNN reference drift** | KNN imputer uses training neighbors that no longer resemble current rows | Imputed values pulled toward the old population |

## Rules
1. Monitor **null rate per feature per segment**, and the **missingness pattern** (which features go missing together). Pattern changes are often the earliest bug signal.
2. Monitor **performance on imputed vs non-imputed rows** separately once labels arrive.
3. When the null rate jumps:
   - Trace to the source first (contract, upstream changelog, join coverage).
   - If it's a bug: quarantine the batch or serve with a fallback model trained without that feature (keep a **"reduced-feature" fallback model** for top features at risk).
   - If it's real (the field is legitimately less available now): retrain with the new missingness pattern, and the indicator will learn its new meaning.
4. Refit imputers **only together with the model** on a new training window, never alone.
5. Prefer models with **native missing handling + indicators** for drifting data: they degrade more gracefully than mean-imputed linear models.
6. For time-dependent features (last-known value), cap staleness and add an `age_of_value` feature, so the model learns to discount stale fills.

## Decision table
| Observation | Likely cause | Action |
|---|---|---|
| Null rate ↑ in one source/segment, abrupt | Pipeline/integration break | Fix upstream; quarantine; fallback model |
| Null rate ↑ gradually, all segments | Behavior/collection change | Retrain on recent window with indicators |
| Null rate ↓ abruptly | New default value replacing null (sentinel drift) | Check for spikes at 0/-1/""; map back to null |
| Null rate same, imputed-row error ↑ | Imputer statistics stale | Retrain model + imputer together |
