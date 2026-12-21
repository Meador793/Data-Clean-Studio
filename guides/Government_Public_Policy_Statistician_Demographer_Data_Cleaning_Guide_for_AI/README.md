# Government & Public Policy (Statistician / Demographer) — Data Cleaning Guide for AI

> **Purpose:** Guide an AI agent cleaning data for **census and population tracking, opinion polls and surveys, policy research and program evaluation, and public safety modeling**, where outputs shape funding, representation, and policy, and where confidentiality is a legal duty.

## What's different in government & public policy data
1. **Published statistics carry legal and civic weight:** apportionment, funding formulas, and redistricting depend on them. Cleaning choices must be transparent, documented, and consistent over time.
2. **Surveys need weights:** a cleaned survey without correct weights and margins of error is wrong, however tidy it looks.
3. **Nonresponse is rarely random:** who doesn't answer (renters, young people, rural or non-English-speaking households) is correlated with what's measured.
4. **Geography changes:** tracts, districts, ZIP codes, and city limits move, so time series need crosswalks.
5. **Confidentiality is law:** Title 13 (Census), CIPSEA, Privacy Act, HIPAA, and FERPA. Cleaning must never increase disclosure risk.
6. **Equity:** cleaning decisions (dropping incomplete records, collapsing categories) can erase small populations. Check impact by subgroup.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | Confidentiality, transparency, subgroup-impact rules |
| `01_data_landscape.md` | Census, ACS, surveys, polls, administrative records, public safety data |
| `02_survey_nonresponse_missing_data_weighting.md` | **Decision tree**: unit vs item nonresponse, imputation, weighting, MOEs |
| `03_census_and_population_data.md` | Coverage errors, duplicate enumeration, age heaping, imputation, population estimates |
| `04_opinion_polls.md` | Likely-voter screens, weighting, house effects, poll aggregation, MRP |
| `05_administrative_records_linkage_dedup.md` | Record linkage, duplicates across programs, admin-data quirks |
| `06_geography_boundaries_crosswalks.md` | Boundary changes, ZIP vs ZCTA, geocoding, small areas |
| `07_race_ethnicity_and_demographic_coding.md` | OMB standards, multiracial coding, bridging, sex/gender, age |
| `08_public_safety_data.md` | Crime/UCR/NIBRS, 911/CAD, use-of-force data, modeling bias |
| `09_confidentiality_disclosure_avoidance.md` | Suppression, noise, differential privacy, small cells |
| `10_policy_research_playbooks.md` | Program evaluation, small-area estimation, trends, forecasting |
| `templates/` | Methodology note, data quality profile, disclosure review checklist, cleaning log |
