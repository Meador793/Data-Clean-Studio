# 06 — Client Portfolio & Custodian Data

## Duplicates and double counting
| Situation | Real duplicate? | Handling |
|---|---|---|
| Same account fed by two data sources (custodian direct + aggregator) | Yes | Choose the source of record per account; suppress the other |
| Held-away account aggregated (e.g., 401(k) via aggregator) and also manually entered | Yes | Dedup by account number (masked) + institution; keep one |
| Same security in multiple accounts of a household | No | Aggregate at the household level for allocation; keep account-level for tax/location |
| Same security under different CUSIPs after a corporate action | Transitional | Map old → new CUSIP; ensure the old position closes |
| Pending trade + settled trade | Timing | Use trade-date vs settle-date accounting consistently |
| Duplicate transactions in feeds (re-sent files) | Yes | Dedup by custodian transaction ID; if absent, by (account, date, type, security, qty, amount) with review |
| Dividend reinvestment shown as dividend + buy | No | Two legitimate transactions |

## Cost basis
- Sources: custodian (covered securities, IRS rules on basis reporting), prior custodian transfer statements, client records.
- "Uncovered/noncovered" or missing basis → flag; request documentation; exclude from tax-loss harvesting automation until resolved.
- Lot relief method (FIFO, specific ID, average cost for funds) must match the account's election.
- Wash-sale adjustments: across all of the client's accounts (including spouse/IRA per IRS rules). Data must be aggregated to detect them.
- Gifted/inherited assets: special basis rules (carryover vs stepped-up). Document the source.

## Position reconciliation (daily/monthly)
`prior positions + trades ± corporate actions ± transfers = current positions` (shares), and market value = shares × price as of the same timestamp. Breaks → exception queue.

## Cash
Sweep vehicles, money market funds, pending cash, and margin balances. Classify consistently (cash vs fixed income) in allocation reports.

## Alternative/illiquid holdings
Private funds, real estate, annuities: valuations are lagged and estimated. Show the valuation date and source; don't mix them into daily performance without disclosure.
