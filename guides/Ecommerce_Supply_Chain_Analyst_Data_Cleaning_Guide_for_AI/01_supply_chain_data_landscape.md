# 01 — Supply Chain Data Landscape

| System | Data | Grain | Typical mess |
|---|---|---|---|
| Storefront / OMS (Shopify, Salesforce Commerce, Magento/Adobe Commerce, custom) | Orders, lines, payments, discounts | Order line | Retries, edits, partial cancels, bundles, test orders |
| Marketplaces (Amazon, Walmart, eBay) | Marketplace orders, fees, returns | Order item | Different IDs, delayed settlement, sync duplicates |
| WMS | Receipts, putaway, picks, packs, inventory | Transaction / location × SKU × lot | Negative inventory, adjustments, UoM mixes |
| ERP | POs, invoices, item master, costs | PO line | Item master duplicates, unit cost changes |
| TMS / carriers | Shipments, tracking scans, rates, invoices | Package / scan event | Out-of-order scans, inconsistent status codes, re-labels |
| Suppliers / EDI | 850 PO, 855 PO ack, 856 ASN, 810 invoice, 846 inventory | Document / line | ASN quantities ≠ received, missing ASNs |
| Product catalog / PIM | SKUs, variants, attributes | SKU | Duplicate SKUs, inconsistent attributes, missing dimensions/weights |
| Web analytics | Sessions, views, add-to-cart | Event | Bots, consent gaps, tracking changes |
| Promotions/pricing | Price history, promo calendar | SKU × date × channel | Missing promo flags, overlapping promos |

## Key identifiers
- Item: internal SKU ↔ UPC/EAN/GTIN ↔ marketplace ASIN/listing ↔ supplier part number (many-to-many; maintain a crosswalk).
- Order: storefront order ID ↔ OMS ID ↔ marketplace order ID ↔ payment transaction ID.
- Shipment: shipment ID ↔ tracking number(s) ↔ carrier PRO/BOL ↔ SSCC (pallets/cartons).
- Location: warehouse/DC code, store code, bin; customer addresses (standardized).
