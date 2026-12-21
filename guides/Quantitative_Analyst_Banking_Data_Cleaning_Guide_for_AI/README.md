# Quantitative Analyst (Banking / Markets) — Data Cleaning Guide for AI

> **Purpose:** Guide an AI agent cleaning market, reference, fundamental, alternative, and risk data for **quant research, trading models, pricing, and risk** without introducing the biases that make backtests lie and risk numbers wrong.

## What's different in quant finance
1. **Time is everything:** every value must be known **as of** a timestamp. Most quant data "cleaning bugs" are look-ahead leaks.
2. **Fat tails are real:** extreme returns are often the most important observations. Outlier removal must separate **bad ticks** from **real crashes**.
3. **Identifiers change:** tickers are reused, companies merge, and share classes split. Clean on permanent IDs.
4. **Corporate actions** change price series mechanically. Mishandling them creates fake returns.
5. **Regulation and model risk:** SR 11-7 (model risk management), BCBS 239 (risk data aggregation), FRTB (risk factor eligibility, real-price observations), and MiFID II / CAT reporting impose data standards.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | No look-ahead, point-in-time discipline, raw retention, model-risk evidence |
| `01_market_data_landscape.md` | Data types, grains, identifiers, vendors |
| `02_biases_point_in_time_survivorship_lookahead.md` | The biases that cleaning can introduce or remove |
| `03_missing_data_in_financial_time_series.md` | **Decision tree** for gaps: holiday, halt, illiquidity, feed gap |
| `04_corporate_actions_and_identifiers.md` | Splits, dividends, spin-offs, mergers, ticker changes, adjustment factors |
| `05_bad_ticks_outliers_fat_tails.md` | Tick filters, robust z-scores, winsorizing factors cross-sectionally |
| `06_duplicates_trades_quotes_corrections.md` | Trade corrections/cancels, multi-venue duplicates, vendor overlaps |
| `07_time_alignment_calendars_timezones.md` | Asynchronous markets, calendars, as-of joins, DST |
| `08_fundamentals_estimates_alt_data.md` | Restatements, reporting lags, filing dates, alt data quirks |
| `09_risk_data_curves_surfaces_covariance.md` | Curves, vol surfaces, covariance with missing data, risk-factor proxies |
| `10_backtest_data_validation_checklist.md` | Pre-backtest and pre-production validation |
| `templates/` | Data issue log, vendor reconciliation, research dataset spec |
