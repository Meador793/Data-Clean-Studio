# Databricks (Delta Lake / Unity Catalog)

**Strengths for cleaning:** Auto Loader with `_rescued_data`; declarative pipeline expectations (Lakeflow, formerly DLT); `AUTO CDC`/`APPLY CHANGES` for CDC and SCD2; Delta `CHECK`/`NOT NULL` constraints (enforced); time travel and `RESTORE`; Unity Catalog lineage, tags, masking; AI Functions; Lakehouse Monitoring.

**Gotchas**
- PK/FK constraints in Unity Catalog are **informational** (not enforced). Test uniqueness.
- `dropDuplicates()` keeps an arbitrary row. Use a window with explicit ordering when the payload differs.
- `MERGE` fails if multiple source rows match one target row. Dedup the source first.
- ANSI mode (`spark.sql.ansi.enabled`, default on in newer runtimes/Databricks SQL) makes bad casts **error**. Use `try_cast` deliberately.
- `TIMESTAMP` vs `TIMESTAMP_NTZ`: pick one convention; session time zone affects display and parsing.
- Schema evolution with `mergeSchema` can silently add columns. Pair it with contract tests.
- `VACUUM` removes old files and limits time travel; align retention with your recovery needs.
- Photon and liquid clustering help heavy dedup/MERGE jobs.
