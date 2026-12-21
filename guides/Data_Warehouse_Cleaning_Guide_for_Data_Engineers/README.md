# Data Warehouse Cleaning Guide for Data Engineers

> **Purpose:** An agent-ready decision framework for cleaning messy data **inside** a cloud warehouse or lakehouse (Databricks, Snowflake, Google BigQuery, Microsoft Fabric, Amazon Redshift, Amazon Athena, Amazon EMR) at scale, in SQL/Spark, as repeatable, tested, cost-aware pipelines.
>
> Analysts decide *what* "clean" means for a given question. Data engineers make cleaning **reliable, idempotent, auditable, cheap, and fast**, and preserve raw data so analysts can re-decide later.

## Folder map
| Path | Decides |
|---|---|
| `00_agent_operating_rules.md` | Guardrails for an agent with warehouse write access (cost, blast radius, immutability) |
| `01_layered_architecture.md` | Which cleaning happens in bronze/raw vs silver/staging vs gold/marts |
| `02_platform_syntax_crosswalk.md` | Same cleaning operation, written for each platform |
| `03_deduplication_patterns.md` | Load dups, CDC, late-arriving data, idempotent MERGE |
| `04_nulls_types_and_safe_casting.md` | Safe casts, quarantine of unparseables, null semantics in SQL |
| `05_schema_evolution_and_contracts.md` | Schema drift, contracts, rescued data |
| `06_history_scd_and_point_in_time.md` | SCD2, snapshots, as-of joins, soft deletes |
| `07_data_quality_frameworks.md` | dbt tests, DLT/Lakeflow expectations, Snowflake DMFs, Dataplex, Glue DQ, Deequ, GX |
| `08_in_warehouse_ai_cleaning.md` | Cortex, BigQuery AI, Databricks AI functions, Fabric AI, Bedrock: patterns and cost control |
| `09_performance_and_cost.md` | Partitioning, clustering, incremental models, scan control |
| `10_platform_notes/*.md` | Platform-specific gotchas and features |
| `templates/` | Model template, test suite template, quarantine table DDL, runbook |

## The five laws of warehouse cleaning
1. **Raw is append-only and immutable.** Every cleaned table can be rebuilt from raw.
2. **Every pipeline is idempotent.** Re-running a load for the same window produces the same result, with no new duplicates.
3. **Bad rows are quarantined, not dropped and not coerced.** Each rejected row carries a reason code.
4. **Constraints are mostly NOT enforced** (Snowflake, BigQuery, Redshift, Databricks PK/FK, Fabric): uniqueness and referential integrity must be **tested**, not assumed.
5. **Cleaning logic lives in version-controlled code** (dbt, SQLMesh, Spark jobs, DLT/Lakeflow pipelines), never in ad-hoc UPDATE statements.
