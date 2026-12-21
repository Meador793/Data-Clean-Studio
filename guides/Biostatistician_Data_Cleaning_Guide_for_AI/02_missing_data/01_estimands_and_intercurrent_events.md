# 02.01 — Estimands & Intercurrent Events (ICH E9(R1))

Before handling any missing outcome, define **what effect is being estimated**. The same missing value can be handled in opposite ways depending on the estimand.

## Estimand attributes
1. Treatment (and comparator)
2. Population
3. Variable (endpoint)
4. **Intercurrent events (ICEs)** and the strategy for each
5. Population-level summary (difference in means, hazard ratio, odds ratio, …)

## Intercurrent events vs missing data
- **ICE:** an event after randomization that affects the interpretation or existence of outcome measurements (treatment discontinuation, rescue medication, switching, death).
- **Missing data:** data that would be meaningful for the estimand but were not collected.
> Data collected after treatment discontinuation are **not** missing under a treatment-policy strategy; they should be collected ("retrieved dropouts") and used.

## Strategies for ICEs and what they imply for cleaning
| Strategy | Question | Data handling implication |
|---|---|---|
| **Treatment policy** | Effect regardless of the ICE | Use all observed outcomes, including post-discontinuation; missing values need assumptions about off-treatment outcomes (e.g., retrieved-dropout or reference-based MI) |
| **Hypothetical** | Effect if the ICE had not happened (e.g., no rescue) | Post-ICE data are excluded/set to missing, then modeled under MAR (MMRM/MI) using pre-ICE data |
| **Composite** | ICE is part of the outcome (e.g., discontinuation = failure) | ICE → outcome value (non-responder); **not** missing |
| **While on treatment** | Effect while on treatment | Use data up to the ICE |
| **Principal stratum** | Effect in the subpopulation where the ICE wouldn't occur | Specialized causal methods |

## Agent checklist
- [ ] Identify the estimand and ICE strategies from the SAP for each endpoint.
- [ ] Derive ICE flags/dates (discontinuation, rescue, death) **before** any imputation.
- [ ] Classify each missing outcome: missing due to ICE (handled by strategy) vs truly missing (needs an assumption).
- [ ] Apply the pre-specified main estimator and sensitivity analyses that target the **same** estimand.
