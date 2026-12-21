# Ecommerce / Supply Chain Analyst — Data Cleaning Guide for AI

> **Purpose:** Guide an AI agent cleaning ecommerce and logistics data (orders, inventory, shipments, carrier events, returns, suppliers, product catalogs) for demand forecasting, inventory optimization, fulfillment and carrier performance, and operational reporting.

## What's different in supply chain
1. **Sales ≠ demand:** stockouts censor demand, so "missing" sales are often **unobserved demand**, not zero.
2. **Units of measure** (each, inner pack, case, pallet) and **bundles/kits** silently multiply errors.
3. **Event streams are out of order and duplicated:** carrier scans, WMS events, and webhooks arrive late, twice, or not at all.
4. **Many legitimate negatives:** returns, cancellations, inventory adjustments.
5. **Operational truth sources disagree:** OMS vs WMS vs ERP vs marketplace vs carrier. Reconciliation is core cleaning.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | Guardrails: never overwrite operational systems; reconcile across OMS/WMS/ERP |
| `01_supply_chain_data_landscape.md` | Systems, grains, keys, EDI documents |
| `02_missing_data_demand_censoring.md` | **Decision tree**: zero vs null vs censored demand vs no data |
| `03_duplicates_orders_shipments_events.md` | Retry duplicates, split shipments, re-scans, marketplace syncs |
| `04_outliers_promotions_lead_times.md` | Bulk orders, promos, fraud, lead-time outliers |
| `05_master_data_sku_uom_locations.md` | SKU dedup, UoM conversions, variants, bundles, location/address |
| `06_event_streams_timestamps_tracking.md` | Out-of-order scans, time zones, status normalization across carriers |
| `07_inventory_data_reconciliation.md` | On-hand, allocated, in-transit, negative inventory, cycle counts |
| `08_forecasting_data_prep_playbook.md` | End-to-end demand data prep recipe |
| `09_returns_cancellations_negatives.md` | Returns, refunds, cancellations, exchanges |
| `templates/` | Cleaning log, data reconciliation, SKU mapping, demand-history spec |
