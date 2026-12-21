# Monitoring Config Example

```yaml
model: churn_v7
bundle_version: 2026-10-15_w12
references:
  - name: training_snapshot   # from bundle reference_profile.json
  - name: rolling_28d
  - name: same_phase_last_cycle
segments: [region, channel, source_system]
features:
  default:
    null_rate:      {warn_abs_delta: 0.05, alert_ratio: 2.0}
    psi:            {warn: 0.10, alert: 0.25, bins: reference_deciles}
    unseen_cat_rate: {warn: 0.01, alert: 0.05}
    pct_capped:     {warn: 0.03, alert: 0.10}
    sentinel_values: [0, -1, -999, "", "N/A"]
  overrides:
    tenure_days: {psi: {warn: 0.15, alert: 0.30}}   # naturally drifts
dataset:
  row_count: {band_from_history: p01-p99}
  dup_key_rate: {alert: 0.001}
  schema_hash: {on_change: block}
  domain_classifier_auc: {warn: 0.65, alert: 0.75}
model_outputs:
  prediction_psi: {warn: 0.1, alert: 0.25}
  estimated_auc_cbpe: {alert_below: 0.78}
  ece: {alert_above: 0.05}
schedule: {batch: daily, report: weekly, retrain_review: every_21d}
```
