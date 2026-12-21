# 07 — Race, Ethnicity & Demographic Coding

## Race and ethnicity (US federal standards)
- OMB Statistical Policy Directive No. 15 was revised in March 2024: a **combined race/ethnicity question**, a new **Middle Eastern or North African (MENA)** category, and more detailed categories by default. Federal agencies have until 2029 to comply, so expect a mix of old and new formats across sources and years.
- Keep the **collected** responses (including multiple selections and write-ins) and derive analysis categories through documented rules.
- **Multiracial responses:** don't force into one race. Options: "Two or more races" category, "alone or in combination" counts (sum exceeds 100%), or bridging methods for comparisons with single-race historical data (e.g., NCHS bridged-race methods). State which.
- Write-ins: code with Census code lists; LLM-assisted coding is acceptable only as proposals reviewed against the code list.
- **Never impute race/ethnicity from names or geography for individual-level decisions.** Methods like BISG (Bayesian Improved Surname Geocoding) are used for aggregate disparity analysis (e.g., fair lending) and must be labeled as estimates with known error rates.
- "Unknown" or "Declined" race in admin data is often non-random. Report its share by program and site.

## Sex and gender
Distinguish sex assigned at birth, current gender identity, and administrative sex markers. Follow the source's definitions and current agency guidance. Don't merge distinct concepts.

## Age
Compute age as of the survey reference date, not the processing date. Check age heaping (`03`). Use standard age groups for comparability (or the funding formula's groups).

## Language, disability, veteran status
Standard question sets (e.g., ACS language items; the Washington Group short set for disability). Different instruments aren't comparable. Don't harmonize silently.

## Collapsing categories
Collapsing small groups into "Other" can erase communities (e.g., American Indian/Alaska Native, Native Hawaiian/Pacific Islander). Prefer pooling years or geographies, or suppression with notes, over collapsing, and document the choice.
