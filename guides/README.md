# Data Cleaning Guides for AI — Role Library

Ten self-contained folders. Each one can be attached on its own to an AI agent's context (or a Claude Project / custom GPT / agent knowledge base) and works without the others.

| Folder | For | Core focus |
|---|---|---|
| `Data_Scientist_Analyst_Data_Cleaning_Guide_for_AI` | Data scientists, ML engineers, analysts | Master decision trees for missing values (MCAR/MAR/MNAR → KNN, MICE, indicators, tree-native), duplicates by analysis type, outliers, leakage |
| `ML_Engineer_Data_Drift_Data_Cleaning_Guide_for_AI` | ML engineers running production models | Messy data that drifts every few weeks: quality drift vs real drift, detection metrics, triage tree, retraining runbook |
| `Data_Warehouse_Cleaning_Guide_for_Data_Engineers` | Data engineers | In-warehouse cleaning on Databricks, Snowflake, BigQuery, Fabric, Redshift, Athena, EMR: syntax crosswalk, idempotent dedup, quarantine, contracts, in-warehouse AI |
| `Accountant_Controller_Data_Cleaning_Guide_for_AI` | Accountants, controllers | Never impute or edit books; duplicate payments; reconciliation; JE testing; close checklist |
| `Data_Governance_Data_Cleaning_Guide_for_AI` | Governance leads, stewards | Autonomy tiers for AI agents, DQ dimensions, enterprise standards, MDM, privacy, audit |
| `Biostatistician_Data_Cleaning_Guide_for_AI` | Biostatisticians, clinical programmers | Estimands (ICH E9(R1)), MMRM/MI/reference-based/tipping point, partial dates, LOD, CDISC, RWD |
| `Quantitative_Analyst_Banking_Data_Cleaning_Guide_for_AI` | Quants (banking/markets) | Point-in-time, survivorship, corporate actions, bad ticks vs fat tails, risk data |
| `Ecommerce_Supply_Chain_Analyst_Data_Cleaning_Guide_for_AI` | Ecommerce & supply chain analysts | Censored demand vs true zeros, UoM, split shipments, carrier events, inventory reconciliation |
| `Government_Public_Policy_Statistician_Demographer_Data_Cleaning_Guide_for_AI` | Government statisticians, demographers, policy researchers | Census and population tracking, opinion polls (weighting, nonresponse), policy research, public safety modeling, confidentiality and disclosure avoidance |
| `Private_Financial_Advisor_Data_Cleaning_Guide_for_AI` | Private wealth advisors | Bloomberg/Morningstar error codes and conflicts, share classes, performance rules, custodian data |

## How to use with an agent
1. Attach one folder (or several, if the work spans roles).
2. Tell the agent: *"Follow `00_agent_operating_rules.md` first, then the README's map. State the analysis type and unit of analysis before cleaning."*
3. Require the outputs each guide's templates define (cleaning log, quality report, exceptions).

## Shared philosophy
- Raw data is immutable, and every step is logged and reversible.
- The **question decides the cleaning**: there's no universal "correct" treatment of nulls, duplicates, or outliers.
- Flag before you fill; quarantine instead of silently dropping.
- AI handles the messy residue (normalization, matching, extraction) through cached mapping tables and confidence routing, under human-approved rules.

> These guides are decision aids, not legal, accounting, regulatory, or investment advice. Platform features and regulations change, so verify function names and rules against current documentation and your firm's policies.
