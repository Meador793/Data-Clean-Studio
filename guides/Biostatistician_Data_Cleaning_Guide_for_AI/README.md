# Biostatistician — Data Cleaning Guide for AI

> **Purpose:** Guide an AI agent preparing clinical trial, observational (EHR/claims/registry), and laboratory data for statistical analysis, where cleaning decisions can change regulatory conclusions and patient-relevant findings.

## What's different in biostatistics
1. **Pre-specification:** cleaning and missing-data handling for primary/secondary endpoints are defined in the **protocol, Statistical Analysis Plan (SAP), and Data Management Plan (DMP)** before unblinding. An agent must follow them, not improvise.
2. **Source data is sacred:** clinical data is corrected through **queries to sites** in the EDC system, not edited by analysts.
3. **Missing data is framed by estimands** (ICH E9(R1)): what you do with missing data depends on the precise treatment effect question.
4. **Standards:** CDISC (CDASH → SDTM → ADaM), MedDRA, WHODrug, LOINC, UCUM, CTCAE.
5. **Regulation:** ICH E6 (GCP), E9/E9(R1), 21 CFR Part 11 (electronic records), HIPAA/GDPR for patient data.

## Folder map
| Path | Decides |
|---|---|
| `00_agent_operating_rules.md` | Blinding, pre-specification, source-data integrity, privacy |
| `01_clinical_data_landscape.md` | Data sources, grain, CDISC flow |
| `02_missing_data/01_estimands_and_intercurrent_events.md` | Missingness through the estimand framework |
| `02_missing_data/02_missing_data_decision_tree.md` | **Master decision tree** for clinical missing data |
| `02_missing_data/03_methods_reference.md` | MMRM, MI, reference-based MI, tipping point, IPW, LOCF and its problems |
| `02_missing_data/04_partial_dates_censoring_detection_limits.md` | Partial dates, censoring, below-LOD values |
| `03_duplicates_subjects_and_records.md` | Duplicate subjects, re-screened subjects, repeated measures, duplicate AEs |
| `04_outliers_plausibility_lab_data.md` | Biological plausibility, units, reference ranges, CTCAE |
| `05_coding_and_standardization.md` | MedDRA, WHODrug, units (UCUM), visit windowing |
| `06_observational_rwd_ehr_claims.md` | Real-world data cleaning: phenotypes, confounders, immortal time |
| `07_data_review_query_and_lock.md` | Blinded data review, query management, database lock |
| `templates/` | SAP missing-data section, query log, derivation spec, data handling report |
