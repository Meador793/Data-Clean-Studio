# 02 — Roles, Ownership & RACI

| Role | Responsibility in cleaning |
|---|---|
| **Data owner** (business executive) | Accountable for data in a domain; approves quality thresholds and high-impact rules (imputation policy, survivorship) |
| **Data steward** (business/domain SME) | Defines rules, reviews exceptions, approves merges and mappings, triages DQ issues |
| **Data custodian / engineer** | Implements rules in pipelines, maintains tests, runs quarantine |
| **Data governance office / council** | Sets policies and standards, arbitrates conflicts, monitors compliance |
| **Privacy / security officer** | Approves handling of PII/PHI, external AI use, retention |
| **Data consumer** (analyst/data scientist) | Applies analysis-specific cleaning in their own layer; reports issues |
| **AI cleaning agent** | Executes approved rules; proposes new rules/mappings; never self-approves |
| **Internal audit / model risk** | Independently tests that controls and AI agents operate as designed |

## RACI for common actions
| Action | Owner | Steward | Engineer | Gov office | Privacy | Agent |
|---|---|---|---|---|---|---|
| Define a DQ rule for a CDE | A | R | C | C | C | C (proposes) |
| Implement the rule in the pipeline | I | C | R/A | I | — | R (if automated) |
| Approve a fuzzy-match threshold | A | R | C | I | C (if PII) | C |
| Approve an entity merge (Tier 1) | A | R | I | I | — | Proposes |
| Approve an imputation method | A | R | C | C | — | Proposes |
| Approve external AI use on data | C | C | C | A | R | — |
| Resolve a DQ issue at the source | A | R | R | I | — | I |
| Change a reference-data code list | A | R | C | I | — | Proposes |
