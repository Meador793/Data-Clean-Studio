# 07 — Data Quality Frameworks by Platform

| Platform | Native / common options | Typical use |
|---|---|---|
| Any (SQL) | **dbt tests** (`unique`, `not_null`, `accepted_values`, `relationships`, dbt-utils, dbt-expectations), dbt unit tests; **SQLMesh audits**; **Soda**; **Great Expectations** | Model-level tests in CI and production runs |
| Databricks | **Lakeflow Declarative Pipelines (formerly DLT) expectations**: `EXPECT (cond) ON VIOLATION DROP ROW / FAIL UPDATE` or warn; Delta `CHECK` constraints and `NOT NULL` (enforced); **Lakehouse Monitoring** (profiles, drift); Unity Catalog lineage | Inline row-level quality at ingest; quarantine via inverted expectations |
| Snowflake | **Data Metric Functions** (system DMFs such as NULL_COUNT, DUPLICATE_COUNT, FRESHNESS, plus custom DMFs) scheduled on tables; Horizon governance; alerts | Continuous table-level monitoring |
| BigQuery | **Dataplex data quality** (auto DQ scans and rules); data profiling scans; assertions in **Dataform** | Scheduled scans and pipeline assertions |
| Fabric | Notebooks with GX/Soda/pandera; Purview data quality; Data Activator alerts | Lakehouse checks in Spark |
| Redshift | dbt/Soda/GX; Redshift doesn't enforce PK/unique/FK, so test them | SQL tests |
| Athena / Glue / EMR | **AWS Glue Data Quality** (DQDL rules, recommendations); **Deequ / PyDeequ** on Spark (constraint verification, anomaly detection on metrics) | Lake-scale checks |

## Severity → action mapping
| Severity | Example | Pipeline action |
|---|---|---|
| Fatal | PK not unique in gold; contract break | Fail the run; don't publish |
| Row-level reject | Unparseable amount | Quarantine the row; continue |
| Warn | Null rate up 3pp | Publish; alert the owner |
| Info | New column in bronze | Log |

## Inline quarantine example (Databricks declarative pipeline, SQL)
```sql
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_id     EXPECT (order_id IS NOT NULL)      ON VIOLATION DROP ROW,
  CONSTRAINT valid_amount EXPECT (amount >= 0)               ON VIOLATION DROP ROW,
  CONSTRAINT valid_ts     EXPECT (order_ts <= current_timestamp())
) AS SELECT ... FROM STREAM(bronze_orders);
-- quarantine table: same source, WHERE NOT (order_id IS NOT NULL AND amount >= 0)
```
(Keep the syntax aligned to your runtime version; the product was renamed from DLT to Lakeflow Declarative Pipelines.)

## Minimum test suite per gold table
- PK unique + not null
- FK relationships to dims (or to the Unknown member)
- Accepted values for status/enum columns
- Row count within the historical band; freshness within the SLA
- Reconciliation: sum of key measures vs source/control totals
- No future dates; `valid_from < valid_to` for SCD tables
