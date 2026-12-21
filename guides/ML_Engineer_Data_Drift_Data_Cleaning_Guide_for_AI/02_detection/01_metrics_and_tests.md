# 02.01 — Drift Metrics & Statistical Tests

## Univariate
| Metric | Data | Rule-of-thumb thresholds | Notes |
|---|---|---|---|
| **PSI** (Population Stability Index) = Σ (a−e)·ln(a/e) over bins | Numeric (binned) / categorical | < 0.1 stable · 0.1–0.25 moderate · > 0.25 significant | Industry standard in credit risk; bin by **reference quantiles**; add epsilon for empty bins; sensitive to bin choice |
| **KS test** (two-sample) | Numeric | p-value, but with large n everything is "significant" | Use the **D statistic** with an effect-size threshold (e.g., D > 0.1) rather than p alone |
| **Chi-square** | Categorical | p-value / Cramér's V | Merge rare levels first |
| **Jensen–Shannon distance** | Both | 0–1 (base 2); e.g., > 0.1 notable | Symmetric, bounded; Evidently default for some cases |
| **Wasserstein (EMD)** | Numeric | Normalize by reference std; > 0.1 SD notable | Interpretable in units; good for gradual shift |
| **Hellinger distance** | Both | 0–1 | Bounded, symmetric |
| **Null-rate delta** | Any | abs Δ > 5pp or ratio > 2× | Cheapest, most useful quality signal |
| **Unseen-category rate** | Categorical | > 1–5% | Earliest signal of encoding drift |
| **Summary stat bands** | Numeric | mean/median/quantiles outside k·σ of historical batch values | Good for quality checks |

> **Large-sample warning:** with 100k+ rows, statistical tests flag trivially small changes. Use **effect-size metrics with thresholds tuned by backtesting** (e.g., which PSI levels historically preceded a performance drop).

## Multivariate
| Method | Idea | Use |
|---|---|---|
| **Domain classifier ("adversarial validation")** | Train a classifier to separate reference vs current. AUC ≈ 0.5 means no drift; AUC > 0.7 means drift; its feature importances name the culprits | Best general-purpose multivariate check |
| **MMD** (Maximum Mean Discrepancy) | Kernel two-sample test | Embeddings, images, text (Alibi Detect) |
| **PCA reconstruction error** | Fit PCA on reference; error rises under drift | Correlation-structure drift |
| **Correlation matrix delta** | Frobenius norm of ΔCorr | Relationship drift |

## Sequential / streaming detectors (concept drift with labels or error streams)
| Detector | Monitors | Notes |
|---|---|---|
| **DDM / EDDM** | Error rate | Warning and drift levels |
| **ADWIN** | Any stream; adaptive window | Auto-shrinks the window on change (`river` library) |
| **Page–Hinkley** | Mean shift | Simple, tunable |
| **CUSUM** | Cumulative deviations | Classic process control |

## Performance-based
- Realized metrics (AUC, log loss, MAE) per time slice and per segment once labels arrive.
- **Estimated** performance before labels: NannyML **CBPE** (classification, needs calibrated probabilities), **DLE** (regression).
- **Calibration drift:** reliability curve / ECE over time. Often the first thing to break under prior shift.

## What to compute every batch
```
Per feature:   null_rate, n_unique, unseen_cat_rate, PSI (vs ref), JS or Wasserstein,
               min/max/p1/p50/p99, sentinel-value frequency
Per dataset:   row count, dup-key rate, domain-classifier AUC, schema hash
Per model:     prediction PSI, mean score, positive rate, estimated perf, calibration
Per outcome:   realized metrics when labels land (by cohort of prediction date)
```
