# 03 — Enterprise Cleaning Standards

These standards make cleaning consistent across teams so the same customer, product, or amount looks the same everywhere.

## S1. Missing-value semantics standard
Every system and dataset uses a common set of **reason codes** for absence (in a companion `<col>_status` field or a code list):
| Code | Meaning |
|---|---|
| `NA_NOT_APPLICABLE` | Cannot exist for this record |
| `UNK_UNKNOWN` | Exists but unknown |
| `REF_REFUSED` | Subject declined to provide |
| `NC_NOT_COLLECTED` | Not collected in this process/era |
| `PEND_PENDING` | Will exist later |
| `BLD_BELOW_LIMIT` | Below detection/reporting limit |
| `ERR_INVALID` | Value existed but failed validation (quarantined) |
**Policy:** sentinel numbers (`-999`, `9999`, `1900-01-01`) are prohibited in new systems; legacy sentinels are documented in the catalog and converted in derived layers.

**Imputation policy:**
- Records of reference (systems of record, regulatory, financial): **no imputation.**
- Derived analytical datasets: imputation allowed with (a) an approved method recorded in the catalog, (b) an `is_imputed` flag, (c) a separate column or dataset label, and (d) sensitivity disclosure for decision-grade outputs.

## S2. Duplicate standard
- Every entity type has a declared **business key** and **match rules** (deterministic + probabilistic) owned by a steward.
- Technical dedup (identical loads) is automatic; entity merges follow survivorship rules (see 04).
- Event data: duplicates are judged by event ID; identical-looking events are never removed without one.
- Crosswalks are mandatory; merges must be reversible.

## S3. Outlier standard
- Outliers are **flagged, not deleted**, in shared layers. Flag columns follow `flag_<rule_id>`.
- Removal or capping happens only in consumer-specific analytical layers, documented in the consumer's log.

## S4. Format & reference-data standards
| Element | Standard |
|---|---|
| Dates/timestamps | ISO 8601; store UTC; keep local tz where business-relevant |
| Country / subdivision | ISO 3166-1 / 3166-2 |
| Currency | ISO 4217; amounts in DECIMAL with explicit currency column |
| Language | BCP 47 |
| Phone | E.164 |
| Units | SI or a declared domain standard (UCUM for clinical units) |
| Industry | NAICS (or the org's chosen taxonomy) |
| Legal entity | LEI where applicable |
| Names | Unicode NFC/NFKC normalized for matching; original preserved |
| Booleans | true/false (no Y/N/1/0 mix in curated layers) |

## S5. Layer standard
Raw (immutable) → standardized (conformed formats) → curated (business rules, master data) → consumption (purpose-specific). Each layer declares which cleaning operations are permitted (see the Data Engineer guide).

## S6. Rule lifecycle
Proposed → reviewed (steward) → approved (owner for CDEs) → implemented (with tests) → monitored → retired. Every rule has an ID, version, owner, rationale, and test.
