# 09 — Risk Data: Curves, Surfaces, Covariance, Regulatory

## Yield curves
- Validate input quotes (deposits, futures, swaps, bonds): stale quotes, outliers vs neighbors, and holidays.
- Bootstrap/fit (Nelson–Siegel–Svensson, splines) and check for arbitrage-like artifacts (negative forwards where implausible, oscillations).
- Missing tenors: interpolate in the curve-model space (e.g., on log discount factors or zero rates per house methodology), never on raw quotes from other dates.

## Volatility surfaces
- Remove quotes with zero bid, very wide spreads, or stale timestamps; use OTM options for the surface.
- Check static no-arbitrage: calendar (total variance non-decreasing in maturity) and butterfly (convexity in strike).
- Fit parametric models (SVI/SSVI, SABR) and flag points with large residuals.

## Covariance / correlation
- Missing data → see 03 (pairwise + nearest PSD, EM, factor models).
- Shrinkage (Ledoit–Wolf), exponential weighting (RiskMetrics λ = 0.94 daily), robust estimators.
- Stale prices understate risk. Apply liquidity adjustments.

## Regulatory risk data
| Framework | Data cleaning implication |
|---|---|
| **BCBS 239** | Accuracy, completeness, timeliness, adaptability of risk data; reconciliation to accounting; documented data quality controls |
| **FRTB** | Risk factor modellability depends on **real price observations** (RFET). Cleaning must not create pseudo-observations; dedup observations correctly |
| **Market risk VaR/ES backtesting** | Clean P&L vectors (hypothetical vs actual P&L), handle missing risk factor time series with documented proxies |
| **SR 11-7** | Data used in models is part of the model. Document sources, cleaning, and limitations; independent validation |
| **CCAR/stress testing** | Scenario variable mapping, historical series consistency, data lineage |

## Proxies for missing risk factors
Use a documented proxy hierarchy (same issuer different tenor → same sector/rating curve → index) with a basis-risk add-on, and flag proxied factors in reports.
