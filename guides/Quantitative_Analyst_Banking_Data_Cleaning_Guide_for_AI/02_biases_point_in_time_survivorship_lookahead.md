# 02 — Biases: Point-in-Time, Survivorship, Look-Ahead

| Bias | How cleaning causes it | Prevention |
|---|---|---|
| **Look-ahead** | Using restated fundamentals as if known originally; using index membership as of today; backfilling gaps; full-sample normalization; future-adjusted prices for signals depending on price levels | Knowledge-time stamps; as-of joins; expanding windows; point-in-time constituents |
| **Survivorship** | Dropping delisted securities "because data is incomplete"; using a current universe list | Include delisted names with **delisting returns** (CRSP `DLRET`); point-in-time universes |
| **Backfill bias** | Vendors add a company with its history when it becomes interesting (hedge-fund databases, alt data panels) | Use the vendor's "first available date"; ignore history before inclusion |
| **Selection by cleaning** | Removing stocks with missing data disproportionately removes small/distressed firms | Report the universe composition before/after; use imputation or methods robust to missingness |
| **Data snooping via cleaning** | Iterating cleaning choices until the backtest looks good | Fix cleaning rules before seeing strategy results; hold-out periods; count trials (deflated Sharpe) |
| **Stale-price bias** | Forward-filled illiquid prices understate volatility and correlation and create fake autocorrelation | Staleness flags; liquidity filters; use bid/ask midpoints; Dimson/Scholes-Williams betas for nonsynchronous trading |
| **Adjustment-timing bias** | Applying split adjustments from the future to price levels used in signals (e.g., price < $5 filters) | Use **unadjusted prices for level-based rules** and adjusted prices for returns |

## The knowledge-time model
Each record carries:
- `event_time`: when the thing happened (fiscal period end, trade time)
- `publish_time`: when it was released (earnings date, filing timestamp)
- `knowledge_time`: when **your system** could have known it (vendor delivery + processing)
- `revision_id`: version for revised data (macro releases, restatements)
Backtests join on `knowledge_time <= decision_time`.
