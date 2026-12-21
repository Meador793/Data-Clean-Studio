# 05 — Administrative Records: Linkage & Dedup

## Admin data quirks
| Quirk | Example | Handling |
|---|---|---|
| Definitions follow program rules, not statistics | "Household" for SNAP ≠ census household | Document the universe; don't mix definitions |
| Policy changes create breaks | Eligibility expansion, a new form | Break flags; interrupted series |
| Coverage gaps | Only enrollees are visible; the eligible but unenrolled are missing | Missing ≠ absent: use survey benchmarks for take-up |
| Stale addresses | Moves not reported | Address recency fields; don't geocode stale addresses as current residence |
| Placeholder values | SSN 999-99-9999, DOB 1900-01-01 | Convert to null + flag |
| Data entry by many agencies | Inconsistent codes across counties | Mapping tables to state/federal standards |

## Record linkage
- Deterministic on strong identifiers where legally permitted (SSN, PIK — the Census Bureau's Protected Identification Key), then probabilistic (Fellegi–Sunter) on name, DOB, sex, and address.
- Privacy-preserving record linkage (hashed/Bloom-filter encodings) when identifiers can't be shared.
- Report **match rates by subgroup**: linkage often fails more for Hispanic names (compound surnames), women (name changes), and people with unstable housing, which biases linked analyses.
- Never treat unmatched records as "not in program" without considering linkage error.

## Duplicates
- Same person enrolled in two counties, or under two case numbers → entity resolution and a crosswalk.
- Multiple enrollment spells are not duplicates: build spell-level data with start/end dates.
- Deduplicate before computing caseloads (unduplicated counts are a common reporting requirement).
