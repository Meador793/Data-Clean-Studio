# Snowflake

**Strengths:** `QUALIFY`; rich `TRY_*` functions; VARIANT for semi-structured landing; zero-copy `CLONE` for safe dev; Time Travel + Fail-safe; Streams/Tasks and Dynamic Tables for incremental cleaning; Data Metric Functions; Cortex AI functions; masking and row access policies; `EDITDISTANCE` / `JAROWINKLER_SIMILARITY`.

**Gotchas**
- PRIMARY KEY / UNIQUE / FOREIGN KEY are **not enforced** (only NOT NULL is). Test them.
- `TRY_CAST` accepts only string input; use `TRY_TO_NUMBER`/`TRY_TO_DATE` with explicit formats.
- `TIMESTAMP_NTZ` / `LTZ` / `TZ`: set `TIMESTAMP_TYPE_MAPPING` and session `TIMEZONE` explicitly in pipelines.
- `COPY INTO` load metadata prevents reloading the same file for a period (64 days). After that window, or with `FORCE = TRUE`, duplicates can reappear.
- Case sensitivity: unquoted identifiers are uppercased; quoted mixed-case columns from sources cause "column not found" surprises.
- VARIANT values: `col:field::STRING` returns NULL on missing paths, and JSON `null` vs SQL NULL differ (`IS_NULL_VALUE`).
- Warehouse sizing: large dedup windows may spill. Check the query profile for remote spilling.
