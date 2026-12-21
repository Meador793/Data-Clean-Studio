# 08 — Month-End Close: Data Cleaning Checklist

| Day | Task | Agent role |
|---|---|---|
| BD-3 to BD0 | Pre-close: vendor master review, open PO review, accrual inputs gathered | Run dup-vendor, missing-tax-ID, stale-PO reports |
| BD0 | Subledger cutoff | Flag transactions dated in the period but not posted; flag next-period-dated postings |
| BD1 | AP: duplicate invoice scan; GRNI (goods received not invoiced) review | Tiered duplicate detection; GRNI aging; draft accruals |
| BD1 | Bank feeds loaded | Auto-match; exceptions list; draft fee/interest JEs |
| BD2 | AR: cash application, unapplied cash | Match remittances (LLM extraction from remittance emails as proposals) |
| BD2 | Payroll accruals | Compute from the register with working-day proration; draft JE |
| BD3 | Intercompany matching | Match/difference report |
| BD3 | FX revaluation | Verify rate table completeness for all currency pairs and dates |
| BD3–4 | Reconciliations | Prepare rec workpapers with ties and aged reconciling items |
| BD4 | JE testing / analytics | Risk-scored JE list; flux analysis (vs prior month, prior year, budget) with thresholds |
| BD5 | Flux explanations | Draft variance commentary from detail drivers; preparer edits |
| Post-close | Lock period | Flag any post-close entries for review |

## Flux analysis data prep
- Same CoA mapping version across periods.
- Exclude or separately show one-time/reclass entries.
- Thresholds: e.g., |Δ| > $X **and** > Y%, per policy.
