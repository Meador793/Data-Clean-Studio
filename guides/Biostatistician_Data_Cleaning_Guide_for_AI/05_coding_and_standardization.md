# 05 — Coding & Standardization

## Medical coding
| Data | Dictionary | Notes |
|---|---|---|
| Adverse events, medical history | **MedDRA** (LLT → PT → HLT → HLGT → SOC) | Code to the LLT; analyze at PT/SOC; record the MedDRA version; re-code on version upgrades per plan |
| Medications | **WHODrug Global** (ATC classification) | Free-text names, brand vs generic, combination products |
| Lab tests | LOINC (and CDISC controlled terminology `LBTESTCD`) | Map local test names |
| Procedures, diagnoses (RWD) | ICD-10-CM/PCS, CPT/HCPCS, SNOMED CT | Code-list versioning by date |

### AI-assisted coding pattern
- Autocoder (exact/synonym match to the dictionary) → embedding/LLM suggestions with confidence for the residue → **medical coder review and approval** → approved verbatim→code mappings reused (synonym list).
- Never let AI finalize coding of AEs that may be SAEs or AEs of special interest without coder/medical review.
- Keep the verbatim term (`AETERM`) unchanged; the coded term goes to `AEDECOD`.

## CDISC controlled terminology
Map collected values to CDISC CT codelists (e.g., `SEX`: M/F/U/UNDIFFERENTIATED; `RACE`; `ETHNIC`; `ROUTE`; units). Non-matching values → query or sponsor-defined extension, documented.

## Visit windowing
- Map actual study days (`ADY`, relative to the first dose: Day 1 = first dose, no Day 0) to analysis visits (`AVISIT`) using windows defined in the SAP (e.g., Week 4 = Days 22–35).
- Multiple values in a window: pick per the SAP rule (closest to target, latest, worst) and flag the chosen record.
- Out-of-window values: excluded from by-visit analyses (still listed), unless the SAP says otherwise.

## Derived variables
Change from baseline: define baseline (last non-missing value **on or before** the first dose, per SAP), `CHG = AVAL - BASE`, `PCHG = 100 * CHG / BASE` (undefined when BASE = 0).
