# 03 — Duplicates: Orders, Shipments, Events

| Pattern | Real duplicate? | Detection | Handling |
|---|---|---|---|
| Double-submit / payment retry creates two orders | Usually yes | Same customer, cart contents, amount within minutes; one often cancelled or unpaid | Use the OMS status (cancelled/voided); keep the paid order; don't count both in demand |
| Webhook / API retry | Yes | Same event ID or idempotency key | Dedup on event ID |
| Marketplace sync duplicates | Yes | Same marketplace order ID with different internal IDs | Dedup on marketplace order ID |
| Order edits (version history) | No (versions) | Same order ID, multiple versions | Keep the latest version for state; history for audit |
| Reorders / subscriptions | No | Different order IDs, scheduled | Keep; flag subscription for forecasting |
| Same customer buys the same item twice | No | Different order IDs, sessions | Keep |
| **Split shipments** (one order, many packages) | No | Same order, different tracking numbers | Keep; shipment-level vs order-level metrics |
| **Partial shipments + backorders** | No | Same order line across shipments | Sum shipped qty ≤ ordered qty |
| Re-labeled packages (new tracking number) | Partially | Old tracking with no movement, new tracking on the same order | Link both; count the package once |
| Duplicate carrier scans | Yes | Same tracking + status + location + timestamp | Dedup on (tracking, event code, location, timestamp) |
| Duplicate ASN / EDI document | Yes | Same document number + sender, re-sent | Dedup by ISA/GS control numbers + document ID |
| Multiple SKUs for one product | Master data issue | Same GTIN/attributes | SKU crosswalk (05) |

## Demand counting rule
Demand history uses **order lines placed** (by order date), excluding fraud/test/cancelled-before-fulfillment per policy, after dedup. Shipment history is a different series (by ship date) used for fulfillment analytics. Don't mix them.

## Bot / reseller orders
Many identical high-quantity orders from linked accounts/addresses → flag. Exclude from **demand** for forecasting if blocked/cancelled; keep in reporting with a flag.
