# 05 — Bad Ticks, Outliers & Fat Tails

## Distinguish
| Type | Signature | Action |
|---|---|---|
| **Bad tick / bad print** | Single print far from neighbors, immediately reverting; tiny size; out-of-sequence; not corroborated by quotes or other venues | Remove/flag in the cleaned series |
| **Erroneous trade later cancelled** | Corresponding cancel/correction message | Apply the correction |
| **Unit/scale error** | ×100 (pence vs pounds in LSE data!), ×1000 | Correct with evidence |
| **Real extreme move** | Volume spike, news, persistent new level, cross-asset confirmation | **Keep** |
| **Flash crash / LULD halts** | Brief extreme moves with trading pauses | Keep in raw; strategies decide via execution realism (could you trade there?) |

## Tick filtering methods
- **Rolling median deviation filter:** flag if |p_t − median(window)| > k × MAD(window) (e.g., Brownlees & Gallo 2006 style, window 20–50 ticks, k tuned per instrument liquidity).
- **Quote-based filters:** trades outside [bid − x, ask + x] at that moment; crossed/locked quotes; quotes with zero/negative spread.
- **Sale condition codes:** exclude or treat specially (odd lots, out-of-sequence, average price, derivatively priced, after-hours) per research purpose.
- Consolidate across venues with exchange-specific timestamps.

## Bar/EOD checks
- OHLC consistency: `low ≤ min(open, close) ≤ max(open, close) ≤ high`; `volume ≥ 0`.
- Return z-score vs rolling volatility (e.g., |r| > 8σ) **plus** a reversal check (r_t ≈ −r_{t+1}) → bad print candidate.
- Compare with a second vendor or the index return on that day.

## Treating outliers in research features (not prices)
- **Cross-sectional winsorization per date** (e.g., 1st/99th percentile or ±3 MAD **within that date's cross-section**). No look-ahead, because each date uses only its own data.
- Rank/Gaussian-rank transforms for signals.
- Don't winsorize **returns used as P&L**. Do use robust estimators (Huber regression) in model fitting if justified.
