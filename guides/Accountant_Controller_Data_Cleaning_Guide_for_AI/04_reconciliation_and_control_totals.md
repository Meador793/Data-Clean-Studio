# 04 — Reconciliation & Control Totals

Cleaning an accounting dataset is complete only when it **reconciles**.

## Mandatory ties
| Cleaned dataset | Must tie to |
|---|---|
| GL detail extract | Trial balance by account/period/entity |
| AP aging | AP control account in GL |
| AR aging | AR control account |
| Fixed asset register | FA cost and accumulated depreciation accounts; roll-forward |
| Payroll analysis | Payroll register totals and payroll expense/liability accounts |
| Bank activity | Bank statement ending balance via bank rec |
| Revenue analysis | Revenue accounts + subledger/billing system |
| Intercompany | Counterparty balances net to zero after elimination |

## Roll-forward check (balance accounts)
`Opening balance + additions − reductions ± adjustments = Closing balance`. Any cleaned activity dataset must reproduce the roll-forward.

## Bank reconciliation data cleaning
| Item | Handling |
|---|---|
| Deposits in transit / outstanding checks | Timing differences: list with dates; age them |
| Bank fees/interest not in books | Propose JEs |
| Batched deposits (one bank line, many receipts) | Many-to-one matching on date + total |
| Netted settlements (card processors: sales − fees − refunds) | Gross-up using processor reports |
| Description noise | Normalize references (check #, ACH trace, wire ref) for matching; LLM extraction for messy descriptions → proposal only |

## Matching approach (bank ↔ book, invoice ↔ payment)
1. Exact: reference ID + amount.
2. Amount + date window (±3 business days).
3. Many-to-one / one-to-many: subset-sum search on a constrained window (cap combinations).
4. Fuzzy description similarity as a tiebreaker.
5. Unmatched → exception list with aging.

## Tolerances
- Rounding tolerance per policy (e.g., ±$1 or ±0.01 per line for FX conversions).
- Above tolerance → unreconciled item **listed**, never plugged.

## Three-way match (AP)
PO ↔ receipt ↔ invoice: quantity and price within tolerance. Mismatches are exceptions, not data to "clean".
