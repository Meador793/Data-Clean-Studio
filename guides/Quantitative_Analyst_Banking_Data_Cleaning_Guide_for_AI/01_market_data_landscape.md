# 01 — Market Data Landscape

| Data | Grain | Sources (examples) | Typical mess |
|---|---|---|---|
| Tick/TAQ (trades & quotes) | Event, µs–ns timestamps | Exchange feeds, consolidated tape (SIP), NYSE TAQ, LSEG/Refinitiv Tick History | Out-of-sequence prints, corrections/cancels, odd lots, crossed/locked quotes, bad ticks |
| Bars (1-min, daily OHLCV) | Instrument × interval | Bloomberg, LSEG, FactSet, Polygon, exchanges | Missing bars (no trades), inconsistent OHLC (H < max(O,C)), vendor-specific close definitions |
| End-of-day prices | Instrument × date | CRSP, vendors | Official close vs last trade vs composite; stale prices for illiquid names |
| Reference/security master | Instrument | OpenFIGI, ISIN/CUSIP/SEDOL providers, vendor masters | Identifier changes, multiple listings, share classes |
| Corporate actions | Event | Vendors, exchange notices | Late announcements, revisions, complex events (spin-offs, rights) |
| Fundamentals | Company × fiscal period × report | Compustat, FactSet, LSEG, SEC EDGAR XBRL | Restatements, fiscal-year misalignment, unit scaling (thousands/millions) |
| Estimates | Analyst × company × period | I/B/E/S, FactSet | Stale estimates, analyst ID changes |
| Rates/curves | Tenor × date | Central banks, vendors | Holiday gaps, conventions (day count, compounding) |
| Options/vol surfaces | Strike × expiry × date | OPRA, OptionMetrics, vendors | Arbitrage violations, wide spreads, stale quotes |
| FX | Pair × time | WM/Reuters fixes, ECNs | Fix vs spot, time-of-day differences |
| Credit/OTC (bonds, CDS) | Instrument × date | TRACE, vendor evaluated prices | Sparse trading, evaluated (model) prices vs traded |
| Alternative data | Varies | Card panels, web, satellite, sentiment | Panel changes, backfilled history, entity mapping |

## Identifier hierarchy (clean on permanent IDs)
| ID | Level | Stability |
|---|---|---|
| Ticker | Listing | **Unstable**: reused and changed |
| CUSIP / ISIN / SEDOL | Security / listing | Can change with corporate actions |
| FIGI (OpenFIGI) | Instrument / listing / share class | Designed to persist |
| CRSP PERMNO / PERMCO | Security / company | Persistent (US) |
| Vendor permanent IDs (e.g., FactSet, LSEG PermID) | Entity/security | Persistent within vendor |
| LEI | Legal entity | Persistent |
Build a **point-in-time security master**: ID mappings with `valid_from` / `valid_to`.
