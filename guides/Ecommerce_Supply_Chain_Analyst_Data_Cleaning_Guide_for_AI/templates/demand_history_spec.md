# Demand History Dataset Spec

- Grain: SKU × location × week (ISO weeks, Monday start) × channel
- Demand definition: units ordered (base UoM), order-date based, excluding test/fraud/pre-fulfillment cancels
- Columns: units_sold, instock_pct, is_stockout, demand_est, est_method, is_closed, is_new_sku, promo_flag, discount_pct, avg_price, regular_price, event_flags, supersession_root_sku, provisional_flag
- Excluded: B2B bulk orders (separate stream), cycle count adjustments
- Validation: monthly units tie to OMS within 0.5%
