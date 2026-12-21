# 06 — Duplicates: Trades, Quotes, Corrections, Vendor Overlaps

| Duplicate source | Description | Handling |
|---|---|---|
| Consolidated vs direct feeds | Same trade seen on the SIP and on a direct exchange feed | Use one source per study; dedup by exchange + trade ID |
| Trade corrections / cancels | Original print + correction/cancel message | Apply message semantics (e.g., TAQ correction indicators); never sum both |
| Multiple venues | Same instrument trading on many venues | Not duplicates; aggregate by design (volume across venues; price from the primary or a composite) |
| Vendor file re-delivery | Same day delivered twice, possibly revised | Keep the latest revision for "current" views; keep **as-delivered** versions for point-in-time research |
| Overlapping history loads | Backfills overlapping existing data | Upsert by (ID, timestamp, revision) |
| Reporting duplicates (regulatory: TRACE, MiFID, CAT) | Dealer/customer sides, agency/principal legs | Use dissemination rules / dedup flags documented by the regulator or vendor |
| Internal trade capture | Amendments, cancels, rebookings in OMS/trade stores | Use lifecycle event type + version; latest valid version only |
| Multiple share classes / listings | Distinct securities | Not duplicates at the security level |

## Timestamp duplicates
Many trades share a timestamp at coarse resolution. Use a sequence number; never collapse same-timestamp trades.

## Validation
- Daily volume vs exchange-reported consolidated volume.
- Trade counts by condition code vs historical bands.
- Position reconciliation: internal trade store vs custodian/clearing statements (for P&L/risk data).
