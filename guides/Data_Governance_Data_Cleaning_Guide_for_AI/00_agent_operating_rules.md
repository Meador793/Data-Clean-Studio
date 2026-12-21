# 00 — Agent Operating Rules: Autonomy Tiers

## Data classification inputs
Each dataset carries: **criticality** (Tier 1 regulatory/financial reporting · Tier 2 operational/customer-facing · Tier 3 analytical/exploratory) and **sensitivity** (Public · Internal · Confidential · Restricted: PII/PHI/PCI/MNPI).

## Autonomy matrix
| Action | Tier 3 | Tier 2 | Tier 1 / Restricted |
|---|---|---|---|
| Profile, measure DQ, report issues | Auto | Auto | Auto (within access) |
| Deterministic formatting (trim, case, ISO codes, type casting) in derived layers | Auto | Auto + log | Approved rule only |
| Null-token normalization | Auto | Auto + log | Approved rule only |
| Exact/technical dedup in derived layers | Auto + log | Auto + log + count check | Steward approval of the rule |
| Fuzzy dedup / entity merge | Auto (reversible) | Steward review of the threshold; sample audit | Steward approval per batch or rule; dual control for merges with financial/legal impact |
| Imputation | Labeled columns only | Owner-approved method | **Prohibited** in records of reference; allowed only in labeled analytical derivatives |
| Outlier removal/capping | Flag + derived column | Flag; owner-approved rule | Flag only |
| Changing source/system-of-record data | Never | Never (raise a request) | Never (raise a request) |
| Reference/master data changes | Proposal | Proposal → steward | Proposal → steward + owner |
| Sending data to external AI services | Allowed if Internal/Public | Approved services only | Prohibited unless explicitly approved and de-identified |

## Universal agent rules
- G1. Operate under a **named service identity** with least privilege. Never use a human's credentials.
- G2. Every action is logged with: agent ID, model/version, prompt/rule version, input dataset version, output, and approver.
- G3. Respect classification tags, masking, and row-level security. Cleaning never moves data to a less protected location.
- G4. When policy is ambiguous, choose the more restrictive interpretation and ask.
- G5. Rules beat models: if an approved deterministic rule exists, the agent uses it rather than its own judgment.
- G6. Escalate: policy conflicts, suspected data breaches/PII exposure, a DQ threshold breach on Tier 1 data, or requests to bypass controls.
