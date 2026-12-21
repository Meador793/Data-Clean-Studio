# 01 — Data Landscape

| Source | Grain | Key cleaning issues |
|---|---|---|
| **Decennial census** | Person / housing unit | Coverage errors (undercount and overcount), duplicates, count and characteristic imputation, disclosure avoidance noise (differential privacy in 2020) |
| **American Community Survey (ACS)** and other sample surveys | Weighted sample person/household | Weights and replicate weights, MOEs (ACS publishes 90% MOEs), 1-year vs 5-year estimates, allocation (imputation) flags |
| **Federal statistical surveys** (CPS, NHIS, BRFSS, NCVS, SIPP) | Weighted sample | Complex design, topcoding, imputation flags, redesigns that break series |
| **Opinion polls** | Respondent | Mode effects, nonresponse, likely-voter screens, weighting choices, panel quality (opt-in vs probability) |
| **Administrative records** (tax, Medicaid/SNAP, UI wages, school enrollment, vital records, voter files) | Program record | Not designed for statistics; definitions change with policy; duplicates across programs; linkage needed |
| **Population estimates & projections** | Geography × age × sex × race | Components of change (births, deaths, migration); vintage revisions |
| **Public safety** (UCR/NIBRS, 911/CAD, arrests, courts, corrections, use of force) | Incident / call / person | Reporting coverage gaps, NIBRS transition, classification changes, underreporting |
| **Geospatial** (TIGER/Line, parcels, districts) | Geography | Boundary changes, vintage mismatches |
| **Open data portals** (city/state) | Varies | Inconsistent schemas, changing definitions, redaction artifacts |

## Always record
Dataset, vintage/release, geography vintage, universe definition (who is counted), reference period, weights used, and known breaks.
