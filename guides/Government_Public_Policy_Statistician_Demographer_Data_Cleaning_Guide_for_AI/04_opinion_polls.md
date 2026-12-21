# 04 — Opinion Polls

## Respondent-level cleaning
| Issue | Detection | Handling |
|---|---|---|
| Speeders | Completion time < ~1/3 of the median | Exclude per pre-specified rule |
| Straightliners | Identical answers across a grid | Flag; exclude if combined with other quality failures |
| Attention-check failures | Failed embedded checks | Exclude per rule |
| Bots / fraud (opt-in online panels) | Duplicate IPs/devices, impossible answers, gibberish open-ends, duplicate free text | Exclude; report the share removed |
| Duplicate respondents | Same panelist via multiple sources | Dedup by panel/device IDs |
| Inconsistent answers | Age 19 with 30 years of employment | Edit or exclude per rule |
Pre-specify quality rules **before** looking at the toplines, and apply them identically across waves.

## Weighting polls
- Weight to population benchmarks: age, sex, race/ethnicity, education (critical; under-weighting education was a key factor in some 2016 US state-poll errors), region, and sometimes past vote or party ID (controversial: document the choice).
- Raking (iterative proportional fitting) with weight trimming; report the design effect and effective sample size.
- Margin of error must reflect the design effect: MOE ≈ 1.96 × √(deff × p(1−p)/n).

## Likely voters
Likely-voter models (screens or probability weights from vote history, intention, and enthusiasm) change results. Publish both registered-voter and likely-voter results where possible, and document the model.

## "Don't know" / undecided
Keep DK as a substantive category. Allocation of undecideds is an analytic assumption, presented separately.

## Poll aggregation
- Adjust for house effects, mode, population (adults / registered / likely), and recency.
- Dedup: the same poll reported by multiple outlets, or tracking polls with overlapping fieldwork (count overlapping samples carefully).
- Weight by sample size and pollster quality using a published method.

## MRP (multilevel regression and post-stratification)
For small-area opinion estimates: model responses with demographic and geographic predictors, then post-stratify to census cells. Validate against known benchmarks and report uncertainty.
