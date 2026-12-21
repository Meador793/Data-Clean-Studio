# 04 — Nulls, Types & Safe Casting

## SQL null semantics traps
| Trap | Example | Fix |
|---|---|---|
| `NOT IN` with NULLs returns nothing | `WHERE id NOT IN (SELECT id FROM x)` where x has NULL ids | `NOT EXISTS` |
| `=` never matches NULL | Join on nullable keys drops rows | Null-safe equality or a coalesced surrogate key |
| `COUNT(col)` ignores NULLs | Completeness looks fine | Compare `COUNT(*)` vs `COUNT(col)` |
| `AVG` ignores NULLs | Average over non-null only | Document; decide whether NULL means 0 |
| `CONCAT` with NULL | Some engines return NULL | `CONCAT_WS` / `COALESCE` |
| Empty string vs NULL | `''` ≠ NULL (Oracle-sourced data differs) | `NULLIF(TRIM(x), '')` |
| `SUM` of all-NULL group = NULL | Shows blank instead of 0 | `COALESCE(SUM(x), 0)` **only if** no rows means zero |

## Null-token normalization macro (dbt, portable)
```sql
{% macro clean_null(col) %}
  CASE WHEN UPPER(TRIM(CAST({{ col }} AS {{ dbt.type_string() }})))
            IN ('', 'NULL', 'NONE', 'N/A', 'NA', 'NAN', '-', '--', '?', '#N/A', 'UNKNOWN')
       THEN NULL ELSE TRIM(CAST({{ col }} AS {{ dbt.type_string() }})) END
{% endmacro %}
```
Numeric sentinels (`-999`, `0`, `1900-01-01`) are **source-specific**: map them per source in a seed/config table, never globally.

## Parse-then-quarantine pattern
```sql
WITH parsed AS (
  SELECT *, <SAFE_CAST>(amount_raw AS DECIMAL(18,2)) AS amount
  FROM stg_raw
)
SELECT * FROM parsed WHERE NOT (amount_raw IS NOT NULL AND amount IS NULL)    -- → silver
-- and separately:
-- SELECT *, 'AMOUNT_UNPARSEABLE' AS _reject_reason FROM parsed WHERE amount_raw IS NOT NULL AND amount IS NULL  -- → quarantine
```

## Type rules
- IDs → strings (leading zeros, very large integers).
- Money → fixed-point `DECIMAL/NUMERIC`, never FLOAT.
- Timestamps → timezone-aware type in UTC (`TIMESTAMP_TZ`/`TIMESTAMP_LTZ` in Snowflake: pick one policy; BigQuery `TIMESTAMP` is UTC; Databricks `TIMESTAMP` is session-tz-dependent for display, while `TIMESTAMP_NTZ` has no zone).
- Booleans → map an explicit list of truthy/falsy tokens; others → NULL + quarantine.
- Semi-structured (JSON/VARIANT/STRUCT): extract with safe accessors (`TRY_PARSE_JSON`, `SAFE.JSON_VALUE`/`JSON_VALUE`, `try_parse_json` / `from_json` with a schema); keep the raw JSON.

## Missing dimension members
Fact rows with a NULL or unknown foreign key → map to a dimension "Unknown" member (`-1`) **and** keep a flag. Don't drop the fact (totals must tie out); don't invent a real member.

## What engineers should NOT do in SQL by default
Mean/median imputation of business measures in shared silver/gold tables. If a mart needs it, put it in a clearly named column (`revenue_imputed`) with an `is_imputed` flag and an owner-approved rule.
