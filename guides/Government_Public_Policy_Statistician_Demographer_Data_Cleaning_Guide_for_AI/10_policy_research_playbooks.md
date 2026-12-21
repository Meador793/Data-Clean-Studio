# 10 — Policy Research Playbooks

## A. Trend reporting (population, crime, poverty, uninsured rate)
1. Same universe, definition, geography vintage, and data vintage across years (or bridge).
2. Flag series breaks (survey redesigns, NIBRS transition, OMB race standards, the COVID-19 data-collection disruptions of 2020).
3. Test whether year-over-year changes are statistically significant using MOEs. For ACS, don't compare overlapping 5-year periods (e.g., 2018–2022 vs 2019–2023).

## B. Program evaluation (difference-in-differences, RD, matching)
- Define treated/comparison groups using pre-period data only.
- Attrition and nonresponse by arm: weight or bound (e.g., Lee bounds).
- Admin data definition changes coinciding with the program create spurious effects. Check.
- Pre-register analysis and cleaning rules when possible.

## C. Small-area estimation
- Direct estimates unstable → model-based estimates (e.g., Fay–Herriot area-level models, as used for Census SAIPE), MRP, or spatial smoothing.
- Report model-based estimates as such, with uncertainty.

## D. Population projections & forecasting
- Cohort-component with documented fertility, mortality, and migration assumptions; scenario ranges.
- Compare against prior projections' errors (track forecast accuracy).

## E. Public safety modeling
- See `08`: outcome choice, feedback loops, bias audits, human review.

## F. Funding formulas & official counts
- Exact replication of the statutory definition (data source, vintage, geography) matters more than "better" data. Don't substitute or clean beyond what the formula specifies, and document any deviation.
