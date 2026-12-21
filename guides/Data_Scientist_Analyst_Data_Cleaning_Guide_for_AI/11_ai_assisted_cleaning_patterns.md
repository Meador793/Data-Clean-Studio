# 11 — AI-Assisted Cleaning Patterns

## Where AI helps vs hurts
| Helps | Hurts / risky |
|---|---|
| Normalizing messy free-text categories | Inventing numeric values (hallucinated imputation) |
| Extracting fields from unstructured text | Deciding dedup survivorship for financial/legal records without review |
| Adjudicating ambiguous entity matches | Changing target labels |
| Writing regex/SQL rules from examples | Row-by-row cleaning of millions of rows (cost, inconsistency) |
| Explaining anomalies, drafting data-quality reports | Silently "correcting" values with no audit trail |

## Layered architecture (cheapest first)
```
SQL/rules → declarative tests → statistical/ML (fuzzy, KNN, MICE) → LLM on residue → human review queue
```

## Patterns
1. **Distinct-value caching:** clean unique values, not rows. A mapping table, then a join.
2. **Rules from the model:** ask the LLM to propose a regex/CASE/lookup; review once; deploy deterministically.
3. **Constrained outputs:** JSON schema / enum of allowed values + `UNKNOWN` + `confidence`.
4. **Confidence routing:** ≥0.9 auto; 0.6–0.9 review; <0.6 leave raw + flag.
5. **Golden set:** 200–500 labeled examples; re-evaluate on every prompt/model/rule change; pin model versions.
6. **In-database AI functions** keep data in place (Snowflake Cortex, BigQuery AI functions, Databricks `ai_query`).
7. **Privacy:** redact PII before external calls; prefer in-region or in-database models.
8. **Audit sampling:** review 1–2% of AI-cleaned rows each cycle.

## Prompt template for category normalization
```
You map raw values to a canonical list.
Allowed outputs: {canonical_list} or "UNKNOWN".
Rules: never invent a new category; if two are plausible, return "UNKNOWN".
Return JSON array: [{"raw": str, "clean": str, "confidence": float, "reason": str}]
Raw values: {batch_of_50_distinct_values}
```

## Prompt template for an agent running a full clean
```
You are cleaning dataset <name> for <analysis type>. Unit of analysis: <grain>.
Target: <col or none>. Prediction time: <ts or n/a>.
Follow the guide in this folder. Order: profile → structure → disguised nulls → categories
→ dedup → split → outliers → missing → validate. Log every step with the template.
Stop and ask on any escalation trigger in 00_agent_operating_rules.md.
Deliver: clean data path, cleaning log, DQ report, assumptions, reproducible code.
```
