# 06 — Lineage, Metadata & Audit Evidence

## Required metadata for every cleaned dataset (in the catalog)
- Source datasets + versions/snapshots
- Cleaning rules applied (IDs + versions), code commit
- Who/what ran it (human or agent identity, model version)
- Row counts in/out/quarantined; DQ scores before/after
- Imputation/merge/outlier flags present and their meaning
- Known limitations and open issues
- Owner, steward, classification, retention

## Lineage
- Column-level lineage where tools allow (Unity Catalog, Purview, Dataplex, OpenLineage/Marquez, dbt docs).
- Lineage must show **cleaning transforms as distinct steps**, so consumers can see that a column was imputed or standardized.

## Audit evidence (what auditors/regulators ask for)
| Question | Evidence |
|---|---|
| Was the rule approved? | Change request with approval |
| Did it run as designed? | Run logs + test results |
| What changed? | Before/after counts, sample diffs, crosswalks |
| Could it be reversed? | Raw retention + reproducible code |
| Who had access? | Access logs, service identity scopes |
| Did AI make decisions? | Agent logs, model/prompt versions, human review records |

Retention of cleaning logs follows the longest retention of the data they describe (e.g., 7 years for financial records, or per policy).
