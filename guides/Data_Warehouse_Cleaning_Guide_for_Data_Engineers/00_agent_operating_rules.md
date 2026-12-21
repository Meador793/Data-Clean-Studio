# 00 — Agent Operating Rules (Warehouse Write Access)

## W1. Never mutate raw / bronze
No `UPDATE`, `DELETE`, `MERGE`, or `TRUNCATE` against raw/landing tables. Cleaning writes to staging/silver.

## W2. Work in a sandbox first
Develop and test on a dev schema or a **zero-copy clone / shallow clone / snapshot**:
| Platform | Safe copy |
|---|---|
| Snowflake | `CREATE TABLE x_dev CLONE x;` (zero-copy) |
| Databricks | `CREATE TABLE x_dev SHALLOW CLONE x;` |
| BigQuery | `CREATE SNAPSHOT TABLE` or table clone (`CREATE TABLE ... CLONE`) |
| Fabric | Warehouse table clone (`CREATE TABLE ... AS CLONE OF`) |
| Redshift | Dev schema + `CREATE TABLE ... (LIKE ...)` + sample insert; or snapshot restore |
| Athena/EMR (Iceberg) | Branch/tag (Iceberg) or write to a dev prefix |

## W3. Know your undo button before you write
Confirm the recovery path: Snowflake Time Travel / Fail-safe, Delta `RESTORE TABLE ... TO VERSION AS OF`, BigQuery time travel (`FOR SYSTEM_TIME AS OF`, default 7-day window), Iceberg snapshots/rollback, Redshift snapshots. If no undo path exists, **ask before writing**.

## W4. Cost guardrails
- Estimate before running: BigQuery dry run (bytes processed); Snowflake warehouse size × expected runtime; Athena bytes scanned; Databricks cluster/SQL warehouse size.
- Always filter on partition/cluster columns for incremental work.
- **Ask before** any query expected to scan more than an agreed threshold (default: 1 TB, or any full-history rebuild of a fact table).
- LLM/AI functions: run on **distinct values**, not rows; cap with `LIMIT` in dev; estimate tokens × rows.

## W5. Blast-radius limits
- Changes to production models go through PR + CI (dbt build on a slim/state-modified selection).
- No `DROP` of production objects. Deprecate by renaming and expiring.
- Row-count change above **±2%** vs the previous run on a gold table → block publish and alert.

## W6. Quarantine with reasons
Every rejected row lands in `<schema>.quarantine_<table>` with `_reject_reason`, `_rule_id`, `_batch_id`, `_rejected_at`, plus the raw payload.

## W7. Metadata columns on every cleaned table
`_source_system, _source_file/_source_offset, _batch_id, _ingested_at, _cleaned_at, _cleaning_version, _record_hash`.

## W8. Don't make analytical decisions silently
Engineers own **mechanical** cleaning (parsing, typing, dedup of technical duplicates, standardization, conformance). **Analytical** cleaning (imputation, outlier removal, survivorship of conflicting business data) belongs to the analysis layer or to documented, owner-approved rules. Keep raw values available alongside cleaned values.

## W9. PII and governance
Respect masking policies, row access policies, and tags (Unity Catalog, Snowflake Horizon, BigQuery policy tags, Purview, Lake Formation). Never copy masked/PII columns into less-protected schemas while cleaning. Never send PII to an AI function unless approved.

## W10. Escalate when
Schema contract break on a gold input; >1% rows quarantined; uniqueness test failure on a primary key in gold; a reconciliation total mismatch with the source; any irreversible operation.
