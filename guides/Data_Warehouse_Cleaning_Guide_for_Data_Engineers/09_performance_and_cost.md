# 09 — Performance & Cost of Cleaning at Scale

| Technique | Snowflake | BigQuery | Databricks | Fabric | Redshift | Athena/EMR |
|---|---|---|---|---|---|---|
| Prune scans | Clustering keys, micro-partition pruning | Partitioning + clustering; `require_partition_filter` | Liquid clustering / Z-order, partitioning | V-Order, partitioned Delta | Sort keys, dist keys | Partitions (Hive/Iceberg hidden partitioning), Parquet/ORC column pruning |
| Incremental processing | Streams, Dynamic Tables, dbt incremental | Incremental Dataform/dbt, partition decorators | Streaming tables, Auto Loader, dbt incremental | Incremental refresh in pipelines | dbt incremental, materialized views | Iceberg MERGE, Spark structured streaming |
| Small-file problem | n/a (managed) | n/a | `OPTIMIZE`, auto-compaction | `OPTIMIZE` | n/a | Compaction (Iceberg `rewrite_data_files`) |

## Cleaning-specific cost tips
- Do cheap filters and casts **before** windows/joins; dedup with `QUALIFY` in one pass rather than self-joins.
- Hash-based change detection (`record_hash`) avoids column-by-column comparisons in MERGE.
- Don't run full-history fuzzy matching on every load. Use **blocking keys** and only compare new or changed records against candidates.
- Approximate profiling (`APPROX_COUNT_DISTINCT`, `APPROX_PERCENTILE`/`APPROX_QUANTILES`) for monitoring.
- Sample for development (`TABLESAMPLE`), never for production cleaning logic decisions without validating on the full set.
- Materialize quarantine/audit tables with a retention policy so they don't grow forever.
