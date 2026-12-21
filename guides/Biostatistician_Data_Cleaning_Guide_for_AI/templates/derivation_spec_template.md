# ADaM Derivation Specification (excerpt)

| Dataset | Variable | Label | Type | Source / derivation | Imputation flag | SAP ref |
|---|---|---|---|---|---|---|
| ADSL | TRTSDT | First dose date | Num (date) | Earliest EX.EXSTDTC with dose > 0 | — | 9.1 |
| ADAE | ASTDT | Analysis start date | Num (date) | AE.AESTDTC with partial date rules §X.5 | ASTDTF | X.5 |
| ADAE | TRTEMFL | Treatment-emergent flag | Char | ASTDT ≥ TRTSDT and ≤ TRTEDT + 30 | — | 10.2 |
| ADLB | ANL01FL | Analysis record flag | Char | Per visit: closest to target day within window; ties → later | — | X.8 |
| ADEFF | DTYPE | Derivation type | Char | e.g., "MI", "NRI" for imputed records | — | X.2 |
