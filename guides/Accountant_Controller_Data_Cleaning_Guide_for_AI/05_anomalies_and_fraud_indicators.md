# 05 — Anomalies & Fraud Indicators

In accounting, outliers are **not removed**. They are **investigated**. Many audit techniques are essentially outlier detection.

## Journal entry testing attributes (consistent with audit standards on management override, e.g., AS 2401 / ISA 240)
| Indicator | Why it matters |
|---|---|
| Entries posted on weekends/holidays or late at night | Outside normal process |
| Entries by unusual users (seldom post, IT/admin, senior management) | Override risk |
| Post-close / backdated entries (posting date ≫ document date or in the closed period) | Earnings management |
| Round-dollar amounts (ends in 000, 999) | Estimates or fabrication |
| Entries just below approval thresholds | Circumventing controls |
| Unusual account combinations (e.g., revenue debited with cash credited via suspense) | Misclassification/fraud |
| Descriptions blank, vague ("adjust", "misc", "per CFO") | Weak support |
| Manual entries to accounts normally fed by subledgers | Bypass of subledger controls |
| Reversals early next period of significant period-end entries | Window dressing |
| Seldom-used accounts | Concealment |

## Statistical tools
| Tool | Use | Caution |
|---|---|---|
| **Benford's law** (first-digit / first-two-digit tests) | Large populations of naturally occurring amounts (invoices, expenses) | Not valid for assigned numbers, capped amounts, small samples, or narrow ranges |
| Duplicate-number test | Same amounts repeating abnormally | Recurring charges explain many |
| Relative size factor | Largest vs second-largest per vendor | Spikes reveal errors or fraud |
| Z-score / MAD by account and month | Unusual balances or activity | Seasonality: compare to the same month last year |
| Ratio/trend analytics | Gross margin, DSO, DPO jumps | Business events explain many |
| Isolation forest on JE features | Multivariate JE outliers | Needs explainability for auditors |

## Treatment
1. Flag with indicator columns (`flag_weekend`, `flag_round`, `flag_below_threshold`…), then compute a risk score.
2. Sample high-risk items for review; document support obtained.
3. Errors → proposed correcting entries. Suspected fraud → escalate per policy, **preserve evidence, limit knowledge of the investigation**.
4. Never "winsorize" or "cap" accounting amounts.

## Vendor/payment fraud signals
- Vendor bank account changed shortly before a large payment.
- Vendor address or bank account matches an employee's.
- New vendor with immediate large payments; PO box addresses; missing tax ID.
- Sequential invoice numbers from one vendor (you're their only customer?).
