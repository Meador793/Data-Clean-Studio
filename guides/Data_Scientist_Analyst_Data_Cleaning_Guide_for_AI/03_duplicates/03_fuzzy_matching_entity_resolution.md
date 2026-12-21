# 03.03 — Fuzzy Matching & Entity Resolution

## Pipeline
```
1. Standardize   → lowercase, trim, Unicode NFKC, strip punctuation, expand abbreviations
                   (St→Street, Inc./LLC removal for company names), parse names/addresses,
                   E.164 phones, lowercase emails (Gmail dots/+tags only if policy allows)
2. Block         → reduce O(n²) comparisons: same zip, same first 3 letters of surname,
                   same phonetic code (Soundex/Metaphone), LSH on embeddings
3. Compare       → per-field similarity: Jaro-Winkler (names), Levenshtein/ratio,
                   token-set ratio (reordered words), cosine on TF-IDF char n-grams,
                   embedding cosine (semantic), exact on IDs/DOB
4. Score         → rules, Fellegi-Sunter probabilistic weights, or supervised classifier
5. Threshold     → auto-merge (high), review queue (middle), non-match (low)
6. Cluster       → connected components / transitivity check (avoid A~B, B~C chaining
                   unrelated A and C: require min cluster cohesion)
7. Survivorship  → field-level rules (03.02)
8. Persist       → crosswalk table + match scores + rule version
```

## Tools
| Tool | Strength |
|---|---|
| **Splink** (Python, Spark/DuckDB/Athena) | Fellegi-Sunter at scale, unsupervised EM training, great diagnostics |
| **dedupe** (Python) | Active learning: a human labels a few pairs |
| **RapidFuzz** | Fast string similarity primitives |
| **recordlinkage** (Python) | Classic toolkit: blocking, comparisons, classifiers |
| **Zingg** | Spark-based ML entity resolution |
| pgvector / warehouse vector search | Embedding similarity in-database |
| `pg_trgm` (Postgres) | Trigram similarity in SQL: `similarity(a,b) > 0.6` |

## Threshold setting (don't guess)
1. Label 200–500 candidate pairs across the score range (stratified).
2. Plot precision/recall vs threshold.
3. Choose by cost: **false merges are usually worse than missed merges** (merging two different people corrupts both; it's hard to undo and may breach privacy). Bias toward precision unless the use case is fraud/AML, where recall matters.
4. Middle band → human review or LLM adjudication with structured output and a confidence score; log decisions as new labels.

## LLM adjudication pattern (residue only)
```
System: You decide whether two records refer to the same real-world entity.
Return JSON: {"same_entity": true|false|null, "confidence": 0-1, "reason": "..."}
Use null if evidence is insufficient. Different DOB or different tax ID → false.
Record A: {...}   Record B: {...}
```
Rules: send only pairs in the uncertain band; never send unnecessary PII; cache decisions by pair hash; audit a sample weekly.

## Common traps
- Common names ("Maria Garcia") produce false merges. Require a second strong identifier.
- Family members share address/phone. Address alone ≠ same person.
- Companies: parent vs subsidiary vs branch are different entities for some analyses and the same for others. Define the level (legal entity vs ultimate parent).
- Transitive chaining creates mega-clusters. Cap cluster size and inspect the largest clusters.
