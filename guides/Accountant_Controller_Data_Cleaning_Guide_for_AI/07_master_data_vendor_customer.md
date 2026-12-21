# 07 — Master Data: Vendor & Customer

Bad master data is the root cause of most transactional mess (duplicate payments, misapplied cash, tax reporting errors).

## Vendor master hygiene checks
| Check | Rule |
|---|---|
| Duplicate vendors | Same tax ID (EIN/VAT), bank account, address, phone, or normalized name |
| Missing tax ID / W-9 | Required before payment (US 1099 reporting) |
| Bank detail changes | Require out-of-band verification + dual approval; log the old and new value |
| Inactive vendors | No activity in 12–18 months → block (not delete) |
| Employee-vendor overlap | Match vendor bank/address/tax ID against the employee master |
| One-time vendors | Limit use; monitor volume |
| Sanctions screening | Screen against OFAC/consolidated lists per policy |

## Merge (dedup) procedure
1. Identify clusters (fuzzy on normalized names + exact on tax ID/bank).
2. Choose the **surviving vendor** (most activity, correct tax info, active contracts).
3. **Don't merge records with open items** without moving those items under the AP process.
4. Block the non-survivors; keep a crosswalk for history and reporting.
5. Re-run duplicate payment detection across the merged cluster's history.

## Customer master
- Dedup bill-to/ship-to vs legal entity correctly (one legal customer, many sites).
- Credit limits and terms consistent across duplicates; take the most conservative pending review.
- Unapplied cash often traces to customer duplicates. Re-run cash application after merges.

## AI usage
LLM/embedding matching to propose merge clusters is useful. Merges and bank-detail changes are **human-approved** with dual control.
