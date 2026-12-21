# 02.02 — Monitoring Architecture

## Reference windows
| Reference | Pros | Cons | Use |
|---|---|---|---|
| **Training snapshot** | Measures distance from what the model knows | Alerts forever after a real shift | Primary for "is the model still valid?" |
| **Rolling previous window** (e.g., last 4 weeks) | Catches sudden changes | Misses slow drift | Primary for "did something just break?" |
| **Same period last cycle** (last month, last year) | Removes seasonality | Needs history | For recurring/seasonal data |
Run **at least two**: training snapshot + rolling window. Disagreement between them is diagnostic (slow drift vs sudden break).

## Granularity
- Batch size must give stable statistics: pick a window with enough rows (e.g., ≥ 1,000 per numeric feature check) or bootstrap the metric's natural variation to set thresholds.
- **Segment-level monitoring** (by region, channel, device, source system): global metrics can hide a segment that broke entirely.

## Threshold calibration
1. Compute each metric on historical batches where nothing was wrong. This gives the natural variability band.
2. Set warn = p95 of the natural band, alert = p99 (or the business-defined SLA).
3. Backtest: did alerts precede actual performance drops? Tune to minimize alert fatigue.

## Tooling options
| Need | Tools |
|---|---|
| Data tests / contracts | Great Expectations, Soda, dbt tests, pandera |
| Drift reports | Evidently, whylogs (profiles) + WhyLabs, NannyML, Alibi Detect, Deepchecks |
| Streaming drift | `river` (ADWIN, DDM, Page-Hinkley) |
| Observability platforms | Arize, Fiddler, WhyLabs, Monte Carlo (data), Datadog |
| Feature stores (parity) | Feast, Tecton, Databricks/Vertex/SageMaker feature stores |
| Orchestration | Airflow, Dagster, Prefect (drift checks as asset checks) |

## Logging requirements
Log for every prediction: `request_id, ts, model_version, cleaning_artifact_version, raw_features (or hash/sample), cleaned_features, prediction, score`. Without raw and cleaned inputs you cannot diagnose whether drift came from data or from cleaning.
