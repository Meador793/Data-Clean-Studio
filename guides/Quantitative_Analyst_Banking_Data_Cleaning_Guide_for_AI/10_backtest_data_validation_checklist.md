# 10 — Backtest / Production Data Validation Checklist

## Universe & identifiers
- [ ] Point-in-time universe (constituents as of each date) including delisted names
- [ ] Delisting returns included
- [ ] Permanent IDs; ticker changes mapped by date
- [ ] Share classes / ADRs handled intentionally

## Prices & returns
- [ ] Adjusted for splits/dividends correctly (event return checks pass)
- [ ] Unadjusted prices used for level-based filters
- [ ] Bad ticks filtered; real extremes kept (log of removed points)
- [ ] Staleness flags; illiquid names filtered or handled
- [ ] Holidays/halts not filled as tradable

## Time & leakage
- [ ] All joins as-of knowledge time
- [ ] No backfill / centered windows / full-sample normalization
- [ ] Reporting lags applied to fundamentals; point-in-time (unrestated) values
- [ ] Execution assumes a realistic fill time after signal time

## Robustness
- [ ] Results with/without each cleaning rule (sensitivity table)
- [ ] Cleaning rules fixed before strategy evaluation; trial count recorded
- [ ] Out-of-sample/hold-out period untouched during development
- [ ] Vendor cross-check on a sample (prices, corporate actions)

## Production parity
- [ ] Same cleaning code for research and production
- [ ] Live data arrives with the same timing assumptions used in the backtest
- [ ] Monitoring: missing symbols, stale prices, adjustment-factor changes, vendor revisions
