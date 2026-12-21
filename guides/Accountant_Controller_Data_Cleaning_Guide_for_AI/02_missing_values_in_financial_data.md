# 02 — Missing Values in Financial Data

## The rule
**Statistical imputation of recorded financial amounts is not acceptable.** Data-science methods (mean, KNN, MICE) invent numbers, and invented numbers in books or financial reports are misstatements. The right responses are: **source it, classify it, estimate it under policy, or disclose it.**

## Decision tree
```
Missing value in financial data
│
├─ Is it actually ZERO? (no activity, no balance)
│     Evidence: source system shows no transactions; account had no activity
│     → record as 0 ONLY with evidence; note the source
│
├─ Is it a FORMATTING/EXTRACT artifact? (blank because of report layout, merged cells,
│   suppressed zero-display, page break)
│     → fix the extract (fill-down labels, re-export with zeros shown); re-tie totals
│
├─ Is it a REFERENCE/DIMENSION field? (cost center, department, project, GL account,
│   vendor ID, tax code)
│     → DERIVE from authoritative source if deterministic (PO → cost center; vendor
│       master → default GL); otherwise route to "Unassigned/Suspense" bucket +
│       exception list for preparer. Never guess the account by "most common".
│       An AI-suggested coding is a PROPOSAL with evidence, reviewed before posting.
│
├─ Is it an AMOUNT that should exist but isn't recorded yet? (unbilled services,
│   received-not-invoiced goods, unpaid utilities)
│     → This is an ACCRUAL question. Preparer estimates under policy (PO value,
│       contract rate, run-rate with documented basis). Agent may draft the estimate
│       + support; human approves; it's posted as an accrual and reversed next period.
│
├─ Is it a MISSING FX RATE?
│     → Pull from the designated rate source/table for that date and rate type
│       (spot, month-end, average). Never use "nearest date" silently; follow policy
│       (e.g., last available business day) and log it.
│
├─ Is it MISSING SUPPORT (receipt, invoice image, approval)?
│     → Not a data fix. Exception for compliance follow-up; may block reimbursement.
│
└─ Is it a missing value in ANALYSIS data (budget vs actual model, forecast driver)?
      → Here, analytical techniques are allowed, but outputs are labeled as
        ESTIMATES/FORECASTS, never mixed with actuals.
```

## Zero vs NULL vs blank
| Display | Meaning | Treatment |
|---|---|---|
| `0.00` | Recorded zero | Keep |
| blank in report | Often "no activity" or suppressed zero | Confirm via detail; re-export |
| `NULL` in table | Unknown or not applicable | Classify per tree |
| `-` in Excel | Accounting format for zero | Convert to 0 |

## Forecasting/FP&A exception
In budgets, forecasts, and analytical models, filling gaps (run-rate, seasonality-adjusted prior year, driver-based estimates) is normal. Keep them in **separate forecast versions/scenarios** with the method documented.
