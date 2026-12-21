# 05 — Pipeline Engineering for Drift-Resilient Cleaning

## 1. One code path for training and serving
- Package cleaning + feature logic as one library or serialized pipeline (`sklearn.Pipeline` + `joblib`, or feature-store transformations), used by both training and inference.
- Test parity: run the serving path on a training sample and assert identical features.

## 2. Version everything together
```
model_bundle/
  model.bin
  cleaning/
    imputers.joblib          # fitted on train window W
    encoders.joblib
    outlier_caps.json
    category_vocab.json
    mapping_tables@v42.parquet
  reference_profile.json     # drift monitor baseline (from window W)
  metadata.json              # window W, data hash, code commit, lib versions, metrics
```
Every prediction logs `bundle_version`.

## 3. Idempotent, quarantining ingestion
- Dedup on `event_id` at ingest (exactly-once semantics where possible).
- Contracts at the boundary; failures → `quarantine.<table>` with reason codes.
- Late-arriving data → watermark + reprocessing of affected windows.

## 4. Point-in-time features
Feature store or as-of joins so training features equal what was known at prediction time. Snapshot slowly-changing dimensions (SCD2).

## 5. Graceful degradation
| Failure | Fallback |
|---|---|
| Top feature unavailable | Reduced-feature model trained without it |
| Whole batch quarantined | Last good scores + staleness flag; or rules-based fallback |
| Model bundle fails health check | Roll back to the previous champion |

## 6. Testing
- Unit tests for each cleaning rule (with messy fixtures: sentinels, unicode, mixed units).
- Property tests (hypothesis): cleaning never increases row count; never produces values outside declared ranges.
- Replay tests: re-run last month's raw data through the new bundle, then compare predictions.
