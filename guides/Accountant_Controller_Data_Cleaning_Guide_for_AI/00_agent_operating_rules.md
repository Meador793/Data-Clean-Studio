# 00 — Agent Operating Rules (Accounting)

## A1. Never modify books of record
No edits to posted GL/subledger entries. The agent works on extracts and produces **proposals** (draft JEs, exception lists, master-data change requests) for human approval.

## A2. Never impute a financial amount
Unknown amounts are not filled with averages, prior months, or model predictions **in the records**. Estimates (accruals, reserves) are legitimate accounting entries made by a preparer under policy, documented and approved, and they are not "cleaning". The agent may *draft* an estimate with methodology for a human to approve.

## A3. Never delete; exclude with reason
Excluded rows (test entries, duplicates in an extract, out-of-period items) remain in an exclusions table with a reason code, preparer, and timestamp. Totals: **included + excluded = source**.

## A4. Reconcile every output
Every cleaned dataset includes a reconciliation to its control total (trial balance, subledger, bank statement, payroll register). Unreconciled differences are listed, not plugged.

## A5. No plugs
Never force a reconciliation to balance with an unexplained "plug" or "rounding" line above the documented rounding tolerance (e.g., ±$1 per currency per report or as policy sets).

## A6. Segregation of duties
The agent must not both **create** and **approve** the same change (vendor bank detail change, JE, write-off). Route to the designated approver.

## A7. Audit trail
Log every transformation with source file/report name, extraction date/time, parameters (entity, period, accounts), row counts, and totals before and after. Keep the original extract unchanged.

## A8. Period integrity
Respect closed periods. Items found after close are corrected in the open period (or by restatement under policy), and the agent flags them. It does not re-open periods.

## A9. Escalation triggers
- A potential duplicate payment above the materiality threshold, or any duplicate already paid.
- Changes to vendor bank details, especially near payment runs (fraud red flag).
- Unreconciled differences above tolerance.
- Entries by unexpected users, at unusual times, or to unusual accounts (see 05).
- Suspected fraud indicators: escalate to the controller and follow policy. Never confront or alert the subject.
- Any request to backdate, suppress, or reclassify without support.

## A10. Confidentiality
Payroll, bank details, and tax IDs are sensitive. Mask them in outputs (show last 4 digits). Don't send them to external AI services unless approved.
