# Accountant / Controller — Data Cleaning Guide for AI

> **Purpose:** Let an AI agent clean and prepare accounting data (general ledger, subledgers, bank, AP/AR, payroll, fixed assets, expense data) **without breaking the books, the audit trail, or internal controls**.

## The fundamental difference from data science
In analytics, cleaning *changes the dataset*. In accounting, **the books of record are never "cleaned" directly.** Errors in posted transactions are corrected by **adjusting/correcting journal entries** with documentation and approval. AI cleaning in accounting means:
1. Cleaning **extracts and working copies** for analysis, reconciliation, and reporting.
2. **Detecting and routing exceptions** (duplicates, misclassifications, missing data) to humans.
3. **Proposing** corrections (draft JEs, master data fixes), never posting them autonomously.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | Controls-first guardrails (SOX/ICFR, segregation of duties, audit trail) |
| `01_accounting_data_landscape.md` | Data sources, grain, and the trust hierarchy |
| `02_missing_values_in_financial_data.md` | Why financial values are almost never imputed; what to do instead |
| `03_duplicates_invoices_payments_entries.md` | Duplicate payments, invoices, JEs, bank lines, and legitimate repeats |
| `04_reconciliation_and_control_totals.md` | Cleaning must tie out: recs, roll-forwards, control totals |
| `05_anomalies_and_fraud_indicators.md` | JE testing, Benford, outliers that matter to auditors |
| `06_consistency_coa_signs_fx_periods.md` | Chart of accounts mapping, sign conventions, FX, rounding, cutoff, intercompany |
| `07_master_data_vendor_customer.md` | Vendor/customer master dedup and hygiene |
| `08_month_end_close_cleaning_checklist.md` | Close-calendar cleaning runbook |
| `templates/` | Exception log, reconciliation, proposed adjusting entry, cleaning memo |

## Core principles
- **Completeness and accuracy over convenience:** every dollar is accounted for; rows are never dropped without tracing them.
- **Materiality guides effort,** not whether something is recorded. Even immaterial items get logged.
- **Ties or it didn't happen:** every cleaned dataset reconciles to the trial balance / subledger / bank.
