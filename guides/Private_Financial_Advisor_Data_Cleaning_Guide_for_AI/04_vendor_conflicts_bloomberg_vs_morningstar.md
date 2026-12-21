# 04 — Vendor Conflicts: Bloomberg vs Morningstar (and Custodians)

Differences are often **methodological**, not errors. Identify which before "fixing".

| Field | Common sources of difference | Resolution approach |
|---|---|---|
| Total return | Dividend reinvestment timing (ex-date vs pay date), NAV vs market price (ETFs/CEFs), price as of different times, inclusion of capital gains distributions | Align definitions; use one source consistently per report; footnote the source |
| Expense ratio | Gross vs net (fee waivers), prospectus vs annual report (actual), date of update | Show the **prospectus net ratio** consistently (per firm policy), with gross where waivers are material |
| Yield | SEC 30-day yield vs distribution yield vs 12-month trailing vs dividend yield (indicated) | Label the yield type; never compare across types |
| Category / style | Morningstar category vs Bloomberg classification vs prospectus objective | Choose one classification system per analysis; note the source |
| AUM / fund size | Fund-level vs share-class level; date | Specify the level and date |
| Holdings / sector weights | Portfolio date, look-through vs not, cash/derivatives treatment | Use the same portfolio date across funds compared; disclose |
| Beta / standard deviation | Benchmark, window, frequency (monthly 36 months is common) | Specify parameters |
| Price | Close vs last vs composite vs NAV; time zone | Use official close / NAV for valuation |

## Reconciliation procedure
1. Pull the same field from both sources with matched parameters (date, currency, return type).
2. Compute the difference; tolerance (e.g., returns ±5 bps monthly, expense ratio exact to 0.01%).
3. Breaks → check methodology first, then corporate actions/distributions, then data errors.
4. Choose the **source of record per field** (documented in the data source policy) and use it consistently. Don't cherry-pick the better number.
5. Custodian statements are the source of record for **client holdings and transactions**; vendors are sources for **security analytics**.
