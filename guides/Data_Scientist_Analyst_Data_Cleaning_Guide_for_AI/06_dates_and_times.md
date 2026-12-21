# 06 — Dates & Times

## Canonical rules
1. Store timestamps in **UTC** with an explicit time-zone-aware type (`TIMESTAMPTZ`, pandas `datetime64[ns, UTC]`), and keep the **original local tz** in a separate column when local behavior matters (store hours, "sales by local day").
2. Store dates (no time) as `DATE`, not midnight timestamps. Midnight UTC can be a different local day.
3. Record the **semantic** of each date: event time, ingestion time, effective date, posting date, report date.

## Parsing ambiguity
| Input | Ambiguity | Resolution |
|---|---|---|
| `03/04/2025` | March 4 (US) vs 3 April (EU) | Determine per **source**: scan for values with day > 12 to infer the format; never per-row guessing |
| `25-03-04` | Y-M-D vs D-M-Y | Same; use the source's metadata |
| Excel serial `45000` | Days since 1899-12-30 (Windows) | `pd.to_datetime(x, unit="D", origin="1899-12-30")`; Mac 1904 system exists |
| Unix epoch | seconds vs ms vs µs | Magnitude: ~1.7e9 s, ~1.7e12 ms, ~1.7e15 µs (for dates in the 2020s) |
| Two-digit years | `68` → 1968 or 2068 | Set an explicit pivot by domain (birthdates → past) |
| Partial dates | `2025-03`, `2025` | Keep precision column; impute to mid-period only with a flag (see Biostat guide) |

## Validity checks
- Future dates where impossible (birth date, transaction date after load time).
- Sentinels: 1900-01-01, 1970-01-01, 9999-12-31.
- Sequence logic: `created <= updated`, `order <= ship <= deliver`.
- **DST:** non-existent local times (spring forward) and ambiguous ones (fall back). Use `ambiguous=` / `nonexistent=` handling in `tz_localize`.
- Leap days: Feb 29 on non-leap years means a parsing error.

## Time-series gaps & duplicates
- Build a complete **calendar/spine** (all expected periods) and left join, so gaps become visible.
- Distinguish **"no event"** (fill 0) from **"no data"** (null) from **"closed/holiday"** (exclude).
- Duplicate timestamps: flows → sum; states → last (by ingestion time); readings → mean or median with a flag.
- Late-arriving data: use watermarks; mark periods as "provisional" until complete.

## Point-in-time correctness (critical for ML)
Features must use only information **available at prediction time**. Use as-of joins:
```python
pd.merge_asof(events.sort_values("ts"), features.sort_values("effective_ts"),
              left_on="ts", right_on="effective_ts", by="entity_id", direction="backward")
```
Using `updated_at` values that were overwritten later (no history) leaks the future. Prefer SCD2/snapshot tables.
