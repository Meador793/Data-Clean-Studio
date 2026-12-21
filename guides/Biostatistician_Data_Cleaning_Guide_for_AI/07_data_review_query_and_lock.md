# 07 — Data Review, Query Management & Database Lock

## Cleaning activities before lock
| Activity | Owner | Agent support |
|---|---|---|
| Edit checks (programmed in EDC) | Data management | Propose additional checks from discrepancy patterns |
| Manual data review / listings | DM, medical monitor | Generate listings; flag cross-domain inconsistencies (AE "headache" with CM "acetaminophen" start date before AE) |
| Query issuance & tracking | DM | Draft query text (site-friendly, non-leading); track aging |
| External data reconciliation | DM | Key/count matching for labs, IxRS, ECG, PK |
| SAE reconciliation | DM + PV | Match clinical DB vs safety DB (events, dates, outcomes) |
| Medical coding | Coders | Suggest codes |
| Protocol deviation review | Clinical/stats | Classify; feed population flags |
| Blind data review meeting (BDRM) | Stats, clinical | Pre-lock decisions on populations and data handling, documented before unblinding |

## Query writing rules (for AI drafts)
- Neutral and non-leading: "Weight at Visit 3 is 154 vs 70 at Visit 2. Please verify." Never "Please change to 70 kg."
- Reference the specific field, visit, and value.
- One issue per query.

## Database lock
- All queries resolved or documented as unresolvable; coding complete; reconciliations complete; SAP finalized; BDRM decisions documented.
- After lock, changes require formal **unlock** procedures with documentation.
- Snapshot the locked data (checksums) for traceability.
