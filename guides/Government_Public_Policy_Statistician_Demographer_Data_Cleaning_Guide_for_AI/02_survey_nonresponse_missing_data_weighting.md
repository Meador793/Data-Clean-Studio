# 02 — Survey Nonresponse, Missing Data & Weighting

## Decision tree
```
Missing information in survey / census data
│
├─ UNIT nonresponse (whole household/person didn't respond)?
│     → NOT handled by deleting or imputing rows. Handle with WEIGHTING:
│        1. Base (design) weights = 1 / probability of selection
│        2. Nonresponse adjustment: weighting-class or response-propensity
│           adjustment using frame variables known for respondents and nonrespondents
│        3. Calibration (post-stratification / raking) to trusted control totals
│           (e.g., census population estimates by age × sex × race/ethnicity × geography)
│        4. Trim extreme weights; check the design effect (Kish: 1 + CV² of weights)
│     → Census-style operations: nonresponse follow-up, proxy responses,
│        administrative records, then COUNT IMPUTATION as a last resort (documented).
│
├─ ITEM nonresponse (respondent skipped a question)?
│   ├─ Skip pattern / not in universe?  → structural N/A (keep a universe flag); not missing
│   ├─ "Don't know" / "Refused"?        → keep as substantive codes for opinion items
│   │                                     (DK is an answer in polls); for factual items
│   │                                     (income, age) treat as missing → impute
│   ├─ Factual item, missing             → IMPUTE with the agency's method:
│   │                                     hot-deck (sequential or hierarchical, within
│   │                                     imputation classes), model-based, or multiple
│   │                                     imputation; SET ALLOCATION/IMPUTATION FLAGS
│   └─ Edit failure (inconsistent answers) → edit rules (Fellegi–Holt minimal change
│                                          principle), then impute the edited fields
│
├─ PARTIAL interview / breakoff?
│     → Classify per AAPOR rules (complete / partial / breakoff); use partials if past
│       the agency's sufficiency threshold
│
└─ Using public-use microdata as an analyst?
      → Use the provided weights and imputation flags; don't re-impute without reason;
        run a sensitivity analysis excluding imputed values for key variables
```

## Why complete-case analysis fails here
Nonrespondents differ systematically (MAR at best, often MNAR). Dropping them shifts estimates toward easier-to-reach groups. Weighting adjusts only for the variables in the adjustment, so report residual nonresponse bias risk.

## Response rates & nonresponse bias
- Compute rates with AAPOR Standard Definitions (RR1–RR6, cooperation, refusal, contact rates). State which one.
- A low response rate doesn't automatically mean bias, and a high one doesn't guarantee its absence. Run a **nonresponse bias analysis** (compare respondents to frame data, early vs late respondents, follow-up subsamples).

## Variance estimation
- Use the design: Taylor series linearization with strata/PSUs, or replicate weights (ACS: 80 successive-difference replicate weights; others use JK/BRR). Tools: R `survey`/`srvyr`, Stata `svy`, SAS `PROC SURVEY*`, Python `samplics`.
- Converting ACS 90% MOE to SE: SE = MOE / 1.645. Derived estimates (sums, ratios) need approximation formulas or replicate weights.
- Reliability flags: CV = SE / estimate; e.g., CV > 30% → "use with caution" or suppress (agency standards vary).

## Topcoding & bottom-coding
Income and age are topcoded in public files for confidentiality. Don't treat topcoded values as exact. Use the provided replacement values or methods appropriate for censored data.
