# 02 — Missing Data: Zero vs Null vs Censored Demand

## Decision tree for a SKU × location × period with no sales record
```
No sales row for SKU s at location l in period t
│
├─ Was the item NOT YET LAUNCHED or already DISCONTINUED?
│     → Outside lifecycle: exclude from history (not zero). Track launch/EOL dates.
│
├─ Was the location CLOSED / channel inactive? (store closure, site outage, holiday)
│     → Exclude period (or mark closed). Not zero demand.
│
├─ Was the item OUT OF STOCK / not available to sell (incl. listing suppressed,
│   buy box lost, page broken)?
│     → CENSORED DEMAND. Sales = 0 observed, true demand unknown (≥ 0).
│        Flag `is_stockout = 1`. For forecasting:
│          (a) exclude censored periods from training, or
│          (b) estimate unconstrained demand: use rates from in-stock days,
│              same-SKU other locations, similar SKUs, or censored-demand models
│              (Tobit-style / EM unconstraining / survival-style methods), plus
│              substitution effects, if data allow.
│        Partial-period stockouts (out of stock for 3 of 7 days) also censor:
│        demand_est ≈ sales / in-stock-fraction (with a cap and flag).
│
├─ Was it in stock, sellable, and visible, but nobody bought it?
│     → TRUE ZERO. Fill 0. (Intermittent demand is common: see forecasting playbook.)
│
└─ Is the DATA missing (feed failure, late marketplace sync)?
      → Unknown. Leave null; backfill from the source when it arrives; flag
        provisional periods; never fill 0.
```

## Determining availability (needed for the tree)
Inventory snapshots (on-hand minus allocated > 0), listing status/buy-box data, page-view-to-availability logs, and store opening calendars. Without availability data, **say so** and mark stockout inference as heuristic (e.g., zero sales streaks for a usually high-velocity item).

## Other common missing fields
| Field | Treatment |
|---|---|
| Product weight/dimensions | Get from supplier/PIM/carrier-measured data (DIM data); don't impute with category averages for shipping cost billing; may impute for **planning estimates** with a flag |
| Lead time (missing receipt date) | Missing receipt → PO still open, or a missing receipt record: reconcile with the WMS; don't drop open POs from lead-time analysis without censoring (open POs are right-censored lead times) |
| Unit cost | From ERP cost history by date; never use the current cost for historical margins without labeling |
| Promo flag | Derive from the price history (price < regular price) + promo calendar; unknown → flag |
| Ship-to address components | Standardize/validate (CASS in the US); unresolvable → exception |
| Customer ID (guest checkout) | Not imputable; use email/hash-based entity resolution where privacy policy allows |
| Carrier delivery scan | No delivery scan yet → in transit or lost; censored transit time, not missing |
