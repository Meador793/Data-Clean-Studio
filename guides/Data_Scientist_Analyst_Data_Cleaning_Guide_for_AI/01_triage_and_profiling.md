# 01 — Triage & Profiling

Run this before touching anything. The goal is a **map of problems ranked by impact on the analysis**.

## 1. Structural profile
| Check | How (pandas / SQL) | Red flag |
|---|---|---|
| Shape | `df.shape` / `COUNT(*)` | Row count ≠ source system count |
| Grain | `df.groupby(key).size().max()` | Key not unique when it should be |
| Dtypes | `df.dtypes` | Numbers or dates stored as `object`/text |
| Memory/encoding | `df.info()`, check for `�` | Mojibake (`Ã©` instead of `é`) |
| Column names | lowercase, snake_case, unique | Duplicated or trailing-space headers |
| Schema vs contract | compare to data dictionary | Missing or extra columns |

## 2. Column-level profile (every column)
```python
def profile(df):
    out = []
    for c in df.columns:
        s = df[c]
        out.append({
            "col": c, "dtype": str(s.dtype),
            "null_pct": s.isna().mean()*100,
            "n_unique": s.nunique(dropna=True),
            "unique_ratio": s.nunique()/max(len(s),1),
            "top_values": s.value_counts(dropna=False).head(5).to_dict(),
            "min": s.min() if s.dtype.kind in "iufM" else None,
            "max": s.max() if s.dtype.kind in "iufM" else None,
            "n_blank_str": (s.astype(str).str.strip()=="").sum() if s.dtype==object else 0,
        })
    return pd.DataFrame(out)
```
SQL equivalent per column:
```sql
SELECT
  COUNT(*)                                   AS n,
  COUNT(*) - COUNT(col)                      AS n_null,
  COUNT(DISTINCT col)                        AS n_distinct,
  SUM(CASE WHEN TRIM(col::text) = '' THEN 1 ELSE 0 END) AS n_blank,
  MIN(col), MAX(col)
FROM t;
```
Tools that automate this: `ydata-profiling`, `sweetviz`, `skimpy`, `dataprep`, Great Expectations' profiler, dbt `dbt_profiler`.

## 3. Relationship profile
- **Missingness co-occurrence:** `df.isna().corr()` or `missingno.heatmap(df)`. Columns that go missing together usually share a cause (one form section, one source system).
- **Missingness vs other variables:** compare distributions of X for rows where Y is null vs not null. Different means a non-MCAR mechanism.
- **Referential integrity:** orphan foreign keys (`LEFT JOIN ... WHERE parent.id IS NULL`).
- **Cross-field logic:** `end_date >= start_date`, `age` consistent with `birth_date`, `total = sum(line_items)`.

## 4. Severity triage matrix
Score each issue: **Impact on analysis (1–3) × Prevalence (1–3) × Difficulty to fix (inverse, 1–3)**.

| Issue type | Usually severe when… |
|---|---|
| Missing values | In target, key features, or join keys; or MNAR |
| Duplicates | Unit of analysis is the entity; metric is a count/sum |
| Outliers | Using means/OLS/k-means; small samples |
| Type/format errors | Silent coercion to NaN, which creates fake missingness |
| Inconsistent categories | Group-by reporting; one-hot features |
| Time zone errors | Daily aggregation, event sequencing, leakage |

## 5. Triage output (hand to the user before cleaning)
```
DATASET: <name>   ROWS: <n>   GRAIN: <declared> (verified: Y/N)
TOP ISSUES (ranked):
 1. <col> 32% null — appears MAR on <driver>; affects target model
 2. 4.1% duplicate customer_ids — 3 sub-types found
 3. revenue stored as text with '$' and ',' — 212 unparseable
ASSUMPTIONS NEEDED: <list>
PROPOSED ORDER: <steps>
```
