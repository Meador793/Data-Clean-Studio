# 01 — Accounting Data Landscape

## Trust hierarchy (what reconciles to what)
```
External evidence (bank statements, vendor statements, contracts, invoices)
        ▲ reconciles to
Subledgers (AP, AR, fixed assets, inventory, payroll, revenue subledger)
        ▲ reconciles to
General ledger detail (journal entry lines)
        ▲ sums to
Trial balance  →  Financial statements
```
Cleaning at any level must preserve the ties to the level above and below.

## Common sources & their grain
| Source | Grain | Typical mess |
|---|---|---|
| GL detail / JE lines | One line per account per entry | Free-text descriptions, mixed sign conventions, manual entries, reversing entries |
| Trial balance | Account × period × entity | Different CoA versions across entities |
| AP invoices | Invoice header + lines | Duplicate invoices, inconsistent invoice-number formats, missing PO, wrong vendor |
| AP payments | Payment × invoice applied | Partial payments, voids/reissues, duplicate payments |
| AR invoices/receipts | Invoice, receipt, application | Unapplied cash, short pays, credit memos |
| Bank statements (BAI2, CAMT.053, CSV) | Statement line | Batched deposits, fees netted, inconsistent descriptions |
| Expense reports (card feeds) | Transaction line | Split transactions, personal charges, missing receipts |
| Payroll register | Employee × pay period × earning/deduction code | Retro pay, off-cycle checks, reversals |
| Fixed asset register | Asset | Missing in-service dates, disposals not recorded |
| ERP exports (NetSuite, SAP, Oracle, Dynamics, QuickBooks, Sage, Workday) | Varies | Report-format exports with subtotals, page headers, merged cells |

## Report-export cleaning (Excel/CSV from ERP)
- Remove **report artifacts**, not data: page headers, repeated column headers, subtotal/total rows, blank spacer rows. Then **recompute** subtotals and confirm they equal the removed ones.
- Unmerge cells and fill-down hierarchical labels (account group → account) to make the report **tidy**.
- Parentheses negatives `(1,234.56)` → −1234.56; `CR`/`DR` suffixes → signed amounts by policy.
- Preserve full precision; Excel display rounding is not the stored value.
