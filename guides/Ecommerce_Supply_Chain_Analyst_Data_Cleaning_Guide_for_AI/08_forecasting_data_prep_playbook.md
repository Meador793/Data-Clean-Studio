# 08 — Demand Forecasting Data Prep Playbook

## Steps
1. **Define the forecast grain:** SKU × location × week (or day), channel, and the demand definition (order date, order lines, units in base UoM).
2. **Build the spine:** all SKU × location × periods within each SKU's lifecycle (launch → EOL), with location open calendars.
3. **Aggregate clean order lines** (deduped, test/fraud excluded, cancellation policy applied, bundles exploded if component-level).
4. **Join availability:** in-stock fraction per period → `is_stockout`, `instock_pct`.
5. **Label zeros:** true zero vs censored vs closed vs no-data (02).
6. **Unconstrain demand** for censored periods (or mask them during training), and keep both series.
7. **Join drivers:** price (actual, regular, discount depth), promo flags, marketing, holidays/events (aligned by event), weather if relevant, web traffic.
8. **Handle supersession:** stitch predecessor history into successor SKUs.
9. **Classify demand patterns** (Syntetos–Boylan: ADI and CV²) → smooth (ADI < 1.32, CV² < 0.49), erratic, intermittent, lumpy. Intermittent/lumpy → Croston/SBA/TSB or probabilistic models; don't impute zeros away.
10. **Outliers:** model explained spikes with features; correct only proven errors.
11. **Cold start:** new SKUs → attribute-based similarity/analogous products; flag.
12. **Validate:** totals vs finance/OMS by month; % censored periods by SKU class; spine completeness; no future information (prices/promos known at forecast time).
13. **Time-based backtest** (rolling origin) with the same cleaning applied per fold.

## Data drift notes
Assortment changes, channel launches, marketplace policy changes, and tracking changes (web analytics) cause structural breaks. Add break flags and retrain windows (see the ML Drift guide).
