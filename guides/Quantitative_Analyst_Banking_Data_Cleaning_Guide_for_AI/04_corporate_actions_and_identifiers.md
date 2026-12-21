# 04 — Corporate Actions & Identifiers

## Adjustment types
| Action | Price adjustment | Volume adjustment | Return treatment |
|---|---|---|---|
| Stock split n:1 | Divide historical prices by n | Multiply historical volume by n | No return impact |
| Reverse split 1:n | Multiply historical prices by n | Divide volume | No return impact |
| Cash dividend D (ex-date) | Factor (P_prev_close − D)/P_prev_close for total-return series | — | Total return = price return + dividend |
| Special dividend | Same as cash (often large) | — | Watch for missing specials → fake −X% returns |
| Stock dividend | Like a split | Like a split | — |
| Spin-off | Parent price drops by spun-off value; adjustment factor from the distribution ratio and when-issued/first-day prices | — | Parent holder receives child shares; track both |
| Rights issue | Theoretical ex-rights price adjustment | — | — |
| Merger (cash) | Delisting; final return includes the cash consideration | — | Delisting return |
| Merger (stock) | Delisting; holder receives acquirer shares | — | Convert to acquirer position |
| Ticker/name change | None | None | Identifier mapping only |

## Validation of adjustment factors
- **Return check:** compute returns from adjusted prices around each event; |return| beyond a threshold on an ex-date → missing/incorrect adjustment.
- **Unexplained jumps:** an overnight move near ±50% / ±66% / ±75% / ×2 / ×3 with no news → likely an unapplied split.
- **Vendor comparison:** compare cumulative adjustment factors across two vendors.
- Dividend currency and withholding taxes (net vs gross total return indices).

## Identifier hygiene
- Map tickers to permanent IDs **by date** (the ticker "META" had a different meaning before 2022; tickers get recycled after delistings).
- Multiple share classes (GOOG/GOOGL; BRK.A/BRK.B) are distinct securities of the same company; dedup at the company level only for company-level analysis.
- Dual listings/ADRs: different currency, hours, and ratios. Don't treat as duplicates in price data, but dedupe at the company level for exposure.
