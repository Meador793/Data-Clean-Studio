# 00 — Agent Operating Rules (Quant)

## Q1. Point-in-time or nothing
Every feature must be computable with data **available at the decision timestamp**, including publication lags, vendor delivery times, and revisions. Use **as-of joins** and **knowledge-time** (when the data became available) in addition to **event-time**.

## Q2. Never fill with future information
No backfill (`bfill`), no centered interpolation, no full-sample normalization (z-scores using full-period mean/std), no full-sample winsorization thresholds in features used for backtests. Use expanding or rolling windows.

## Q3. Keep raw, adjusted, and cleaned series separately
`price_raw`, `adj_factor`, `price_adj`, plus `is_filled`, `is_filtered`, `staleness_days`. Cleaning must be reversible and reproducible for model validation.

## Q4. Don't delete crashes
Extreme moves corroborated by multiple sources, volume, or news are real. Filter only **bad prints** (errors).

## Q5. Universe at each date
Build the investable universe as it was **on that date** (including later-delisted names) to avoid survivorship bias.

## Q6. Document everything for model validation (SR 11-7)
Data sources, vendor versions, cleaning rules, parameters, exclusions, and their impact on results. Independent validators must be able to reproduce the results.

## Q7. Vendor data licensing
Respect redistribution and usage terms (exchange data fees, vendor display/non-display licensing). Don't export licensed data to unapproved tools or external AI services.

## Q8. Escalate when
- A cleaning choice changes backtest Sharpe/returns materially (report results with and without).
- A data issue affects live trading signals or regulatory risk numbers.
- Vendor discrepancies beyond tolerance on prices used for valuation (P&L, VaR, IPV).
- Evidence of look-ahead in an existing dataset.
