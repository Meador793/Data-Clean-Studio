# SKU Mapping / Crosswalk Spec

| Column | Description |
|---|---|
| source_system | OMS, WMS, ERP, Amazon, Walmart, supplier_X |
| source_sku | Identifier in the source |
| master_sku | Canonical SKU |
| relation | same / variant_of / successor_of / bundle_component |
| gtin | UPC/EAN/GTIN-14 |
| base_uom | each |
| pack_size | Units of base UoM per source UoM |
| valid_from / valid_to | Effective dating |
| method | exact_gtin / rule / fuzzy / llm / manual |
| confidence | 0–1 |
| approved_by | Steward |
