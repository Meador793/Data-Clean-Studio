# 09 — Validation & Tests

Cleaning isn't done until it's **tested**, and the tests run on every refresh.

## Test layers
| Layer | Examples | Tools |
|---|---|---|
| Schema | Columns exist, types, nullable flags | pandera, pydantic, dbt contracts |
| Column | not_null, unique, accepted_values, range, regex | dbt tests, Great Expectations, Soda |
| Row / cross-field | `end >= start`; `total = Σ lines ± 0.01` | dbt `expression_is_true`, custom SQL |
| Table | Row counts vs source; freshness; volume anomalies | dbt source freshness, Elementary, Monte Carlo |
| Referential | FKs resolve | dbt `relationships` |
| Distribution | Mean/quantiles within expected bands; null-rate bands | GX `expect_column_mean_to_be_between`, Evidently |
| Reconciliation | Control totals tie to the system of record | Custom |
| Cleaning-effect | Rows removed ≤ threshold; imputed share ≤ threshold | Custom assertions on the log |

## Minimal pandera example
```python
import pandera as pa
from pandera import Column, Check
schema = pa.DataFrameSchema({
  "customer_id": Column(str, unique=True, nullable=False),
  "age": Column(float, Check.in_range(0, 120), nullable=True),
  "income": Column(float, Check.ge(0), nullable=True),
  "income_was_missing": Column(int, Check.isin([0, 1])),
  "country": Column(str, Check.str_length(2, 2)),
})
schema.validate(df_clean, lazy=True)
```

## dbt example
```yaml
models:
  - name: dim_customer
    columns:
      - name: customer_id
        tests: [unique, not_null]
      - name: country_code
        tests:
          - accepted_values: {values: ['US','CA','MX','GB','DE']}
      - name: age
        tests:
          - dbt_utils.accepted_range: {min_value: 0, max_value: 120}
```

## Before/after comparison (always produce)
| Metric | Raw | Clean | Δ | Explained? |
|---|---|---|---|---|
| Rows | | | | |
| Distinct entities | | | | |
| Null % per key column | | | | |
| Mean/median of key numerics | | | | |
| Headline business metric | | | | |

## Severity policy
- **Error** (block pipeline): schema break, PK not unique, control total mismatch, target nulls.
- **Warn** (publish with note): null-rate drift, new categories, distribution shift.
- **Info**: small cosmetic changes.
