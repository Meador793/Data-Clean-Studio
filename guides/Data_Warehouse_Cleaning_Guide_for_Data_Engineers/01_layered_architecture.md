# 01 — Layered Architecture: Where Each Cleaning Step Lives

| Layer (medallion / dbt naming) | Purpose | Cleaning allowed | Not allowed |
|---|---|---|---|
| **Bronze / raw / landing** | Exact copy of the source | Add ingestion metadata; capture rescued/malformed records | Any change to values; dedup; filtering |
| **Silver / staging (`stg_`)** | One model per source table: typed, renamed, standardized | Safe casts; trim/case; null-token normalization; timezone to UTC; unit standardization; technical dedup (load/CDC duplicates); quarantine | Business logic; joins across sources (beyond lookups); imputation |
| **Silver / intermediate (`int_`)** | Conformed entities across sources | Entity resolution; survivorship (owner-approved rules); conformed dimensions; SCD2 history | Metric definitions |
| **Gold / marts (`fct_`, `dim_`)** | Business-ready facts/dimensions, metrics | Business rules (documented); "Unknown" members for missing dims; aggregate grains | Statistical imputation (unless the metric definition requires it) |
| **ML feature layer** | Point-in-time features | Feature-specific imputation **fit on training windows** (usually outside SQL) | Leaking future data |

## Why
- Decisions get harder to reverse as you move up the layers. Keep irreversible-looking changes (dedup survivorship, filtering) as high as possible, and keep the raw value alongside the cleaned one.
- One staging model per source gives one place to fix each source's quirks.

## Standard column handling pattern in staging
```sql
SELECT
  -- ids as trimmed strings
  NULLIF(TRIM(CAST(customer_id AS STRING)), '')                    AS customer_id,
  -- normalize null tokens
  CASE WHEN UPPER(TRIM(country)) IN ('', 'N/A', 'NA', 'NULL', 'NONE', '-', 'UNKNOWN')
       THEN NULL ELSE UPPER(TRIM(country)) END                      AS country_code,
  -- safe cast, keep raw
  <SAFE_CAST>(REPLACE(REPLACE(amount_raw, '$', ''), ',', '') AS NUMERIC(18,2)) AS amount,
  amount_raw,
  -- timestamps to UTC
  <TO_UTC>(event_ts_local, source_tz)                               AS event_ts_utc,
  _ingested_at, _source_file
FROM {{ source('app', 'orders') }}
```
`<SAFE_CAST>` and `<TO_UTC>` per platform: see `02_platform_syntax_crosswalk.md`.
