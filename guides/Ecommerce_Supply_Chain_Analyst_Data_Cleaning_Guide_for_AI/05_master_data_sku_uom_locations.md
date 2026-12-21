# 05 — Master Data: SKUs, Units of Measure, Bundles, Locations

## SKU deduplication
- Signals: same GTIN/UPC; same supplier part number; near-identical titles + key attributes (size/color/capacity).
- **Variants are not duplicates** (size M vs L), but a parent/child hierarchy should exist.
- Replacement / successor SKUs (new packaging, version 2): link with a **supersession chain** for demand history continuity (forecast the new SKU with the old SKU's history).
- Output: `sku_crosswalk(source_system, source_sku, master_sku, relation [same|variant|successor], valid_from)`.

## Units of measure
| Problem | Example | Fix |
|---|---|---|
| Mixed UoM in one column | Received "10" cases vs sold "10" eaches | Convert all to base UoM (each) via the item UoM table |
| Wrong pack size in master | Case = 12 in ERP, 24 in reality | Change request; recompute affected inventory |
| Catch weight items | Meat sold by lb, stocked by case | Track both qty and weight |
| Supplier UoM ≠ internal | Supplier ships "inners" | Supplier-specific conversion table |
Validation: `received_qty_each ≈ ASN_qty × pack_size` within tolerance.

## Bundles / kits
- Sales of a bundle consume component inventory. For component-level demand, **explode** bundles into components using the BOM effective on the order date.
- Avoid double counting: bundle revenue allocated to components (by list price share or policy).

## Product attributes (for modeling)
- Category taxonomy normalization (mapping table; LLM-assisted for messy titles, human-reviewed).
- Dimensions/weights: unit consistency (in/cm, lb/kg/oz); plausibility (density checks: weight ÷ volume within a range for the category).

## Locations and addresses
- Standardize addresses (USPS CASS/ZIP+4 in the US; libpostal/Loqate elsewhere); geocode for zone/lane analysis.
- Warehouse codes: maintain a crosswalk across systems (WMS site code vs ERP plant vs carrier origin).
- Time zone per location (needed for daily cutoffs and SLA calculations).
