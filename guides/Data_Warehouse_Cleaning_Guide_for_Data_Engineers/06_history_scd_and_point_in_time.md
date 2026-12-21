# 06 — History, SCD & Point-in-Time Correctness

## Why engineers own this
Cleaning by overwriting ("keep latest") destroys history that analysts and ML need for as-of analysis. Keep history; derive "current" views from it.

## SCD Type 2 pattern
Columns: `valid_from`, `valid_to` (NULL or `9999-12-31` for current), `is_current`, `record_hash`.
- New version only when `record_hash` changes (ignore no-op updates, which otherwise create fake history).
- Out-of-order updates: order by the **source** timestamp/sequence, not by ingestion time; rebuild affected key histories when late records arrive.
- Tools: dbt snapshots (`strategy: timestamp` or `check`), Databricks `AUTO CDC ... STORED AS SCD TYPE 2`, Snowflake Dynamic Tables / Streams, custom MERGE.

## Soft deletes
Sources that hard-delete → detect via full-snapshot comparison or CDC delete ops → `is_deleted`, `deleted_at`. Never silently lose deleted entities from history.

## Point-in-time joins
```sql
-- facts joined to the dimension version valid at event time
FROM fct_orders f
JOIN dim_customer_scd2 d
  ON f.customer_id = d.customer_id
 AND f.order_ts >= d.valid_from
 AND f.order_ts <  COALESCE(d.valid_to, TIMESTAMP '9999-12-31 00:00:00')
```
Validate: each fact matches **exactly one** dimension version (test for 0 or >1 matches, which reveals overlapping or gapped validity ranges).

## Late-arriving dimensions
Fact arrives before its dimension row → assign an inferred member (`is_inferred = TRUE`) and update it when the real row lands; never drop the fact.

## Restatements
Source corrections to past periods: reprocess affected partitions idempotently; record `restated_at` and keep the prior published version (Time Travel / snapshot) for audit.
