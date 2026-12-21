# 03.02 — Dedup Decisions by Analysis Type

Whether to keep, drop, merge, or weight duplicates depends on **the question**. Decide the unit of analysis first.

## Master decision tree
```
Duplicate group found
│
├─ Is it a join fan-out (D7)?            → Fix the join grain. Stop.
├─ Is it an exact/load duplicate (D1/D2)? → Drop extras. Log count.
├─ Is it a legitimate repeat (D5)?        → Keep all for event-level analyses;
│                                          aggregate for entity-level analyses.
├─ Is it versioned history (D6)?          → Keep history table; analysis uses
│                                          the as-of version (point-in-time).
└─ Conflicting payload / fuzzy (D3/D4/D8)?
      → Entity resolution → cluster_id → survivorship rule chosen by analysis (below)
```

## By analysis type
| Analysis | Unit | Duplicate handling | Why |
|---|---|---|---|
| **Revenue / financial reporting** | Transaction | Remove only load duplicates; keep real repeats; reconcile to ledger | Sums must tie to the source of truth |
| **Customer counts / KPIs (unique users)** | Entity | Resolve to entity first; count distinct `cluster_id` | Fuzzy dups inflate counts |
| **Customer lifetime value / RFM** | Entity with event history | Merge entity clusters; keep all real transactions under the survivor | Splitting history across dups understates LTV |
| **Predictive ML (row = entity)** | Entity | One row per entity; aggregate events into features | Dup entities inflate effective sample and leak across splits |
| **Predictive ML (row = event)** | Event | Keep real events; use **GroupKFold by entity** | Correlated rows from one entity must not straddle train/test |
| **Inferential statistics** | Independent observation | Remove dups; model repeated measures with mixed effects or cluster-robust SEs | Duplicates fake independence → too-small SEs, false significance |
| **Survey analysis** | Respondent | Remove duplicate submissions (same respondent, keep first complete or last complete by protocol); check bots | Pre-define which wins |
| **A/B testing** | Randomization unit (user) | Dedup to the user; check sample ratio mismatch | Dups break the randomization unit |
| **Time series / forecasting** | Time period | Aggregate to the period; duplicate timestamps → sum (flows) or last (states) | Flow vs stock semantics |
| **Survival / churn** | Subject | One start per subject; first event for "time to first X" | Re-entries handled as recurrent-event models |
| **Fraud / anomaly detection** | Event | **Keep near-dups.** Repeated identical attempts are often the signal | Dedup destroys the pattern |
| **NLP / LLM training corpora** | Document | Exact + near-dup removal (MinHash/LSH), especially across train/eval | Memorization, inflated eval scores |
| **Clustering / segmentation** | Entity | Remove dup entities | Dups pull centroids |

## Survivorship rules (which record wins, field by field)
Pick **per field**, not per record:
| Rule | Use for |
|---|---|
| Most recent (by `updated_at`) | Contact info, status |
| Most trusted source (source precedence ranking) | Legal name (billing > CRM > web form) |
| Most complete (fewest nulls) | Sparse profile data |
| Earliest | `first_seen_date`, `acquisition_channel` |
| Aggregate (sum/max/union) | Lifetime spend, tags, consents (union, but **consent revocations win**) |
| Manual review | High-value entities, conflicting legal identifiers |

Always output a **crosswalk table**: `source_record_id → cluster_id → survivor_id`, so joins back to raw remain possible and merges are reversible.

## Weighting instead of dropping
When duplicates represent over-sampling (same respondent counted via two panels), consider **weights** (1/n per cluster) instead of dropping, so totals stay correct while influence is balanced.

## Validation after dedup
- Distinct key count = row count (for entity tables).
- Headline metric before vs after: explain any change above 1–2%.
- No entity's history lost: `sum(events before) == sum(events after)` when merging.
