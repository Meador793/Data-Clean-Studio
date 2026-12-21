# 02 — Platform Syntax Crosswalk

> Engines evolve quickly. Before relying on a function, **verify it exists in your engine version** (e.g., Redshift and Fabric Warehouse have added functions over time). The portable fallback is listed where one is needed.

## Safe casting (bad value → NULL instead of query failure)
| Platform | Number | Date with format |
|---|---|---|
| Snowflake | `TRY_TO_NUMBER(x, 18, 2)` / `TRY_CAST(x AS NUMBER(18,2))` (string input) | `TRY_TO_DATE(x, 'MM/DD/YYYY')` |
| BigQuery | `SAFE_CAST(x AS NUMERIC)` | `SAFE.PARSE_DATE('%m/%d/%Y', x)` |
| Databricks SQL | `try_cast(x AS DECIMAL(18,2))` | `try_to_timestamp(x, 'MM/dd/yyyy')` → `to_date(...)` |
| Fabric Warehouse (T-SQL) | `TRY_CAST(x AS DECIMAL(18,2))` / `TRY_CONVERT` | `TRY_CONVERT(date, x, 101)` (101 = mm/dd/yyyy) |
| Redshift | Regex guard: `CASE WHEN x ~ '^-?[0-9]+(\\.[0-9]+)?$' THEN x::DECIMAL(18,2) END` (check if your version has TRY_CAST) | `CASE WHEN x ~ '^[0-9]{2}/[0-9]{2}/[0-9]{4}$' THEN TO_DATE(x,'MM/DD/YYYY') END` |
| Athena (Trino) | `try_cast(x AS decimal(18,2))` | `try(date_parse(x, '%m/%d/%Y'))` |
| EMR / Spark SQL | `try_cast(x AS DECIMAL(18,2))` (Spark ≥3.2); non-ANSI `CAST` also returns NULL | `to_date(x, 'MM/dd/yyyy')` (NULL on failure when ANSI off; use `try_to_timestamp` in newer Spark) |

**Always capture what failed:** `WHERE x IS NOT NULL AND <safe_cast>(x) IS NULL` → quarantine.

## Keep latest row per key
| Platform | Pattern |
|---|---|
| Snowflake, Databricks, Redshift | `SELECT * FROM t QUALIFY ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC, _ingested_at DESC) = 1` |
| BigQuery | Same `QUALIFY`; BigQuery requires a `WHERE`, `GROUP BY`, or `HAVING` alongside it, so add `WHERE TRUE` if needed |
| Fabric T-SQL, Athena/Trino, Spark (older) | `SELECT * FROM (SELECT *, ROW_NUMBER() OVER (...) AS rn FROM t) s WHERE rn = 1` |
| Spark DataFrame | `Window.partitionBy("id").orderBy(F.desc("updated_at"))` + `row_number()`; `dropDuplicates(["id"])` only for **exact** technical dups (it keeps an arbitrary row) |

## Convert local time to UTC
| Platform | Expression |
|---|---|
| Snowflake | `CONVERT_TIMEZONE('America/New_York', 'UTC', ts_ntz)` |
| BigQuery | `TIMESTAMP(datetime_col, 'America/New_York')` (returns a UTC TIMESTAMP) |
| Databricks / Spark | `to_utc_timestamp(ts, 'America/New_York')` |
| Fabric T-SQL | `ts AT TIME ZONE 'Eastern Standard Time' AT TIME ZONE 'UTC'` (Windows zone names) |
| Redshift | `CONVERT_TIMEZONE('America/New_York', 'UTC', ts)` |
| Athena | `with_timezone(ts, 'America/New_York') AT TIME ZONE 'UTC'` |

## String similarity / fuzzy matching
| Platform | Available |
|---|---|
| Snowflake | `EDITDISTANCE`, `JAROWINKLER_SIMILARITY`, `SOUNDEX` |
| BigQuery | `EDIT_DISTANCE`, `SOUNDEX`; vector search for embeddings |
| Databricks / Spark | `levenshtein`, `soundex`; vector search; Python UDFs (RapidFuzz) |
| Fabric | `SOUNDEX`, `DIFFERENCE` in T-SQL; do serious fuzzy work in a Spark notebook |
| Redshift | `SOUNDEX`, `DIFFERENCE`; Lambda UDF for Levenshtein/Jaro-Winkler |
| Athena | `levenshtein_distance`, `hamming_distance` |

## Row hashing (change detection, idempotency)
| Platform | Expression |
|---|---|
| Snowflake | `SHA2(CONCAT_WS('||', COALESCE(a,''), COALESCE(b,'')))` or `HASH(a, b)` |
| BigQuery | `TO_HEX(SHA256(CONCAT(IFNULL(a,''), '||', IFNULL(b,''))))` or `FARM_FINGERPRINT(...)` |
| Databricks / Spark | `sha2(concat_ws('||', a, b), 256)` (`concat_ws` skips NULLs, so coalesce to a sentinel if NULL vs '' matters), `xxhash64(a, b)` |
| Fabric T-SQL | `HASHBYTES('SHA2_256', CONCAT_WS('||', a, b))` |
| Redshift | `SHA2(COALESCE(a,'') || '||' || COALESCE(b,''), 256)`, `MD5(...)` |
| Athena | `to_hex(sha256(to_utf8(concat_ws('||', a, b))))` |
> NULL handling in hashes: coalesce NULLs to an explicit token (e.g., `'\\N'`) so `NULL` and `''` hash differently.

## Null-safe equality (for MERGE change detection)
| Platform | Operator |
|---|---|
| Snowflake | `EQUAL_NULL(a,b)` / `a IS NOT DISTINCT FROM b` |
| BigQuery, Athena, Databricks | `a IS NOT DISTINCT FROM b` (Databricks/Spark also `a <=> b`) |
| Fabric T-SQL | `IS NOT DISTINCT FROM` (check version) |
| Redshift / portable | `(a = b OR (a IS NULL AND b IS NULL))` |

## Regex cleanup (strip non-digits from phone)
| Platform | Expression |
|---|---|
| Snowflake / BigQuery / Redshift / Databricks | `REGEXP_REPLACE(phone, '[^0-9]', '')` |
| Athena | `regexp_replace(phone, '[^0-9]', '')` |
| Fabric T-SQL | Regex functions are newer; check availability, else `TRANSLATE`/`REPLACE` chains, or do it in Spark |

## Whitespace and Unicode
- `TRIM` misses non-breaking spaces (U+00A0) and zero-width characters. Use `REGEXP_REPLACE(x, '[\\s\\x{00A0}\\x{200B}-\\x{200D}\\x{FEFF}]+', ' ')` (escape syntax varies by engine) then `TRIM`.
- Unicode normalization (NFKC) is not native in most SQL engines: Snowflake/BigQuery/Databricks UDFs (Python/JS), or do it in Spark.

## Upsert / MERGE availability
| Platform | Notes |
|---|---|
| Snowflake, BigQuery, Databricks (Delta), Redshift | `MERGE INTO` supported |
| Fabric Warehouse | Check MERGE support for your item/version; fallback: `DELETE` + `INSERT` in one transaction |
| Fabric Lakehouse | Delta `MERGE` via Spark |
| Athena | `MERGE INTO` on **Iceberg** tables only; Hive tables → CTAS / `INSERT OVERWRITE` partition rewrite |
| EMR | Delta/Iceberg/Hudi MERGE via Spark; plain Parquet → partition overwrite |
