# 04 — Outliers: Promotions, Bulk Orders, Lead Times

## Demand spikes: classify first
| Cause | Keep for forecasting? | Treatment |
|---|---|---|
| Promotion / price drop | Yes, as explained demand | Promo features (depth, type, channel); separate baseline vs lift |
| Holiday / seasonal event (Black Friday, Prime Day) | Yes | Event regressors; year-over-year alignment by event, not calendar date |
| B2B / bulk one-off order | Usually no for baseline retail demand | Separate stream or cap with a flag; forecast B2B separately |
| Viral/social spike | Keep, flag | Event flag; may not recur |
| Data error (qty 1000 instead of 1, UoM case vs each) | No | Correct with evidence (UoM table) or exclude |
| Fraud / bots | No (if cancelled) | Exclude from demand |
| Competitor stockout | Keep, flag | Exogenous event |
| Stockout recovery (backorder fill) | Shift, don't double count | Attribute to the original demand date if backorders |

**Don't winsorize demand blindly.** Capping last year's Black Friday removes the most important pattern for this year's plan. Model explained spikes; cap only unexplained errors.

## Lead time outliers
- Compute lead time = receipt date − PO date (or ship date for transit). Exclude cancelled lines.
- Long tails are real (port congestion). Use **percentiles** (P50/P90/P95) for safety stock rather than means.
- Separate by supplier, lane, mode (ocean/air/truck), and season.
- Negative lead times = data errors (receipt before PO: PO created retroactively) → exclude + flag the process issue.
- Open POs are right-censored: include them with survival methods for supplier reliability metrics.

## Delivery performance outliers
- Delivery before ship date → time zone or scan error.
- Transit time 0 → same-day delivery (real) or a missing first scan.
- Very long transit → lost/returned to sender. Classify via the exception scans.

## Pricing and cost outliers
- Price = 0 → free item, bundle component, or error: check the order type.
- Unit cost jumps ×12/×24 → pack-size errors in ERP.
