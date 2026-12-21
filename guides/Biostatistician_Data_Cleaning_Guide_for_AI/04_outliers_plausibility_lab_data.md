# 04 — Outliers, Plausibility & Lab Data

## Biological plausibility (hard limits → query, not delete)
| Parameter | Implausible examples | Likely cause |
|---|---|---|
| Height | < 50 cm adult; 1.75 recorded as cm | Unit (m vs cm) |
| Weight | 70 → 154 jump between visits | lb vs kg |
| Temperature | 98.6 in a °C field | °F |
| Heart rate | 0 or 300 | Entry error |
| Glucose | 5.5 among values ~100 | mmol/L vs mg/dL (factor ≈ 18) |
| Creatinine | 88 vs 1.0 | µmol/L vs mg/dL (factor ≈ 88.4) |
| Hemoglobin | 140 vs 14 | g/L vs g/dL |
| Age | Doesn't match DOB and visit date | Derivation/entry error |
→ Raise a **query**. In the analysis datasets, use the corrected value once resolved. Never silently convert without confirming the unit.

## Unit standardization
- SDTM: `--ORRES`/`--ORRESU` (original), `--STRESC`/`--STRESN`/`--STRESU` (standardized). Conversion factors come from a validated conversion table (UCUM units, LOINC-based test identification).
- Local labs: map local reference ranges; standardize with normal-range normalization (e.g., × ULN) when combining labs.

## Statistical outliers in efficacy/safety analyses
- **Do not remove** statistical outliers from efficacy analyses unless pre-specified. Use robust methods or sensitivity analyses (with/without, nonparametric tests, transformations).
- Influential subjects: report a sensitivity analysis and investigate data quality at that site.
- Safety: extreme values are clinically important. Grade with **CTCAE** criteria and shift tables; flag potential Hy's Law cases (ALT/AST > 3×ULN and total bilirubin > 2×ULN).

## Site-level anomalies (risk-based monitoring)
- Unusually low variability, digit preference (values ending in 0/5), identical vitals across subjects, too-perfect visit timing → **potential data integrity/fabrication signals**. Use central statistical monitoring (ICH E6 risk-based quality management). Escalate, don't clean.
