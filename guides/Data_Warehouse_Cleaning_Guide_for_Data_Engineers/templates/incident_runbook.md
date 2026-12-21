# Runbook — Data Quality Incident in the Warehouse

1. **Contain:** pause downstream publishes (dbt job / pipeline); mark affected gold tables stale in the catalog.
2. **Scope:** identify batch IDs, partitions, and time range from `ops.cleaning_audit` and quarantine counts.
3. **Diagnose:** schema change? (diff), source resend? (file ledger), CDC replay? (LSN gaps), logic change? (git log), new sentinel/unit? (distribution tests).
4. **Recover:** restore from Time Travel / Delta RESTORE / snapshot if a bad write happened; fix code; **reprocess affected partitions idempotently**.
5. **Verify:** tests green; reconciliation to source; row-count band; spot-check samples.
6. **Republish** and notify consumers with the affected window and corrections.
7. **Prevent:** add a test/contract that would have caught it; postmortem.
