# Data Governance — Data Cleaning Guide for AI

> **Purpose:** Govern **how** data gets cleaned across an organization, especially when AI agents do the cleaning. It defines the policies, standards, roles, approval tiers, quality metrics, and audit evidence that make cleaning consistent, compliant, and trustworthy.
>
> Role-specific guides (data science, accounting, biostatistics, and others) say *how to clean*. This guide says *who may clean what, under which rules, with what evidence*.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | Autonomy tiers: what an AI agent may change alone vs with approval vs never |
| `01_data_quality_dimensions_and_metrics.md` | DQ dimensions, how to measure them, and thresholds |
| `02_roles_ownership_raci.md` | Owners, stewards, custodians, and the agent: who decides each cleaning action |
| `03_enterprise_cleaning_standards.md` | Org-wide standards for nulls, duplicates, outliers, formats, and reference data |
| `04_master_data_and_golden_records.md` | MDM, survivorship governance, crosswalks |
| `05_privacy_security_compliance.md` | PII/PHI handling, minimization, erasure vs dedup, retention |
| `06_lineage_metadata_and_audit.md` | Evidence required so cleaning is explainable and reproducible |
| `07_ai_agent_governance.md` | Governing AI/LLM cleaning: inventory, evaluation, drift, human oversight |
| `08_issue_management_and_scorecards.md` | DQ issue lifecycle, root cause, scorecards, KPIs |
| `templates/` | DQ rule spec, data contract, issue ticket, cleaning change request, cleaning policy |

## Governing principles
1. **Fix at the source** whenever possible; downstream cleaning is a documented workaround with an expiry.
2. **One definition, one rule, many consumers:** shared cleaning rules are centrally defined and versioned, not re-invented per team.
3. **Fitness for purpose:** quality thresholds depend on the use (regulatory reporting ≠ exploratory analytics).
4. **Proportional control:** the more critical and sensitive the data, the more human approval and evidence a cleaning action requires.
5. **Transparency:** every consumer can see what was cleaned, how, and by whom (human or agent).
