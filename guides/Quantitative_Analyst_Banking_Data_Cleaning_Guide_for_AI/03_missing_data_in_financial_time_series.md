# 03 — Missing Data in Financial Time Series

## Decision tree
```
Gap in an instrument's time series at time t
│
├─ Was the market CLOSED? (holiday, weekend, early close, exchange outage)
│     → Not missing. Exclude the date for that instrument's calendar.
│       When aligning cross-market panels, decide per use:
│       returns over the gap accrue to the next open; do NOT insert 0% returns for
│       closed days in volatility estimates.
│
├─ Was the instrument HALTED / SUSPENDED?
│     → Not tradable. Mark `is_halted`; do NOT forward-fill as if tradable (backtests
│       would trade at a stale price). Return over the halt accrues at resumption.
│
├─ Did it simply NOT TRADE? (illiquid, no prints)
│     → Price: use the last trade only as "last available" with `staleness`; prefer the
│       bid/ask midpoint if quotes exist; evaluated prices for bonds (flag as model).
│       Returns: 0% return days from fills distort vol/beta → handle with nonsynchronous
│       methods or a liquidity filter. Volume = 0 (true zero), not missing.
│
├─ Is it a FEED/VENDOR GAP? (data existed but wasn't delivered)
│     → Backfill from a secondary vendor (reconciled) or the primary vendor's
│       re-delivery, using values that WERE available at the time for point-in-time
│       backtests (record knowledge_time). Otherwise leave missing + flag.
│
├─ Is the instrument NOT YET LISTED or already DELISTED?
│     → Not missing; outside life. Include the delisting return in the final period.
│
└─ Fundamental / slow data missing for a firm-period?
      → Carry forward the last REPORTED value until the next report (that's what was
        known), with a max staleness (e.g., 12–18 months for annual). Beyond that → NaN.
        For cross-sectional factor models: impute with the industry/sector median of
        that date (cross-sectional, same-date only), flag, or exclude from that factor's
        exposure (set to neutral 0 after standardization) per model design.
```

## Forward-fill policy
| Data | Max ffill | Flag |
|---|---|---|
| Daily equity close (liquid) | 0–1 days (anything more is a gap/halt to investigate) | `staleness_days` |
| Illiquid equities / small caps | Up to N days with a liquidity flag; exclude from return-based estimates if stale | |
| Bonds (evaluated) | Per pricing policy | `price_source = evaluated` |
| FX/rates on local holidays | Fill for valuation per policy, exclude for vol estimation | |
| Fundamentals | Until next report or max staleness | `months_since_report` |
| Macro releases | Until next release (vintage-aware) | `release_vintage` |

## Imputing for model estimation
| Problem | Approach |
|---|---|
| Covariance matrix with missing returns | Pairwise estimation → not PSD → nearest PSD (Higham), or EM for multivariate normal, or factor models; plus shrinkage (Ledoit–Wolf) |
| Factor exposures missing | Cross-sectional same-date median/regression imputation within industry; neutral exposure |
| Panel ML features | Native NaN in GBMs + indicators; train-window-fit imputers only |
| Short history (IPO) | Require minimum history; or proxy (industry/peer-based) with a flag |
Never impute **returns** that will be counted as realized P&L in backtests.
