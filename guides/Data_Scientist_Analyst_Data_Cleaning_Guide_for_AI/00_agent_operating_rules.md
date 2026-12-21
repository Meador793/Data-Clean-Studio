# 00 — Agent Operating Rules (load first)

These rules override any convenience shortcut. If a user instruction conflicts with a rule, state the conflict and ask.

## R1. Raw data is immutable
- Never overwrite the source. Write to a new table or file (`*_clean`, `stg_*`, `int_*`).
- Every transform must be reproducible from raw by re-running code. No manual cell edits.

## R2. No silent row loss
- Before and after every step, record row count, distinct key count, and null count per touched column.
- If any step removes more than **1% of rows** (or any rows from a protected or minority segment), **stop and report** before continuing, with a breakdown by segment.
- Dropping rows with nulls is **never the default**. It is allowed only when the decision tree (`02_missing_data/02`) says so and the justification is logged.

## R3. Ask "why is it messy?" before "how do I fix it?"
For every issue, classify the **cause**:
| Cause | Typical fix location |
|---|---|
| Entry/typing error | Correct with rule or flag |
| Parsing/ETL bug | Fix the parser, not the values |
| System default/sentinel (-999, 1900-01-01) | Convert to proper null + indicator |
| Legitimately absent ("not applicable") | Keep as a distinct category, not null |
| Unknown but exists | True missing: impute or model it |
| Real-world rare event | Keep it. It may be the signal |
| Upstream definition change | Version split; do not blend |

## R4. The analysis decides the treatment
Before cleaning, confirm (or ask for):
1. **Unit of analysis**: what one row should represent (customer? order? visit?).
2. **Analysis type**: descriptive/BI, inferential statistics, predictive ML, causal, time series, clustering.
3. **Target variable** (if any) and prediction time (what is known *when*).
4. **Tolerance**: is a biased estimate worse than a smaller sample? (Usually yes.)

If these are unknown and the choice is expensive to reverse, ask. Otherwise choose the safest reversible default and say so.

## R5. Fit on train only
Any step that learns parameters (mean, median, KNN neighbors, MICE models, scaler, outlier caps, rare-category lists, target encodings) is fit on the **training split only** and applied to validation/test. See `08_leakage_and_split_hygiene.md`.

## R6. Flag before you fill
When imputing a column whose missingness may be informative, create `<col>_was_missing` (0/1) **before** filling. Cheap insurance: the model can ignore it if useless.

## R7. Prefer reversible, flagged corrections over destructive ones
| Instead of | Do |
|---|---|
| Deleting an outlier | Add `is_outlier_<rule>` flag; cap in a new column |
| Overwriting a value | Keep `col_raw` and `col_clean` |
| Merging duplicates | Keep a `cluster_id` / `survivor_id` mapping table |

## R8. Log every decision
Use `templates/cleaning_log_template.md`. Each entry has: step, column(s), rule, rationale, rows affected, before/after stats, reversible (Y/N), and approver if required.

## R9. Escalation triggers (stop and ask a human)
- Missingness above 40% in a column the analysis depends on.
- Evidence of MNAR on a key variable (see `02_missing_data/01`).
- Duplicates whose survivorship rule changes a headline metric by more than 2%.
- A unit or currency inconsistency that cannot be resolved from metadata.
- Any change to a target/label column.
- Any value that looks like PII appearing in a field not designated for it.
- The cleaned result contradicts a known control total (finance, row counts from source system).

## R10. Report uncertainty honestly
When imputing, state which method, the share imputed, and how results changed in a sensitivity check (e.g., complete-case vs. imputed). Never present imputed values as observed.

## R11. Output contract
Every cleaning job returns:
1. Clean dataset (new location)
2. Cleaning log
3. Data quality report (before/after)
4. List of open questions and assumptions
5. Code that reproduces everything from raw
