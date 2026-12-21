# 05 — Privacy, Security & Compliance in Cleaning

## Principles
- **Minimization:** cleaning jobs read only the fields they need. Profile PII columns by aggregate statistics, not by dumping values.
- **Purpose limitation:** data cleaned for one purpose isn't reused for an incompatible purpose without review.
- **Protection follows the data:** masking/tags propagate to cleaned outputs (column tags, sensitivity labels, policy tags).

## PII discovery during cleaning
- Scan free-text and "misc" fields for PII (names, SSNs, card numbers, emails, phones, health info) with tools such as Microsoft Presidio, cloud DLP (Google Sensitive Data Protection, Amazon Macie), or Purview classifiers.
- PII found in an undeclared field → incident/issue; redact or tokenize in derived layers; classify the column.

## Regulatory interactions with cleaning
| Regulation | Cleaning implication |
|---|---|
| GDPR (EU/UK) | Right to erasure must work **across duplicates**: entity resolution must find all records of a person. Accuracy principle supports correction. Minimization limits enrichment. Special-category data needs extra controls |
| CCPA/CPRA (California) | Deletion and correction requests; honor opt-outs across merged records |
| HIPAA (US health) | PHI de-identification (Safe Harbor 18 identifiers or Expert Determination) before broader use; minimum necessary |
| PCI DSS | Card numbers never land in analytics; detect and purge PAN in free text |
| GLBA / banking secrecy rules | Customer financial info safeguards |
| SOX | Controls over cleaning that affects financial reporting; change management and evidence |
| BCBS 239 (banks) | Risk data accuracy, completeness, timeliness, adaptability; reconciliation and governance evidence |
| EU AI Act / NIST AI RMF | Data governance and quality obligations for AI systems (training data relevance, representativeness, error-freeness to the extent possible, bias examination) |

## Erasure vs dedup vs retention
- Dedup crosswalks are themselves personal data: include them in erasure and retention scopes.
- Backups/time travel: document how erasure applies (retention expiry, crypto-shredding).
- Quarantine tables contain raw (possibly PII) payloads: apply the same retention and access controls.

## External AI services
Only approved services, with a DPA/BAA where needed, no-training/no-retention terms, regional processing as required, and de-identification before sending Restricted data.
