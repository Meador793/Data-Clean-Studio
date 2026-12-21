# 06 — Observational / Real-World Data (EHR, Claims, Registries)

## Unique RWD problems
| Problem | Explanation | Handling |
|---|---|---|
| **Missing ≠ absent** | No diagnosis code doesn't mean no disease | Phenotype algorithms with validated sensitivity/PPV; sensitivity analyses |
| **Informative presence** | Sicker patients have more measurements | Model visit intensity; don't treat measurement frequency as random |
| **Confounder missingness** (smoking, BMI, lab values) | Often MAR at best | MI with outcome + exposure + auxiliaries; missing-indicator method is biased for confounders in most settings |
| **Immortal time bias** | Misaligned time zero for exposure | Target trial emulation: align eligibility, treatment assignment, and time zero |
| **Coding changes** | ICD-9 → ICD-10 (US: Oct 2015), local code changes | Crosswalks (GEMs) and time-period sensitivity |
| **Duplicate patients across systems** | Multiple MRNs; record linkage | Probabilistic linkage (privacy-preserving tokens); report linkage quality |
| **Enrollment gaps (claims)** | Not observable outside coverage | Require continuous enrollment windows; censor at disenrollment |
| **Lab units/ranges vary by site** | Different assays | Standardize to UCUM; normalize; flag site |
| **Data lag / incomplete recent data** | Claims run-out | Exclude the most recent months or adjust |

## Target trial emulation checklist (cleaning side)
- [ ] Eligibility at time zero using only prior data
- [ ] Washout/lookback windows defined
- [ ] Exposure definition (new users vs prevalent users)
- [ ] Outcome definition (validated code lists)
- [ ] Censoring events (disenrollment, death, switching)
- [ ] Missing confounder strategy + sensitivity

## Privacy
De-identified data use agreements often prohibit re-identification and certain linkages. Dates may be shifted per patient. Keep intervals, not absolute dates.
