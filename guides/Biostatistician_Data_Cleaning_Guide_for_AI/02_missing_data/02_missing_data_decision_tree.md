# 02.02 — Clinical Missing Data Decision Tree

```
Missing value in a clinical/biomedical dataset
│
├─ Q0. Is it truly missing, or a data-management issue?
│     Not entered yet / pending query / vendor transfer gap / visit not yet due
│        → data management action (query, reconciliation). Not an analysis decision.
│
├─ Q1. Is it STRUCTURAL / not applicable?
│     (pregnancy test for males, ECG not scheduled at that visit, item skipped by design)
│        → not missing. Leave as N/A; ensure visit schedule logic reflects it.
│
├─ Q2. Is it a DATE (partial)?           → 04_partial_dates… (convention per SAP; flag)
├─ Q3. Is it CENSORED (below LOD, time-to-event)? → 04_partial_dates_censoring…
│
├─ Q4. Is it the PRIMARY/KEY SECONDARY ENDPOINT?
│     YES → follow SAP exactly:
│           1. Apply ICE strategy (02.01): set composite outcomes, exclude post-ICE data
│              for hypothetical strategy, include retrieved data for treatment policy.
│           2. Main analysis under stated assumption (commonly MAR via MMRM or MI;
│              or reference-based MI for treatment policy).
│           3. Sensitivity analyses: tipping point / delta-adjusted MI / reference-based
│              alternatives / pattern-mixture. Report how conclusions change.
│           4. NOT acceptable as primary unless justified: LOCF, BOCF, complete-case.
│     NO ↓
│
├─ Q5. Is it a BASELINE COVARIATE?
│     Randomized trial: missing baseline covariates → simple single imputation (e.g., mean
│       or missing-indicator) is acceptable for adjustment because randomization makes
│       covariates independent of treatment (per SAP). Never use post-baseline info.
│     Observational study: confounder missingness biases effect estimates → MI including
│       exposure, outcome, and auxiliaries; consider missingness mechanism carefully.
│
├─ Q6. Is it a SAFETY variable? (AE, labs, vitals)
│     Safety summaries typically use observed data (no imputation), except date
│       imputation for treatment-emergence determination and worst-case conventions
│       stated in the SAP. Report the number of subjects with data at each visit.
│
├─ Q7. Is it a PRO / questionnaire item?
│     Follow the instrument's scoring manual (e.g., prorate a scale score if ≥ 50% of items
│       answered, if the instrument permits). Item-level MI if the SAP allows.
│
└─ Q8. Exploratory/observational analyses
      Use the general framework (MCAR/MAR/MNAR; MI; IPW) with sensitivity analyses,
      labeled exploratory.
```

## Diagnostics to always produce
- Missingness by visit and arm (by the unblinded team or after unblinding).
- Reasons for discontinuation by arm.
- Pattern plots (monotone vs intermittent).
- Comparison of baseline characteristics: completers vs dropouts.
- Time to discontinuation curves by arm.
