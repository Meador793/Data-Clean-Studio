# 02 — Identifiers, Share Classes & Tickers

## Identifier rules
| ID | Use | Caution |
|---|---|---|
| Ticker | Human-friendly | Reused, changed, exchange-specific; mutual fund tickers are 5 letters ending in X |
| CUSIP (US/Canada) | Custodian matching | Changes after some corporate actions; licensed (CUSIP Global Services) |
| ISIN | International | Contains CUSIP for US securities |
| FIGI | Open identifier | Different levels (listing vs share class) |
| Bloomberg ticker + yellow key | Bloomberg queries | Exchange code matters (`US` composite vs `UN`, `UW`) |
| Morningstar SecId / FundId | Morningstar data | FundId = fund (all share classes); SecId = specific share class |

**Rule:** the security master keys on a stable ID (CUSIP/ISIN/FIGI + share class) and stores tickers as attributes with effective dates.

## Share-class mapping
- One fund (portfolio) → many share classes (A, C, I, R6, Admiral, Investor, etc.) with different expense ratios, loads, minimums, and histories.
- Client holds class C, but the research pulled class I: performance overstated by the fee difference. **Always match the share class the client holds or would buy.**
- When recommending a share-class change, compare the **same fund** across classes (fees, loads, minimums, tax consequences of conversion/exchange).
- Duplicate check: in a fund screen, collapse to the fund level (FundId) to avoid ranking the same fund five times.

## Mapping messy client/custodian descriptions
Custodian descriptions like "VANGUARD 500 INDEX ADM" → match by CUSIP first; if only a description exists, fuzzy match + LLM suggestion → advisor/ops verification. Never assume the share class from a name.
