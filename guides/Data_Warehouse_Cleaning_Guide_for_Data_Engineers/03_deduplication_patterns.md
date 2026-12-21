# 03 — Deduplication Patterns (Engineering)

Engineers remove **technical** duplicates. Business-level duplicates (two customer records for one person) go through entity resolution with owner-approved survivorship.

## Sources of technical duplicates
| Source | Cause | Fix |
|---|---|---|
| Re-delivered files | Vendor resends; retry after partial failure | File manifest / checksum ledger; skip already-loaded files (Snowpipe & Auto Loader track loaded files; COPY INTO is idempotent per file within its load-history window) |
| At-least-once streams | Kafka/Kinesis/PubSub retries | Dedup on `event_id` within a watermark window |
| CDC replays | Connector restart, snapshot + log overlap | Order by LSN/SCN/commit sequence; keep the last op per key |
| Overlapping incremental windows | `>= last_run` instead of `>` | Lookback window + idempotent MERGE |
| Join fan-out | Non-unique join key | Assert the join key is unique; fix grain |
| BigQuery streaming | `insertId` dedup is best-effort only | Dedup downstream anyway |

## Pattern 1: idempotent incremental MERGE
```sql
MERGE INTO silver.orders AS t
USING (
  SELECT * FROM bronze.orders
  WHERE _ingested_at >= :last_watermark - INTERVAL '3' DAY   -- lookback for late data
  QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id
                             ORDER BY source_updated_at DESC, _ingested_at DESC) = 1
) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.source_updated_at > t.source_updated_at THEN UPDATE SET ...
WHEN NOT MATCHED THEN INSERT ...;
```
Key ideas: dedup **inside** the source subquery (MERGE fails or is non-deterministic if multiple source rows match one target row); only update when newer; lookback absorbs late data.

## Pattern 2: CDC apply (inserts/updates/deletes)
```sql
-- keep the last change per key by commit order
WITH last AS (
  SELECT * FROM bronze.cdc_customers
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY commit_lsn DESC, op_seq DESC) = 1
)
MERGE INTO silver.customers t USING last s ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE            -- or soft delete: SET is_deleted = TRUE
WHEN MATCHED THEN UPDATE SET ...
WHEN NOT MATCHED AND s.op <> 'D' THEN INSERT ...;
```
Platform helpers: Databricks `AUTO CDC` / `APPLY CHANGES INTO` (Lakeflow Declarative Pipelines / DLT) with `SEQUENCE BY`; Snowflake Streams + Tasks or Dynamic Tables; BigQuery Datastream CDC to BigQuery; AWS DMS → Iceberg/Hudi on EMR/Athena.

## Pattern 3: exact duplicate removal with an audit
```sql
CREATE TABLE audit.dup_removed_<batch> AS
SELECT *, COUNT(*) OVER (PARTITION BY _record_hash) AS copies
FROM bronze.x WHERE _batch_id = :b
QUALIFY ROW_NUMBER() OVER (PARTITION BY _record_hash ORDER BY _ingested_at) > 1;
```

## Pattern 4: legitimate repeats
If the source has no unique event ID and identical rows can be real (two identical $5 purchases), **do not hash-dedup**. Add a synthetic sequence (`ROW_NUMBER() OVER (PARTITION BY _record_hash, _source_file ORDER BY _source_offset)`), so re-delivered *files* dedup but repeats *within* a file survive.

## Validation
- `COUNT(*) = COUNT(DISTINCT pk)` in silver/gold (as a test, since PKs are not enforced).
- Row count reconciles with source counts per batch (± documented rejects).
