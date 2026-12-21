# 01 — Clinical Data Landscape

## Data flow
```
Sites → EDC (CRFs, CDASH) + external vendors (central lab, ECG, imaging, ePRO, IxRS/randomization, PK)
      → Data management cleaning (edit checks, queries, reconciliation, coding)
      → SDTM (tabulation: DM, AE, CM, LB, VS, EX, DS, MH, …)
      → ADaM (analysis: ADSL, ADAE, ADLB, ADTTE, BDS datasets)
      → TLFs (tables, listings, figures) → CSR / submission
```

## Grain by domain
| Domain | Grain | Common mess |
|---|---|---|
| DM / ADSL | One row per subject | Re-screened subjects with new IDs; inconsistent birth dates/ages |
| AE | One row per AE episode | Duplicate entries; onset/stop partial dates; ongoing AEs; uncoded terms |
| CM (conmeds) | Medication record | Free-text drug names; partial dates; dosage units |
| LB (labs) | Subject × visit × test × time | Unit differences; local vs central labs; below-LOD; hemolyzed samples; repeats |
| VS (vitals) | Subject × visit × parameter × time | Unit errors (lb/kg, °F/°C); position (sitting/standing) |
| EX (exposure) | Dosing record | Missed doses; overlapping records |
| DS (disposition) | Subject milestone | Discontinuation reasons coded inconsistently |
| ePRO | Subject × item × time | Partial questionnaires; device time zones |

## External data reconciliation
- Central lab, randomization (IxRS), safety database (SAE reconciliation between clinical DB and pharmacovigilance DB), PK sample tracking: **reconcile keys and counts** before analysis.
