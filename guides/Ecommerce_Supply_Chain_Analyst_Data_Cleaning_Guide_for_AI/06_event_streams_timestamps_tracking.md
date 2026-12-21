# 06 — Event Streams, Timestamps & Tracking Data

## Carrier status normalization
Each carrier uses its own codes. Map them to a canonical lifecycle:
`LABEL_CREATED → PICKED_UP → IN_TRANSIT → OUT_FOR_DELIVERY → DELIVERED`
plus exceptions: `DELAYED`, `EXCEPTION`, `ADDRESS_ISSUE`, `RETURNED_TO_SENDER`, `LOST`, `DAMAGED`.
- Keep `carrier_code`, `carrier_description` (raw), `canonical_status`, `mapping_version`.
- Use a mapping table (rules → fuzzy → LLM for new descriptions → human review). Monitor the UNMAPPED rate.

## Ordering and dedup
- Order by **event time** (carrier scan time), not ingestion time. Carrier timestamps are often **local to the scan facility**: convert using the facility's time zone; if absent, infer from location (city/ZIP → tz).
- Dedup on (tracking, status code, location, event time).
- Status regressions (DELIVERED followed by IN_TRANSIT) → late-arriving earlier scans (re-sort) or a misdelivery/return. Classify, don't drop.

## Derived timing metrics
| Metric | Definition | Clean-data requirement |
|---|---|---|
| Click-to-ship | ship_ts − order_ts | Order ts in the customer/store tz; business-day calendar for SLAs |
| Ship-to-deliver (transit) | delivered_ts − first carrier scan | First carrier scan (not label creation) |
| On-time delivery | delivered_date ≤ promised_date | Promise date as shown at checkout (point-in-time) |
| Dock-to-stock | putaway_ts − receipt_ts | WMS event dedup |
Use business-day calendars per location (holidays, weekend operations).

## Missing events
- Missing PICKED_UP but DELIVERED exists → infer pickup ≤ first known scan; flag `inferred`.
- No events after LABEL_CREATED for N days → "never shipped" or "not scanned": reconcile with the WMS ship confirmation.

## Webhooks & CDC
At-least-once delivery → idempotent processing keyed on event IDs. Watermarks for late events; recompute affected daily metrics.
