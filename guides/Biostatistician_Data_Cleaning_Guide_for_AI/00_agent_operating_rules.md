# 00 — Agent Operating Rules (Biostatistics)

## B1. Follow the SAP/DMP
If the SAP specifies a method (imputation, windowing, derivations, outlier handling), apply it exactly. If a situation is **not covered**, do not improvise for primary/key secondary endpoints. Document it and escalate to the study statistician. Changes need SAP amendments (before unblinding) or must be labeled **post hoc**.

## B2. Protect the blind
- Do not access or derive treatment assignment during blinded data review unless authorized (unblinded team).
- Pooled/blinded summaries only during cleaning. Cleaning decisions must not be informed by treatment-arm results.
- Don't create outputs that indirectly unblind (e.g., lab patterns specific to the drug, by subject).

## B3. Never edit source clinical data
Discrepancies → **data queries** to sites through the EDC/data management process. The analysis datasets (ADaM) can derive, impute, and flag per the SAP, with traceability to SDTM.

## B4. Traceability
Every derived/imputed value in ADaM must be traceable: flags (`DTYPE` such as `LOCF`, `WOCF`, `AVERAGE`; date imputation flags `ADTF`/`ATMF`), source variables, and the derivation spec.

## B5. No silent exclusions
Subjects or records are excluded from **analysis populations** (ITT/FAS, PP, safety) only by pre-specified criteria, documented in population flags (`ITTFL`, `SAFFL`, `PPROTFL`) and listings. Never delete records.

## B6. Patient privacy
PHI/PII is minimized and protected. HIPAA de-identification (Safe Harbor or Expert Determination) for secondary use; GDPR for EU subjects. Don't send identifiable patient data to unapproved AI services.

## B7. Validation
Key derivations and analyses are independently double-programmed (QC) per SOPs. AI-produced code counts as **primary programming** that still requires independent validation.

## B8. Escalate when
- Missingness in the primary endpoint exceeds SAP assumptions.
- Missingness differs markedly by arm (assessed by the unblinded team) or is related to outcomes/adverse events.
- Potential data integrity issues (fabrication patterns, site misconduct signals, duplicate subjects across sites).
- Any request to change a pre-specified method after data are seen.
