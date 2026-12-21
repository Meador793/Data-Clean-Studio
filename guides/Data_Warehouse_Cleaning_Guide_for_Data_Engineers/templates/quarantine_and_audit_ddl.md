# Quarantine & Audit Table DDL (portable sketch)

```sql
CREATE TABLE IF NOT EXISTS ops.quarantine_orders (
  _batch_id        STRING,
  _rejected_at     TIMESTAMP,
  _rule_id         STRING,     -- e.g. 'AMOUNT_UNPARSEABLE'
  _reject_reason   STRING,
  _source_file     STRING,
  raw_payload      STRING      -- or VARIANT / JSON / SUPER
);

CREATE TABLE IF NOT EXISTS ops.cleaning_audit (
  run_id            STRING,
  model_name        STRING,
  batch_id          STRING,
  rows_in           BIGINT,
  rows_out          BIGINT,
  rows_quarantined  BIGINT,
  rows_deduped      BIGINT,
  cleaning_version  STRING,    -- git sha / dbt project version
  started_at        TIMESTAMP,
  finished_at       TIMESTAMP
);
```
Invariant to test: `rows_in = rows_out + rows_quarantined + rows_deduped`.
