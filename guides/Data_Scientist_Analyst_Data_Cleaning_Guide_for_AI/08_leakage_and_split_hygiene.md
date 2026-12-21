# 08 — Leakage & Split Hygiene

Cleaning done before splitting is the most common silent source of optimistic model metrics.

## Rule: split first, then fit cleaning on train
| Step | Fit on | Apply to |
|---|---|---|
| Exact dedup, type parsing, sentinel → null, unit conversion (deterministic rules) | Whole dataset (no parameters learned) | All |
| Imputer statistics (mean, median, KNN index, MICE models) | **Train** | Train/val/test/prod |
| Outlier thresholds (percentiles, IQR) | **Train** | All |
| Rare-category grouping, vocabularies | **Train** | All |
| Target/mean encoding | **Train, out-of-fold** | All |
| Scalers, PCA | **Train** | All |

Implement as one `sklearn.pipeline.Pipeline` / `ColumnTransformer` so CV refits everything per fold:
```python
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, RobustScaler
pre = ColumnTransformer([
  ("num", Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                    ("sc", RobustScaler())]), num_cols),
  ("cat", Pipeline([("imp", SimpleImputer(strategy="constant", fill_value="__MISSING__")),
                    ("oh", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20))]), cat_cols),
])
model = Pipeline([("pre", pre), ("clf", clf)])
```

## Split design
| Data | Split |
|---|---|
| i.i.d. rows | Stratified random |
| Multiple rows per entity | **GroupKFold** on entity (after entity resolution) |
| Time-dependent | **Time-based** split (`TimeSeriesSplit`, rolling origin); gap/embargo between train and test |
| Near-duplicate content (text/images) | Cluster near-dups, then group split |
| Geographic generalization | Group by region |

## Leakage checklist
- [ ] Any feature computed with information after the prediction time?
- [ ] Any feature derived from the target (e.g., `refund_amount` when predicting refunds)?
- [ ] Imputer/scaler fit on the full data?
- [ ] Duplicates or the same entity across splits?
- [ ] Dedup survivorship picking a "latest" record that postdates the label?
- [ ] Missing-indicator that encodes a post-outcome process (e.g., field filled only after a claim is approved)?
- [ ] Rows dropped for missingness in a way correlated with the label?

A feature with suspiciously high importance or a near-perfect AUC → audit for leakage first.
