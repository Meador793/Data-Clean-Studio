# 01 — Data Quality Dimensions & Metrics

Common framework (DAMA-DMBOK and ISO 8000 / ISO 25012 align closely):

| Dimension | Definition | Example metric | Typical cleaning response |
|---|---|---|---|
| **Completeness** | Required values present | % non-null in critical fields; % records with all mandatory fields | Source fixes, derivation from authoritative sources, explicit "unknown" codes |
| **Validity** | Conforms to format/domain/range rules | % passing regex/domain/range checks | Standardization; quarantine invalid values |
| **Accuracy** | Matches the real-world truth / authoritative source | % agreement with a reference sample or source of record | Verification against the source; correction requests |
| **Consistency** | Same fact agrees across datasets/fields | % cross-system matches; cross-field rule pass rate | Conformance to master data; reconciliation |
| **Uniqueness** | No unintended duplicates | Duplicate rate per key/entity | Dedup/entity resolution under governed survivorship |
| **Timeliness / freshness** | Available when needed; current | Lag vs SLA; % stale records | Pipeline SLAs; staleness flags |
| **Integrity** | Relationships hold | Orphan FK rate | Referential fixes; unknown members |
| **Reasonableness** | Plausible distributions | Drift/anomaly flags | Investigation; owner sign-off |

## Critical data elements (CDEs)
Not all fields deserve equal effort. Identify CDEs (feeding regulatory reports, financial statements, key KPIs, ML models with material decisions) and apply the strictest rules and thresholds to them.

## Setting thresholds (fitness for purpose)
| Use | Completeness | Uniqueness | Validity | Freshness |
|---|---|---|---|---|
| Regulatory/financial reporting | 100% on CDEs (or documented exceptions) | 100% | ≥ 99.9% | Per filing calendar |
| Customer operations | ≥ 98% | ≥ 99.5% | ≥ 99% | ≤ 24h |
| Analytics/ML | ≥ 90–95% (with imputation policy) | ≥ 99% entity-level | ≥ 98% | Per model need |
| Exploratory | Report only | Report only | Report only | — |
(Examples. Set yours with data owners.)

## Measurement rules
- Measure **before and after** cleaning; publish both. Cleaning that hides poor source quality hides the root cause.
- Track trends, not snapshots.
- Weight scorecards by CDE importance.
