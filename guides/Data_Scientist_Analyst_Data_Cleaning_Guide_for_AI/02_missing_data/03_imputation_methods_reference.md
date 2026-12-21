# 02.03 — Imputation Methods Reference

Each method lists **what it assumes, when to use it, when it fails, and code**. Fit every method on training data only.

---
## 0. Indicator flags (use alongside almost everything)
Sometimes the fact that data is missing is information in itself. Create a binary `is_missing` column **before** you fill the value, so the model can learn patterns tied specifically to the absence of data.
```python
for c in cols_with_nulls:
    df[f"{c}_was_missing"] = df[c].isna().astype("int8")
# or inside sklearn:
SimpleImputer(strategy="median", add_indicator=True)
```
- **Use when:** predictive modeling; MAR/MNAR suspected; missingness is cheap to keep.
- **Avoid when:** inferential regression where the indicator method is known to bias coefficients (use MI instead). Also skip it for dozens of nearly-identical missing patterns; collapse those to a single "row missing pattern" feature.

---
## 1. Deletion
| Variant | Assumes | Use | Fails |
|---|---|---|---|
| Listwise (complete-case) | MCAR | <5% missing, MCAR confirmed, power is fine | MAR/MNAR → biased; loses power fast with many columns |
| Pairwise | MCAR | Correlation matrices | Can produce non-positive-definite matrices; inconsistent n |
| Drop column | — | >60–70% missing and no signal | Throws away a possibly informative indicator |

---
## 2. Simple statistic imputation
| Method | Use | Fails |
|---|---|---|
| Mean | Symmetric, MCAR, low %, predictive only | Shrinks variance, weakens correlations, sensitive to outliers |
| Median | Skewed numeric; robust default for ML baselines | Same variance shrinkage |
| Mode / "Missing" level | Categoricals | Mode inflates the majority class; prefer an explicit "Missing" level |
| Constant (0, -1) | Only when 0 is semantically correct ("no purchases") | Confuses real 0s with unknowns unless flagged |
| Group-wise median | Missingness differs by group (median income **by region**) | Groups too small → noisy |

Don't just fill with the overall average. At minimum condition on a group, and prefer context-aware methods.

---
## 3. KNN Imputation
Uses the K most similar rows (by other features) and averages their values for the missing cell. It's usually more accurate than the mean because it uses the context of other features.
```python
from sklearn.impute import KNNImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
imp = make_pipeline(StandardScaler(), KNNImputer(n_neighbors=7, weights="distance"))
X_train_imp = imp.fit_transform(X_train); X_test_imp = imp.transform(X_test)
```
- **Assumes:** MAR given the features used; similar rows have similar values.
- **Use when:** moderate n (≲100k rows), features genuinely related to the missing one, mixed local structure.
- **Must:** **scale features first** (otherwise the largest-unit column dominates distance). Encode categoricals sensibly or use Gower distance.
- **Fails:** high dimensionality (distances become meaningless); huge n (O(n²) memory/time); many rows missing many features.
- **Tune:** k ∈ {3, 5, 7, 10, 15}; evaluate via masking (hide known values, impute, measure RMSE).

---
## 4. Iterative Imputer / MICE (Multivariate Imputation by Chained Equations)
Models the missing value as a function of the other features. Each incomplete column takes a turn as the target variable, the other columns predict what its value should be, and the process cycles until stable.
```python
from sklearn.experimental import enable_iterative_imputer  # noqa: required
from sklearn.impute import IterativeImputer
from sklearn.linear_model import BayesianRidge
from sklearn.ensemble import ExtraTreesRegressor
imp = IterativeImputer(estimator=BayesianRidge(), max_iter=20,
                       sample_posterior=True, random_state=0)  # sample_posterior for MI
```
- **For inference:** run it **m times** with `sample_posterior=True` and different seeds, fit the analysis model on each, then pool with **Rubin's rules** (point estimate = mean; total variance = within + (1 + 1/m)·between). Rule of thumb: **m ≥ percentage of incomplete cases** (e.g., 30% → m ≥ 30). In R: `mice` + `pool()`; in Python: `statsmodels.imputation.mice.MICE`.
- **Estimator choice:** BayesianRidge (fast, linear); ExtraTrees or RandomForest (non-linear, this is "MissForest"-style); HistGradientBoosting (large n).
- **Include in the imputation model:** the outcome variable (yes, for MI used in inference; it's standard practice), all analysis variables, and **auxiliary variables that predict missingness**.
- **Fails:** MNAR; badly misspecified models; imputing derived variables separately from their components (impute components, then recompute).

---
## 5. Tree-based native handling
If you use XGBoost, LightGBM, CatBoost, or sklearn's HistGradientBoosting, you may not need to impute at all. These algorithms handle missing values natively by learning the best direction to send them at each split.
| Library | Behavior |
|---|---|
| XGBoost | Learns a "default direction" per split for missing values (sparsity-aware split finding) |
| LightGBM | `use_missing=True` (default); `zero_as_missing` option |
| CatBoost | `nan_mode`: `Min` (default), `Max`, or `Forbidden` |
| sklearn HistGradientBoosting | Native NaN support: missing values are sent to the child with the best gain |
| sklearn RandomForest/DecisionTree | Native NaN support in recent versions (≥1.3/1.4); check your version |
- **Caveat:** native handling treats "missing" as one bucket. If missingness has *multiple causes*, encode them distinctly first (e.g., sentinel categories).
- **Caveat:** if missingness pattern differs between train and production (drift), the learned direction may be wrong. Monitor null rates.

---
## 6. Regression / stochastic regression imputation
- Deterministic regression imputation puts values exactly on the fitted line, which overstates correlation. **Stochastic** adds a residual draw, which preserves variance. Prefer MI.

## 7. Hot-deck / predictive mean matching (PMM)
- Replace with an *observed* value from a similar donor. PMM (default in R `mice` for numeric) never produces impossible values (no negative ages, no 2.7 children). Great for bounded/discrete variables.

## 8. Time-series methods
| Method | Use | Watch |
|---|---|---|
| Forward fill (LOCF) | State variables (price, status) | Set a max staleness; flag; **biased for clinical outcomes** |
| Backward fill | Rarely, and never in forecasting features | Leaks the future |
| Linear/time interpolation | Smooth physical signals, short gaps | `df.interpolate(method="time", limit=3)` |
| Spline/polynomial | Smooth curves | Overshoot at edges |
| Seasonal decomposition + interpolate residual | Strong seasonality | Needs enough history |
| Kalman smoothing (state-space) | Noisy signals, irregular gaps | `statsmodels` UnobservedComponents / `imputeTS` in R |

## 9. Model-based / deep learning
- **MissForest** (random forest iterative), **GAIN** (GAN-based), **denoising autoencoders**, **HyperImpute** / **MIWAE**. Useful for large, complex, mixed-type data. Always benchmark against MICE/median. They often win less than expected.

## 10. Likelihood-based (no explicit imputation)
- **Full Information Maximum Likelihood (FIML)** in SEM; **mixed-effects models / MMRM** for longitudinal data use all available observations under MAR. Often the best choice for inference on repeated measures.

---
## How to evaluate an imputer (masking test)
1. Take rows where C is observed. Randomly mask 10–20% of them, **mimicking the real missingness pattern** (mask more where real missingness is higher).
2. Impute and compute RMSE/MAE (numeric) or accuracy (categorical) on the masked cells.
3. Also check **distribution preservation** (KS test of imputed vs observed) and **correlation preservation**.
4. For ML, the final judge is **downstream CV performance** of the full pipeline.
