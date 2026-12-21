# 04 — Outliers & Anomalies

**An outlier is a question, not an error.** First classify, then treat.

## Classification (decide the cause)
| Class | Example | Treatment |
|---|---|---|
| **Impossible value** (violates physics/definition) | Age 212, negative quantity on a sale line, BMI 0 | Correct if derivable (unit error), else set null + flag → missing-data tree |
| **Unit/scale error** | Height 180 among values like 1.80; cents vs dollars; kg vs lb | Convert using the evidence; flag `unit_corrected` |
| **Entry error** (typo) | Salary 500000 vs 50000 (extra zero) | Correct only with corroboration; otherwise flag |
| **Process artifact** | Test transactions, internal accounts, bots | Exclude by rule with a documented filter |
| **Rare but real** | Whale customer, market crash day, outbreak spike | **Keep.** Use robust methods, or model it explicitly |
| **Different population** | B2B orders in a B2C dataset | Segment, don't delete |

## Detection methods
| Method | Formula / tool | Use | Weakness |
|---|---|---|---|
| Domain bounds | Hard min/max from the data dictionary | Always first | Needs knowledge |
| IQR (Tukey) | < Q1 − 1.5·IQR or > Q3 + 1.5·IQR (3·IQR = "extreme") | Univariate, skewed OK | Flags too much in heavy tails |
| Z-score | \|z\| > 3 | Approximately normal data | Mean/SD are themselves distorted by outliers |
| **Modified Z (MAD)** | 0.6745·(x − median)/MAD, \|M\| > 3.5 (Iglewicz & Hoaglin) | Robust univariate default | Univariate only |
| Log-scale then IQR | For right-skewed money/counts | Revenue, durations | Zeros need log1p |
| Mahalanobis distance | χ² cutoff with robust covariance (MinCovDet) | Multivariate, roughly elliptical | Not for non-linear structure |
| Isolation Forest | `sklearn.ensemble.IsolationForest` | Multivariate, high-dim | Contamination parameter is a guess |
| Local Outlier Factor | `sklearn.neighbors.LocalOutlierFactor` | Local density anomalies | Scaling sensitive |
| DBSCAN noise points | label = −1 | Spatial / cluster structure | eps tuning |
| Time series | STL residual z, rolling MAD, Prophet intervals, changepoint tests | Seasonal data | Distinguish level shift vs spike |
| Rule combos | Benford's law (financial digits), cross-field logic | Fraud/accounting | Domain-specific |

## Treatment options by analysis type
| Analysis | Preferred treatment |
|---|---|
| Descriptive/BI | Keep; report the median alongside the mean; footnote extreme values |
| OLS / inference | Investigate influence (Cook's distance, leverage); robust regression (Huber, RANSAC); report with and without |
| Tree models | Usually no treatment needed (split-based); fix errors only |
| Linear models / NN / KNN / k-means | Winsorize (e.g., 1st/99th percentile **from train**), log/Box-Cox/Yeo-Johnson transform, RobustScaler |
| Forecasting | Replace spike with a cleaned value **for training**, plus an event/holiday regressor; never erase recurring events |
| Fraud / anomaly detection | **Never remove.** Outliers are the target |
| Clustering | Remove or downweight for centroid methods, or use DBSCAN/HDBSCAN/k-medoids |

## Winsorizing correctly
```python
lo, hi = X_train[c].quantile([0.01, 0.99])
X_train[c+"_w"] = X_train[c].clip(lo, hi)
X_test[c+"_w"]  = X_test[c].clip(lo, hi)  # train thresholds
X_train[c+"_was_capped"] = ~X_train[c].between(lo, hi)
```

## Agent rules
1. Never delete outliers just because a statistical rule flagged them.
2. Show the top 20 extreme values with context columns before deciding.
3. Corrections need evidence. A guess becomes a flag, not an edit.
4. Report how the key result changes with vs without treatment.
