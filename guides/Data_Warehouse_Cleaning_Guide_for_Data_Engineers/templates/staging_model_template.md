# Staging Model Template (dbt-style, portable)

```sql
{{ config(materialized='incremental', unique_key='order_id',
          incremental_strategy='merge', on_schema_change='fail') }}

WITH src AS (
  SELECT * FROM {{ source('shop', 'orders') }}
  {% if is_incremental() %}
  WHERE _ingested_at >= (SELECT {{ dbt.dateadd('day', -3, 'MAX(_ingested_at)') }} FROM {{ this }})
  {% endif %}
),
typed AS (
  SELECT
    NULLIF(TRIM(CAST(order_id AS {{ dbt.type_string() }})), '')          AS order_id,
    {{ clean_null('customer_id') }}                                       AS customer_id,
    {{ safe_cast_decimal('amount_raw') }}                                  AS amount,     -- platform macro
    amount_raw,
    {{ to_utc('order_ts_local', 'source_tz') }}                            AS order_ts_utc,
    UPPER({{ clean_null('currency') }})                                    AS currency_code,
    source_updated_at, _ingested_at, _source_file, _batch_id
  FROM src
),
deduped AS (
  SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
             ORDER BY source_updated_at DESC, _ingested_at DESC) AS _rn
    FROM typed WHERE order_id IS NOT NULL
  ) x WHERE _rn = 1
)
SELECT * EXCEPT (_rn)   -- BigQuery/Databricks/Snowflake(EXCLUDE) syntax differs; list columns if needed
FROM deduped
WHERE NOT (amount_raw IS NOT NULL AND amount IS NULL)   -- unparseables go to quarantine model
```

Companion models: `quarantine_orders` (inverse filters + `_reject_reason`), `audit_orders_counts` (per-batch counts in/out/rejected).
