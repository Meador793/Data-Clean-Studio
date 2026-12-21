# 01 — Drift Taxonomy

## Statistical drift types
Let X = features, y = target.
| Type | What changes | Example | Detectable without labels? |
|---|---|---|---|
| **Covariate shift (data drift)** | P(X) | New marketing channel brings younger users | Yes |
| **Prior / label shift** | P(y) | Fraud rate doubles during holidays | Partially (via prediction distribution) |
| **Concept drift** | P(y \| X) | Same customer profile now churns more due to a competitor's offer | **Mostly no.** Needs labels, or proxies |
| **Feature-relationship drift** | Correlations among X | Income and spend decouple during a downturn | Yes (multivariate tests) |
| **Prediction drift** | P(ŷ) | Scores shift up | Yes |

### Temporal patterns of concept drift
| Pattern | Shape | Response |
|---|---|---|
| Sudden | Step change (policy change, outage, new product) | Detect fast; retrain on post-change data only |
| Gradual | Old and new concepts alternate, the new one growing | Sliding window, recency weighting |
| Incremental | Slow continuous movement | Periodic retrain, online learning |
| **Recurring / seasonal** | Patterns return (weekly, monthly, holiday, pay cycles) | Seasonal features; keep a model library; don't treat as anomaly |
| Blip | Single spike | Don't retrain; outlier handling |

## Data-quality drift (looks like drift, isn't the world changing)
| Type | Cause | Signature |
|---|---|---|
| **Schema drift** | Column renamed/added/removed/re-typed | Column suddenly all null; parse errors |
| **Semantic/definition drift** | Same column, new meaning ("active user" redefined; amount now net of tax) | Level shift exactly at a deploy date; source changelog |
| **Unit/scale drift** | ms→s, cents→dollars, kg→lb | Ratio change by a round factor (×100, ×1000, ×2.2) |
| **Sentinel drift** | New default value introduced (`0`, `-1`, `"N/A"`) | Spike at one exact value |
| **Missingness drift** | Upstream stops sending a field for some segment | Null rate jump, often segment-specific |
| **Encoding/category drift** | New labels, case changes, typos ("CA" → "California") | Unseen-category rate up |
| **Volume/duplication drift** | Retries, double loads, dropped partitions | Row count anomalies; duplicate keys |
| **Timeliness drift** | Late data → partial periods | Recent periods look low |
| **Upstream model drift** | An upstream model's output used as a feature changed | Drift in a derived score feature |
| **Training/serving skew** | Different code paths for training vs serving features | Drift from day one of deploy; same raw data, different features |

## Quick discriminators: quality vs. real
| Evidence | Points to quality issue | Points to real drift |
|---|---|---|
| Timing | Coincides with a deploy, vendor switch, or schema migration | Coincides with business events or seasonality |
| Shape | Discrete jumps, exact values, round-number ratios | Smooth distribution movement |
| Scope | One source, one pipeline, one region's feed | Across sources consistently |
| Cross-checks | Other correlated fields didn't move | Correlated fields moved coherently |
| Business metrics | Revenue/volumes in the system of record unchanged | System-of-record metrics moved too |
