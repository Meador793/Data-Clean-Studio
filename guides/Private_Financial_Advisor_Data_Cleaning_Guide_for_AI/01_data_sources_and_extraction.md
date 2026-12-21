# 01 — Data Sources & Extraction Pitfalls

## Bloomberg (Terminal / Excel add-in / API)
| Function | Use | Pitfalls |
|---|---|---|
| `BDP` (reference/current) | Snapshot fields (e.g., `PX_LAST`) | Value as of retrieval time. Record the timestamp; intraday vs close |
| `BDH` (historical) | Time series | **Fill options** (e.g., carrying the previous value forward) can hide missing/stale data. **Adjustment overrides** (`CshAdjNormal`, `CshAdjAbnormal`, `CapChg`) change whether prices are adjusted for dividends and splits: set them explicitly and record them. `Days` option (trading vs calendar days) changes alignment |
| `BDS` (bulk) | Lists (holdings, dividends history) | Bulk data may be truncated by default limits |
| Security syntax | `IBM US Equity`, `VFIAX US Equity`, `912828XX Govt` | Wrong yellow key or exchange code returns the wrong instrument or `#N/A Invalid Security` |
Excel exports: formulas recalc on open (values change!). **Paste values with a timestamp** before cleaning.

## Morningstar (Direct / Office / feeds)
| Item | Pitfall |
|---|---|
| Identifiers: SecId, FundId, ticker, CUSIP, ISIN | Ticker search may return the wrong share class or a foreign listing |
| **Extended performance** | Newer share classes may show history derived from an older share class, adjusted for fees. Know whether a figure is actual or extended (label in reports) |
| Calculation benchmarks & categories | Category changes over time; percentile ranks are relative to the category at that date |
| Portfolio (holdings) data | Holdings have their own **portfolio date**, often lagging by 1–3 months or more |
| Data export settings | Currency, return type (total/price/load-adjusted), annualization, and as-of date settings must be recorded |

## Custodians & portfolio systems
- Feeds (Schwab, Fidelity, Pershing, etc.) via portfolio accounting/reporting software (Orion, Black Diamond, Addepar, Tamarac, Envestnet, etc.).
- Daily position and transaction files; reconciliation exceptions; corporate action processing lags; pending trades.

## Extraction log (always record)
Source, function/screen, fields, parameters (currency, adjustment settings, fill settings), as-of date, retrieval timestamp, user, row count.
