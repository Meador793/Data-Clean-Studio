# 03.03 — Schema & Semantic Drift

## Schema drift detection
- Compute a **schema hash** (column names + types + nullability) per batch; any change → alert.
- Enforce **data contracts** at ingest (dbt model contracts, protobuf/Avro schemas with a registry, pydantic/pandera validation).
- Schema evolution policy:
  | Change | Policy |
  |---|---|
  | New nullable column | Allow; ignore until used |
  | Column removed | **Block**, since the model input is missing |
  | Type widened (int → float) | Allow with a warning |
  | Type changed (number → string) | Block |
  | Rename | Block; require an alias mapping |

## Semantic drift (the hard one)
Same name, same type, **different meaning**. Detection is mostly indirect:
- Level shift at a known release date (join drift alerts to a **change calendar**: deploys, vendor changes, policy changes, migrations).
- Round-number ratio changes (×100, ×1000, ×1/12): unit change.
- Relationship breaks: `amount` no longer equals `price × qty`, so the definition changed.
- Distribution changes in one source only.

### Response
1. Confirm with the data owner (contract owner).
2. Version the definition: `metric_v1` until date D, `metric_v2` after.
3. Either **convert** old to new (if a mapping exists) or **retrain using only post-change data** (plus a period indicator if mixing is unavoidable).
4. Update the data dictionary and the contract.

## Unit drift auto-check
```python
ratio = current[c].median() / reference[c].median()
for f in (10, 100, 1000, 60, 3600, 2.2046, 1/2.2046, 12):
    if abs(ratio/f - 1) < 0.05:
        alert(f"{c}: median ratio ≈ {f} → possible unit change")
```
