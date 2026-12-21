# Google BigQuery

**Strengths:** `SAFE_CAST` and the `SAFE.` prefix for any function; `QUALIFY`; partitioning + clustering; time travel; table clones/snapshots; Dataplex data quality and profiling; Dataform assertions; BigQuery ML / AI functions and `VECTOR_SEARCH`; `EDIT_DISTANCE`.

**Gotchas**
- Primary/foreign keys are **unenforced**; uniqueness must be tested.
- Billing is per bytes scanned (on-demand): `SELECT *` during profiling is expensive. Select columns; use dry runs; set `require_partition_filter`.
- `QUALIFY` needs a `WHERE`, `GROUP BY`, or `HAVING` clause in the same query (`WHERE TRUE` works).
- Streaming insert `insertId` dedup is best-effort; the Storage Write API offers exactly-once with stream offsets. Still dedup downstream.
- `TIMESTAMP` is UTC; `DATETIME` has no zone. Convert with `TIMESTAMP(dt, 'Zone')`.
- DML quotas/concurrency: prefer batched `MERGE` over many small updates.
- NUMERIC (38,9) vs BIGNUMERIC: pick deliberately for money with many decimals.
