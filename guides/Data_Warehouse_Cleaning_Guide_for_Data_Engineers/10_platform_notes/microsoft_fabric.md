# Microsoft Fabric (Lakehouse + Warehouse)

**Architecture note:** Fabric has a **Lakehouse** (Delta tables, Spark notebooks, SQL analytics endpoint, read-only via T-SQL) and a **Warehouse** (T-SQL DML). OneLake stores both as Delta. Choose where cleaning runs:
- Heavy/complex cleaning (fuzzy matching, Unicode normalization, Python libraries, AI functions) → **Spark notebooks** in the Lakehouse.
- Relational transforms with T-SQL skills → **Warehouse** (or dbt with the Fabric adapter).
- Low-code → **Dataflows Gen2** (Power Query), but version-control and test those as carefully as code.

**Gotchas**
- T-SQL has **no `QUALIFY`**. Use a CTE with `ROW_NUMBER()`.
- PRIMARY KEY / UNIQUE in the Warehouse must be declared `NOT ENFORCED`. Test uniqueness.
- Some T-SQL features differ from SQL Server/Synapse (e.g., certain data types, MERGE, identity columns, regex functions depending on release). Verify against current Fabric docs.
- The Lakehouse SQL analytics endpoint is read-only: you can't run DML there; write via Spark or the Warehouse.
- Time zone names in `AT TIME ZONE` use Windows zone IDs ("Eastern Standard Time").
- Governance via Microsoft Purview (sensitivity labels, lineage); keep labels when writing cleaned copies.
- Use Delta `OPTIMIZE`/V-Order for cleaned tables consumed by Power BI Direct Lake.
