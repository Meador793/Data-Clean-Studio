# 02.03 — Missing Data Methods Reference (Clinical)

| Method | Assumption | Typical use | Notes |
|---|---|---|---|
| **MMRM** (mixed model for repeated measures; unstructured covariance) | MAR | Continuous longitudinal endpoints, hypothetical strategy | No explicit imputation; uses all observed data; specify covariance structure and fallback (if unstructured fails to converge) in the SAP. `SAS PROC MIXED`, R `mmrm` package |
| **Multiple imputation (MI)** | MAR (by default) | Any endpoint; flexible | Include treatment, baseline, auxiliary variables; impute by arm when appropriate; m sufficiently large (often 50–1000 in regulatory work for stability); Rubin's rules. SAS `PROC MI`/`MIANALYZE`, R `mice` |
| **Reference-based MI** (jump to reference, copy reference, copy increments in reference) | Post-discontinuation behaviour resembles the reference arm | Treatment-policy estimands; often considered conservative | R `rbmi`, SAS macros (e.g., the "five macros" / DIA working group) |
| **Retrieved-dropout MI** | Off-treatment outcomes resemble those of observed off-treatment subjects | Treatment policy with retrieved data | Needs enough retrieved dropouts |
| **Delta-adjusted MI / tipping point** | MNAR departures | Sensitivity analysis | Shift imputed values by δ in the active arm (or both); find the δ at which significance is lost; judge clinical plausibility |
| **Pattern-mixture models** | Explicit MNAR by pattern | Sensitivity | Assumptions must be clinically justified |
| **Selection models** | Joint model of outcome and dropout | Sensitivity | Sensitive to distributional assumptions |
| **Inverse probability weighting (IPW)** | MAR given modeled predictors of dropout | Observational, also trials | Unstable with extreme weights; truncate/stabilize |
| **Non-responder imputation (NRI)** | Composite strategy | Binary responder endpoints | Missing/ICE = non-response. Conceptually a composite strategy, not "imputation" |
| **LOCF / BOCF** | Strong, rarely plausible | Historically common | Not recommended as primary (NRC 2010 report; regulatory guidance). Can bias in either direction; underestimates variability |
| **Worst-case / best-case** | Bounds | Sensitivity for small amounts of missingness | Very conservative |
| **Complete-case** | MCAR (or covariate-dependent missingness for regression) | Rarely primary | Report as sensitivity |

## Survival / time-to-event
- Censoring is **not** missing data. Define censoring rules in the SAP (last known alive date, last adequate assessment for PFS, etc.).
- Informative censoring sensitivity: censor-at-ICE vs treat-as-event, IPCW, tipping-point approaches.
- Clean dates carefully: event date ≤ death date ≤ last contact date logic; no events after data cutoff.

## Binary/categorical
- MI with logistic models; or NRI under the composite strategy; tipping point over the number of imputed responders per arm.
