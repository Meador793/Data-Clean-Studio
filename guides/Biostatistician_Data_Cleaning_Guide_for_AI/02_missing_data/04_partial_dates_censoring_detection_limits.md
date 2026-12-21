# 02.04 — Partial Dates, Censoring & Detection Limits

## Partial dates
Store the collected value as-is (SDTM `--DTC` allows ISO 8601 partial dates such as `2025-03` or `2025`). Impute only in ADaM per the SAP, with imputation flags.

### Typical conventions (check your SAP; conservative toward treatment-emergence)
| Date | Missing day | Missing day + month | Constraints |
|---|---|---|---|
| AE start | 1st of the month; but if month/year = first dose month/year, use the first dose date | Jan 1; but if year = first-dose year, use the first dose date | Not after the AE end date; not before birth |
| AE end | Last day of the month | Dec 31 | Not after death or last contact / data cutoff |
| Conmed start | 1st of the month (or per the prior/concomitant determination rule) | Jan 1 | Choose conservatively so meds are counted as concomitant when uncertain |
| Conmed end | Last day of the month | Dec 31 | Cap at last contact |
| Diagnosis date (medical history) | 15th / mid-month (some SAPs) | July 1 | Used for durations only |
Flags: ADaM `ASTDTF`/`AENDTF` (`D`, `M`, `Y` = level imputed), time flags `ATMF`.
Completely missing start dates for AEs: usually assume treatment-emergent (conservative) per SAP.

## Censored values
- Time-to-event: right censoring handled by survival methods.
- Interval censoring (event found at a scheduled visit): consider interval-censored methods in sensitivity analyses.

## Below/above limit of detection/quantification (LOD/LLOQ/ULOQ)
| % below limit | Approaches |
|---|---|
| Small (< ~15%) | Substitution: LOD/2 or LOD/√2 (Hornung & Reed), with flags. Simple but biased for variance |
| Moderate | Maximum likelihood for censored data (Tobit), MI from a truncated distribution, Kaplan–Meier/ROS (regression on order statistics) for environmental/biomarker data |
| Large (> ~50%) | Analyze as detect/non-detect (binary) or use nonparametric methods |
- PK concentrations below LLOQ: follow PK conventions (e.g., BLQ pre-dose = 0; BLQ after Cmax often treated as missing for NCA). Define these in the PK analysis plan.
- Never treat "<0.5" as missing or as 0.5 without a rule. Parse the qualifier into a separate column (`LBSTRESC` vs `LBSTRESN` + censor flag).
