# Cleaning Log — <dataset> — <date> — <author/agent>

| # | Step | Column(s) | Issue found | Cause class | Rule / method | Rationale (tie to analysis) | Rows affected | Before stats | After stats | Reversible? | Flag column created | Approver |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Disguised nulls | age | 412 values = -999 | System sentinel | -999 → NULL | Data dictionary says -999 = not recorded | 412 (1.2%) | min -999 | min 18 | Y | age_was_sentinel | — |
| 2 | Dedup | customer_id | 1,204 key dups | D2 reload | ROW_NUMBER latest _loaded_at | Identical payloads | 1,204 | 35,880 rows | 34,676 | Y (raw kept) | — | — |
| 3 | Impute | income | 22% null, MAR on age/region | Unknown | IterativeImputer(BayesianRidge), fit train | Linear model; indicator kept | 7,628 | mean 61.2k | mean 59.8k | Y | income_was_missing | J.D. |

## Assumptions
- …
## Open questions
- …
## Sensitivity results
| Result | Complete-case | Chosen method | Alternative |
|---|---|---|---|
