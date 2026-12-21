# 07 — Inventory Data & Reconciliation

## Inventory states (keep separate)
`on_hand`, `allocated/reserved`, `available_to_promise = on_hand − allocated − holds`, `in_transit (inbound)`, `on_order (open PO)`, `damaged/quarantine`, `returns_pending_inspection`.

## Common issues
| Issue | Cause | Treatment |
|---|---|---|
| Negative on-hand | Picks recorded before receipts are confirmed; UoM errors; timing | Don't floor at 0 silently; flag; reconcile with transactions; use for process improvement |
| Phantom inventory | System shows stock that isn't physically there | Cycle count variances; treat as a censoring risk for demand (shown in stock but unsellable) |
| Snapshot vs transaction mismatch | Snapshot ≠ previous snapshot + net transactions | Roll-forward check; investigate breaks |
| Multiple systems (WMS vs ERP vs storefront) | Sync lag | Choose the source of truth per use (WMS for physical; ERP for valuation); report the lag |
| Lot/expiry missing | Perishables, pharma | Required for FEFO analysis; exception if missing |

## Roll-forward check
`opening_on_hand + receipts − shipments ± adjustments ± transfers − scrap = closing_on_hand` per SKU × location × period. Breaks over tolerance → exception list.

## Cycle count adjustments
Large adjustments = data correction, not demand. Exclude them from demand history and keep them for shrink analytics.

## Valuation
Quantity × cost by costing method (FIFO, weighted average, standard). Reconcile inventory value to the GL inventory account (with finance).
