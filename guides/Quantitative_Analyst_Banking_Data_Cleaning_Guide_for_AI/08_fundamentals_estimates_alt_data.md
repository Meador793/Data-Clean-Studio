# 08 — Fundamentals, Estimates & Alternative Data

## Fundamentals
| Issue | Handling |
|---|---|
| **Restatements** | Keep the originally reported values (point-in-time database, e.g., Compustat Snapshot/PIT products) for backtests; use restated values only for "true economics" research |
| Reporting lag | Use the actual filing/announcement date; if unknown, a conservative lag (e.g., 90 days after quarter end for 10-Q, longer for 10-K) |
| Fiscal year misalignment | Align on the fiscal period end and report date; TTM computation from the last four quarters available at the time |
| Units/scale | Vendor units (thousands vs millions); currency of reporting vs trading |
| Missing line items | Many are structurally N/A (banks have no "COGS"); don't impute with zeros; use sector-specific definitions |
| Negative denominators | P/E with negative earnings → use E/P (continuous) instead of P/E |
| XBRL extraction (EDGAR) | Custom tags, sign errors, duplicate facts for different contexts/dimensions. Filter to the primary context; validate against statements |

## Estimates (consensus)
- Use estimates available as of the date; exclude stale estimates (not updated in N days).
- Analyst/broker ID changes and broker mergers create duplicates. Dedup by the estimate record ID.

## Alternative data
| Issue | Handling |
|---|---|
| Panel composition drift (card panels, app panels) | Normalize by active panel size; detect structural breaks at panel changes |
| Backfilled history | Use the vendor's live start date for backtests |
| Entity mapping (merchant → ticker) | Point-in-time mapping (brands get sold); measure mapping coverage |
| Seasonality and calendar effects | Same-store, YoY, calendar-adjusted comparisons |
| Text/sentiment | Dedup syndicated news (same story, many outlets); timestamp at first publication |
| Web scraped data | Site redesigns cause breaks; monitor schema/volume |
