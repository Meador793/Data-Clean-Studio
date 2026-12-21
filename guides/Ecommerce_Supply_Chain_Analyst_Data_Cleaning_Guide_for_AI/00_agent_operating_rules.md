# 00 — Agent Operating Rules (Supply Chain)

## S1. Never write back to OMS/WMS/ERP/TMS
Cleaning happens in analytical copies. Master data fixes (wrong UoM, duplicate SKU) go to the owner as change requests.

## S2. Separate observed sales from estimated demand
Keep `units_sold` (observed) and `demand_est` (unconstrained, after stockout correction) as different columns. Never overwrite sales history with estimates.

## S3. Units are explicit
Every quantity column has a declared UoM. Conversions use the item's UoM table, with no assumed pack sizes.

## S4. Reconcile before you analyze
Order counts and revenue tie to the finance/OMS source; inventory ties to the WMS snapshot; shipments tie to carrier invoices within tolerance.

## S5. Keep negatives meaningful
Returns, cancellations, and adjustments are kept and classified, never dropped as "outliers" or absolute-valued.

## S6. Respect event semantics
Events are deduplicated by event ID (or a deterministic key) and ordered by event time, not arrival time.

## S7. Escalate when
- Stockout periods exceed X% of history for key SKUs (forecast reliability at risk).
- A UoM or pack-size inconsistency affects inventory valuation.
- Order or revenue totals don't reconcile with finance beyond tolerance.
- Carrier status mapping leaves more than 2% of events "UNMAPPED".
- Suspected fraud patterns (reseller bots, return fraud).
