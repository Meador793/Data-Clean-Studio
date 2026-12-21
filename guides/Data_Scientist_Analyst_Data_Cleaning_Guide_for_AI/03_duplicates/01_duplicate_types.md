# 03.01 — Duplicate Types

"Duplicate" means at least six different things. Misclassifying them is the most common cause of wrong counts and inflated model metrics.

| # | Type | Definition | Example | Default action |
|---|---|---|---|---|
| D1 | **Exact row duplicate** | Every column identical | ETL loaded the same file twice | Remove (keep one), log the count |
| D2 | **Key duplicate, identical payload** | Same primary key, same values, differing only in load metadata (`_loaded_at`) | Re-ingested batch | Remove, keep earliest/latest load |
| D3 | **Key duplicate, conflicting payload** | Same key, different values | Customer 123 has two emails | **Do not drop blindly.** Survivorship rules (03.03) or versioning (SCD) |
| D4 | **Near / fuzzy duplicate** | Different keys, same real-world entity | "Jon Smith, 12 Main St" vs "John Smith, 12 Main Street" | Entity resolution → cluster ID |
| D5 | **Legitimate repeat event** | Looks duplicated, but really happened twice | Customer bought the same item twice in a day | **Keep.** Verify via transaction ID, timestamp, or session |
| D6 | **Versioned records** | Same entity across time (history) | Address changes over years | Keep as history (SCD Type 2); pick the *as-of* version for analysis |
| D7 | **Fan-out duplicate** | Row multiplication from a join on a non-unique key | Orders joined to a promotions table with 2 matching rows | Fix the join (grain), don't dedup the output |
| D8 | **Cross-source duplicate** | Same record from two systems | CRM and billing both send the customer | Master data management, source precedence |
| D9 | **Train/test leakage duplicate** | Same or near-same sample in both splits | Same patient's images in train and test | Group-aware split (see 08) |

## Diagnostics
```python
# D1
n_exact = df.duplicated(keep=False).sum()
# D2/D3
key = ["customer_id"]
g = df.groupby(key)
dups = g.filter(lambda x: len(x) > 1)
conflicting_cols = [c for c in df.columns if c not in key and dups.groupby(key)[c].nunique(dropna=False).gt(1).any()]
# D7 — grain check after every join
assert df_after.shape[0] == df_before.shape[0], "join fanned out rows"
```
SQL:
```sql
-- key duplicates with conflict detail
SELECT customer_id, COUNT(*) n, COUNT(DISTINCT email) n_emails
FROM customers GROUP BY 1 HAVING COUNT(*) > 1 ORDER BY n DESC;

-- keep latest per key
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, _loaded_at DESC) rn
  FROM customers) WHERE rn = 1;
```

## Telling D1 from D5 (the critical call)
Ask in order:
1. Is there a **natural unique identifier** (transaction_id, event_id, order_line_id)? If the IDs differ, it's probably D5 (real repeats).
2. Are timestamps **identical to the millisecond**? Usually a duplicate load. Seconds apart with the same everything else? Often a double-click or retry (see idempotency keys in ecommerce).
3. Does the **source system count** match the deduplicated count? Reconcile to the source of truth.
4. Is the repeat **plausible in the domain**? (Two identical $9.99 purchases: plausible. Two identical mortgage originations: not.)
