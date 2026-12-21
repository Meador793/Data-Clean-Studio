# 03.02 — Duplicates, Outliers & Categories Under Drift

## Categories
| Problem | Handling |
|---|---|
| New category appears (real: a new product line) | Encode as `__UNSEEN__` at serve time (`handle_unknown="ignore"`/infrequent bucket); track volume; when material, add to the vocabulary at the next retrain |
| Spelling/format variant of a known category ("ca" vs "CA") | Fix in the **deterministic normalization layer** (mapping table), with no retrain needed |
| Category split/merge upstream ("Electronics" → "Phones"+"Computers") | Semantic drift: maintain a **crosswalk** old↔new; retrain with harmonized mapping; backfill history if possible |
| Category frequency shift | Real drift: monitor via PSI/χ²; retrain if performance drops |

**Mapping tables absorb drift without code changes:** unseen raw value → fails lookup → goes to the normalization queue (rules → fuzzy → LLM → human) → added to the mapping → applied on the next batch.

## Outliers
- Outlier thresholds (caps, IQR bounds) are **frozen artifacts** of the training snapshot.
- Monitor the **% of values capped per batch**. If it rises from 1% to 15%, the "outliers" are now the new normal. **Stop capping and retrain.** Continued clipping makes the model blind to the shift.
- Distinguish **spikes** (blips: keep thresholds, maybe exclude from retraining data) from **level shifts** (update thresholds at retrain).
- For anomaly-detection models, retrain the definition of "normal" on a rolling window, but **exclude confirmed incidents** from the new baseline to avoid normalizing attacks/fraud.

## Duplicates
| Drift | Cause | Detection | Action |
|---|---|---|---|
| Duplicate-rate jump | Retries, at-least-once delivery, double loads | dup-key rate per batch | Idempotent ingestion (dedup on event_id), quarantine |
| New near-dup pattern | New source system with different formatting | entity-resolution match rate drops | Update standardization rules; re-run ER |
| Entity merges change features | ER model retrained, cluster IDs shift | feature drift concentrated in entity-aggregated features | Version the crosswalk; keep cluster IDs stable (deterministic survivor IDs); recompute features consistently for train and serve |

## Rule
Every "cleaning artifact" (vocab, mapping table, caps, ER crosswalk) carries a **version**, and the version is logged with each prediction.
