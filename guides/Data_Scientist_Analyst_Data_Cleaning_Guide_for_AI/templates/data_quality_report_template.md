# Data Quality Report — <dataset> — <date>

## Summary
- Fitness for purpose (<analysis>): **Fit / Fit with caveats / Not fit**
- Rows raw → clean: X → Y (Δ Z, explained in log #…)
- Key caveats: …

## Dimension scores
| Dimension | Metric | Raw | Clean | Threshold | Status |
|---|---|---|---|---|---|
| Completeness | % non-null in critical columns | | | ≥ 95% | |
| Uniqueness | % unique keys | | | 100% | |
| Validity | % rows passing rules | | | ≥ 99% | |
| Consistency | % cross-field rules passed | | | ≥ 99% | |
| Timeliness | Max lag vs SLA | | | ≤ 24h | |
| Accuracy | Reconciliation to source | | | ±0.1% | |

## Column detail
| Column | Null % | Imputed % | Method | Outliers flagged | Notes |
|---|---|---|---|---|---|

## Recommendations upstream
- Fix at source: …
