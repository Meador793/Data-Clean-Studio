# Amazon EMR (Spark, plus Hive/Trino/Flink)

**Strengths:** full Spark for complex cleaning (UDFs, RapidFuzz, Unicode normalization, ML imputers), **Deequ/PyDeequ** for constraint checks and metric anomaly detection, Iceberg/Hudi/Delta for ACID upserts, EMR Serverless for bursty jobs.

**Gotchas**
- `dropDuplicates` is non-deterministic about which row it keeps; use windows with explicit ordering.
- ANSI mode settings change cast behavior (error vs NULL). Set it explicitly per job.
- Skewed keys (one customer with millions of rows) make dedup windows slow; salt keys or pre-aggregate.
- Writing many small files: coalesce/repartition before write; run table compaction (Iceberg `rewrite_data_files`, Hudi clustering).
- Hudi/Iceberg/Delta each have their own dedup/precombine semantics (Hudi `precombine.field` picks the latest record per key on upsert). Know which one your table uses.
- Spot instances can kill jobs mid-write. Use table formats with atomic commits, and make jobs idempotent.
- Keep the Glue Data Catalog (or Hive metastore) schema in sync with written data.
