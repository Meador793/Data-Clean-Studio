# 03 — Census & Population Data

## Coverage problems
| Problem | Description | Handling |
|---|---|---|
| Undercount | Missed people (young children, renters, rural, some racial/ethnic groups historically) | Coverage measurement (Post-Enumeration Survey, Demographic Analysis); caveat small-area counts |
| Overcount / duplicate enumeration | Same person counted twice (college students, second homes, shared custody of children, people in group quarters) | Person-level dedup via matching (name, DOB, address, admin IDs), with residence rules deciding where a person *should* be counted |
| Erroneous enumeration | Counted at the wrong place, or fictitious | Residence-rule review |
| Group quarters | Prisons, dorms, nursing homes | Keep a separate universe flag; many analyses exclude GQ, but redistricting may use special handling (e.g., some states reallocate incarcerated people to home addresses) |

## Duplicate rules
"Duplicate" in a census means the same **person** counted at two addresses, not two identical rows. Resolution follows residence criteria (usual residence), not "keep the first".

## Age data quality
- **Age heaping:** excess ages ending in 0 or 5. Measure with Whipple's index or Myers' blended index. Smooth only for demographic modeling (e.g., Sprague or Beers interpolation for single-year ages), never in the published counts.
- Age vs date-of-birth inconsistencies: edit with documented precedence (DOB usually wins if complete and plausible).
- Implausible ages for relationships (a parent younger than a child) → edit rules.

## Imputation in census operations
- Count imputation (whether a housing unit is occupied and how many people) and characteristic imputation (age, sex, race, tenure) via hot-deck from nearby similar units. Results are flagged in internal files and documented in technical documentation.

## Population estimates & projections
- Cohort-component method: Population(t+1) = Population(t) + births − deaths + net migration.
- **Vintages:** each new vintage revises the whole series. Never mix vintages in one time series.
- Intercensal estimates replace postcensal estimates after the next census. Use the intercensal series for history.
- Migration is the least certain component. Document sources (IRS migration data, ACS, admin records).

## Differential privacy (2020 Census)
Published 2020 counts below the state level include noise injected by the Disclosure Avoidance System. Small geographies (blocks) can show implausible combinations. **Aggregate to larger geographies** for analysis and don't "correct" noise back.
