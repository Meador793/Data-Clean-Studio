# SAP Section Template — Handling of Missing Data & Intercurrent Events

## X.1 Estimand(s)
| Attribute | Primary estimand |
|---|---|
| Population | |
| Treatment | |
| Variable | |
| Intercurrent events & strategies | e.g., treatment discontinuation: treatment policy; rescue medication: hypothetical |
| Summary measure | |

## X.2 Main estimator & missing-data assumption
- Method: (e.g., MMRM with unstructured covariance; fallback: Toeplitz → AR(1))
- Covariates: treatment, visit, treatment×visit, baseline, baseline×visit, stratification factors
- Assumption: MAR / reference-based (J2R)

## X.3 Sensitivity analyses
- Tipping point: δ grid ___ applied to the ___ arm
- Alternative reference-based assumption(s): ___
- Complete-case (supportive)

## X.4 Supplementary analyses
## X.5 Partial-date imputation rules (table)
## X.6 Visit windows (table)
## X.7 Handling of below-LOQ values
## X.8 Handling of repeated/unscheduled measurements
## X.9 Population flags & exclusion criteria
