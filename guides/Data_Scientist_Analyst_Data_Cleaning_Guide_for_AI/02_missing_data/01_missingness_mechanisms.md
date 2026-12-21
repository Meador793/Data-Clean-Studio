# 02.01 — Missingness Mechanisms: MCAR, MAR, MNAR

The **mechanism** behind the missing values decides which methods give unbiased answers. Identify it first.

## The three mechanisms (Rubin, 1976)
| Mechanism | Definition | Example | Consequence of dropping rows |
|---|---|---|---|
| **MCAR**: Missing Completely At Random | P(missing) depends on nothing observed or unobserved | A lab sample tube broke; a sensor glitched randomly | Unbiased, but loses power |
| **MAR**: Missing At Random | P(missing) depends only on **observed** variables | Younger respondents skip the income question more often, and age is recorded | **Biased** unless you condition on the drivers; imputation using those drivers fixes it |
| **MNAR**: Missing Not At Random | P(missing) depends on the **missing value itself** (or unobserved factors) | High earners refuse to report income; sick patients drop out of a trial | **Biased**, and standard imputation is also biased. Needs sensitivity analysis or explicit modeling |

> Key fact: you **cannot prove MAR vs MNAR from the data alone**. You can only reject MCAR. MNAR is a judgment informed by domain knowledge.

## Diagnostic workflow
### Step 1: Is it even "missing"?
See `04_disguised_and_structural_missing.md`. "Not applicable" (a male respondent's pregnancy field) is **structural**, not missing. Do not impute it.

### Step 2: Test for MCAR
- **Little's MCAR test** (multivariate). p < 0.05 means reject MCAR. Python: `pyampute` provides an implementation; R: `naniar::mcar_test()`.
- **Per-variable t-tests / chi-square:** for each other variable X, compare X between rows where Y is missing vs observed. Significant differences mean not MCAR.
- **Missingness classifier:** train a model (e.g., gradient boosting) to predict `is_null(Y)` from the other columns. AUC ≈ 0.5 is consistent with MCAR. AUC ≫ 0.5 means MAR or MNAR, and **feature importance names the drivers** to include in imputation.

```python
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import cross_val_score
y_miss = df["income"].isna().astype(int)
X = df.drop(columns=["income"]).select_dtypes("number")
auc = cross_val_score(HistGradientBoostingClassifier(), X, y_miss,
                      scoring="roc_auc", cv=5).mean()
```

### Step 3: Assess MNAR plausibility (domain reasoning)
Ask:
- Would the value itself make someone less likely to record it? (income, weight, symptoms, debt, bad outcomes)
- Is there a **detection limit**? (lab values below LOD, which is censoring, a form of MNAR)
- Did the subject **leave** because of the outcome? (churn, trial dropout, survivorship)
- Is there a **filter upstream**? (only approved loans have repayment data: selection bias)

If any answer is "plausibly yes", treat as **possible MNAR** and do sensitivity analysis.

### Step 4: Visualize patterns
- `missingno.matrix(df)`: monotone patterns (once missing, always missing after) suggest dropout. Use methods for longitudinal dropout.
- `missingno.heatmap(df)`: correlated missingness suggests a shared cause.
- Missingness over time: a spike at a date suggests a system change (pipeline bug, not a statistical mechanism).

## Mechanism → method map
| Mechanism | Acceptable | Avoid |
|---|---|---|
| MCAR, <5% | Complete-case analysis; simple imputation | — |
| MCAR, >5% | Multiple imputation, KNN, model-based | Mean imputation if variance/correlation matters |
| MAR | MICE / multiple imputation with the drivers included; KNN; tree-native handling; likelihood methods (mixed models, FIML) | Complete-case; mean/median (biases relationships) |
| MNAR | Indicator flags + model; selection models (Heckman); pattern-mixture models; delta-adjusted MI; tipping-point analysis; **collect more data** | Pretending it's MAR without sensitivity analysis |
| Censored (below/above limit) | Tobit / censored regression; survival methods; LOD/√2 only for low % censored | Treating as 0 or as null |
