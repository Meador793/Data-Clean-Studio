# 08 — Public Safety Data

## Crime data (US)
| Issue | Detail | Handling |
|---|---|---|
| **NIBRS transition** | The FBI retired the summary UCR system on Jan 1, 2021; many agencies, including some large ones, hadn't yet transitioned, so 2021 coverage dropped sharply | Don't compare raw national counts across the transition; use FBI/BJS estimates that account for coverage; flag agency participation |
| **Hierarchy rule** | Summary UCR counted only the most serious offense per incident; NIBRS records up to 10 offenses per incident | Not comparable without conversion; count incidents vs offenses explicitly |
| Agency reporting gaps | Agencies report partial years or zero months | Distinguish true zeros from non-reporting (check months reported); impute only with documented FBI/BJS-style methods, flagged |
| Underreporting | Many crimes are never reported to police | Use victimization surveys (NCVS) for prevalence; police data measures *reported/recorded* crime |
| Classification changes | Definition changes (e.g., the 2013 revision of the rape definition) | Series break flags |
| Duplicates | One incident with multiple records (supplements, reclassification) | Dedup on the incident ID with the latest classification; keep offense/victim/offender segments distinct |

## 911 / CAD (computer-aided dispatch) data
- Multiple calls about one incident → link by incident number, location, and time window before counting "incidents".
- Call types are initial classifications, not confirmed crimes. Use final disposition codes where available.
- Response-time metrics: define the start (call received vs dispatched) and remove test calls and cancelled calls per definition.
- Free-text narratives contain PII: redact before analysis.

## Public safety modeling cautions
- **Feedback loops:** arrest and stop data reflect where enforcement happens, not just where crime happens. Predictive models trained on them can reinforce over-policing.
- Prefer outcome measures less shaped by enforcement (e.g., victim-reported, emergency medical data for violence).
- Evaluate model error rates and impact by neighborhood and demographic group; document limitations; ensure human review.
- Individual risk scores (pretrial, recidivism) have serious due-process implications. Validation and bias audits are mandatory, and the agent must escalate before producing them.

## Other public safety data
Use-of-force, traffic stops (benchmark against an appropriate population, not just residents), fire/EMS incidents (NFIRS/NERIS), and corrections data (admissions vs stock populations: don't mix flow and stock).
