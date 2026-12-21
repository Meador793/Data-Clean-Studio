# Data Contract — <dataset> v<semver>

```yaml
dataset: sales.orders
version: 2.1.0
owner: VP Sales Ops
steward: jane.doe
producer: order-service
classification: {criticality: tier2, sensitivity: confidential}
schema:
  - {name: order_id, type: string, required: true, unique: true}
  - {name: customer_id, type: string, required: true, pii: false}
  - {name: amount, type: decimal(18,2), required: true, check: ">= 0"}
  - {name: currency, type: string, required: true, enum_ref: iso_4217}
  - {name: order_ts, type: timestamp_utc, required: true}
  - {name: discount_code, type: string, required: false, missing_semantics: NA_NOT_APPLICABLE}
quality:
  freshness: {max_lag: 2h}
  completeness: {order_id: 1.0, customer_id: 0.999}
  uniqueness: {order_id: 1.0}
  volume: {daily_rows_band: [40000, 120000]}
change_policy: {breaking_change_notice_days: 30, deprecation_window_days: 90}
consumers: [finance_revenue_mart, churn_model_v7]
```
