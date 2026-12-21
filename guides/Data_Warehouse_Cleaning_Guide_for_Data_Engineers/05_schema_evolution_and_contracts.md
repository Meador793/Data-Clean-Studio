# 05 — Schema Evolution & Data Contracts

## Schema drift capture at ingest
| Platform | Mechanism |
|---|---|
| Databricks | Auto Loader `cloudFiles.schemaEvolutionMode` (`addNewColumns`, `rescue`, `failOnNewColumns`, `none`); `_rescued_data` column captures mismatched/unknown fields; Delta `mergeSchema` |
| Snowflake | `COPY INTO ... MATCH_BY_COLUMN_NAME`; `ENABLE_SCHEMA_EVOLUTION = TRUE` on tables; `INFER_SCHEMA`; land JSON into `VARIANT` |
| BigQuery | Load jobs with `ALLOW_FIELD_ADDITION` / `ALLOW_FIELD_RELAXATION`; land JSON into `JSON` type |
| Fabric | Lakehouse Delta schema evolution (Spark); Dataflows Gen2 column mapping; Data Factory pipelines |
| Redshift | `SUPER` type for semi-structured landing; `COPY` with `JSON 'auto'`; Spectrum external tables |
| Athena / EMR | Glue Data Catalog + crawlers (watch for crawlers silently changing types or creating new tables); Iceberg schema evolution by column ID (safe renames) |

## Policy per change type
| Change | Bronze | Silver/gold |
|---|---|---|
| New column | Accept (rescued/variant) | Ignore until modeled; alert as info |
| Column removed | Accept | **Fail** the model if it's used; alert the owner |
| Type change (compatible widen) | Accept | Warn; cast explicitly |
| Type change (incompatible) | Land as string/rescued | **Fail** contract |
| Rename | Accept | Fail; requires an alias mapping |
| Semantic change (same name, new meaning) | Undetectable by schema | Detect via distribution tests + change calendar |

## Contracts
- dbt model contracts (`contract: {enforced: true}`) enforce column names/types at build.
- Producer-side contracts (protobuf/Avro + schema registry, or a YAML spec like the Open Data Contract Standard) with an owner, SLA, and quality rules.
- CI: a schema diff on PR; breaking changes need a version bump (`orders_v2`) and a deprecation window.

## Rescued-data monitoring
Track `% rows with non-null _rescued_data` (or VARIANT keys not in the modeled set) per batch. Rising rates are the earliest schema-drift signal.
