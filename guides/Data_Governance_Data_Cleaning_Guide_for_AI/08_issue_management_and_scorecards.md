# 08 — DQ Issue Management & Scorecards

## Issue lifecycle
```
Detected (test/monitor/user/agent) → Logged (ticket) → Triaged (severity, CDE?, owner)
→ Contained (quarantine, consumer notice) → Root cause → Remediated (source fix preferred)
→ Verified (tests) → Closed → Prevented (new rule/contract)
```

## Severity
| Sev | Criteria | Response |
|---|---|---|
| 1 | CDE in regulatory/financial output wrong; privacy exposure | Immediate containment; exec + privacy notification |
| 2 | Customer-impacting or decision-impacting error | 1–2 business days |
| 3 | Analytical degradation | Next sprint |
| 4 | Cosmetic | Backlog |

## Root-cause categories (track to fix systemic problems)
Data entry/UI design · missing validation at source · integration/mapping error · reference data out of date · process change without data change · vendor/third-party data · migration defect · definition ambiguity.

## Scorecard (per domain, monthly)
| Domain | CDEs | Completeness | Validity | Uniqueness | Timeliness | Open Sev1/2 | Trend |
|---|---|---|---|---|---|---|---|

## Program KPIs
- % CDEs with owner, steward, rules, and monitoring
- Mean time to detect / resolve DQ issues
- % issues fixed at the source vs downstream workaround
- Rows quarantined per month (trend)
- AI agent: audited accuracy, human override rate
