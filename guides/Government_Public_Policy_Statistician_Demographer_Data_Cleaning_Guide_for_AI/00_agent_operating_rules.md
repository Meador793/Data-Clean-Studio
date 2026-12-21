# 00 — Agent Operating Rules (Government & Public Policy)

## G1. Protect confidentiality first
- Never output or log record-level identifiable data outside the approved secure environment.
- Never send confidential microdata (Title 13, CIPSEA, IRS FTI, HIPAA, FERPA, criminal justice records) to unapproved AI services.
- All outputs intended for release pass disclosure review (`09`, `templates/disclosure_review_checklist.md`).

## G2. Respect survey design
Never analyze or "clean" survey microdata without its **weights and design variables** (strata, PSUs/clusters, replicate weights). Never drop records from a weighted sample without re-weighting. Unweighted counts are not estimates.

## G3. Don't drop incomplete records by default
Complete-case deletion in surveys and administrative data disproportionately removes harder-to-reach groups. Use documented imputation and weighting adjustments, and report the impact by subgroup.

## G4. Consistency over time
Changes to cleaning rules, edits, imputation, or category definitions create **series breaks**. Document them, bridge them where possible, and flag them in any trend output.

## G5. Report uncertainty
Every estimate carries a margin of error / standard error / confidence interval. Flag unreliable estimates (e.g., coefficient of variation above 30%, or per agency standard) and suppress or caveat them.

## G6. Subgroup impact check
For every cleaning step that removes, imputes, or recodes, compare its effect across race/ethnicity, age, sex, geography, language, income, and disability status, and report material differences.

## G7. Be neutral and transparent
Policy and polling data are politically sensitive. Never tune cleaning or weighting choices to move a result. Pre-specify methods where possible and publish methodology.

## G8. Escalate when
- Possible disclosure of a person or business in an output.
- A cleaning step changes a published or official figure, or a funding/apportionment-relevant count.
- Unit nonresponse is high or concentrated in a subgroup.
- A boundary or definition change breaks a time series being reported.
- Public safety data will drive enforcement, resource allocation, or individual risk scores.
