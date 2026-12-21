# Test Suite Template (dbt YAML)

```yaml
version: 2
models:
  - name: stg_shop__orders
    config: {contract: {enforced: true}}
    tests:
      - dbt_utils.expression_is_true:
          expression: "order_ts_utc <= {{ dbt.current_timestamp() }}"
      - dbt_utils.recency: {datepart: hour, field: _ingested_at, interval: 26}
    columns:
      - name: order_id
        data_type: string
        tests: [unique, not_null]
      - name: amount
        data_type: numeric(18,2)
        tests:
          - dbt_utils.accepted_range: {min_value: 0, inclusive: true}
      - name: currency_code
        tests:
          - accepted_values: {values: ['USD','EUR','GBP','CAD'], config: {severity: warn}}
      - name: customer_id
        tests:
          - relationships: {to: ref('dim_customer'), field: customer_id, config: {severity: warn}}
  - name: quarantine_orders
    tests:
      - dbt_utils.expression_is_true:
          expression: "_reject_reason IS NOT NULL"
```
Add a singular test that fails if the quarantine share exceeds 1% of the batch.
