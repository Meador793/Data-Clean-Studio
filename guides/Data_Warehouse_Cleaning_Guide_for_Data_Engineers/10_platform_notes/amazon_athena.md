# Amazon Athena (Trino engine) + Glue Data Catalog

**Strengths:** serverless SQL on S3; `try_cast`, `try()`; `levenshtein_distance`; Iceberg tables with `MERGE`/`UPDATE`/`DELETE`, time travel, schema evolution; CTAS for rewriting cleaned data; AWS Glue Data Quality; Lake Formation governance.

**Gotchas**
- **Hive-format tables are effectively immutable:** cleaning means CTAS / `INSERT INTO` new tables or partition rewrites. Use **Iceberg** for upserts and dedup-in-place.
- No `QUALIFY` in Trino: wrap `ROW_NUMBER()` in a subquery.
- Billing per TB scanned: partition (and use partition projection) and store as Parquet/ORC with compression.
- Glue crawlers may infer types differently across partitions (`string` vs `bigint`), producing `HIVE_PARTITION_SCHEMA_MISMATCH`. Define schemas explicitly for production tables.
- CSV SerDe nuances: quoted fields with embedded commas/newlines need `OpenCSVSerDe` (which treats all columns as strings), and the header row must be skipped (`skip.header.line.count`).
- Timestamps: Trino `timestamp` vs `timestamp with time zone`. Normalize at write time.
- Duplicate files in S3 prefixes (re-delivery) produce duplicate rows. Track loaded object keys/ETags.
