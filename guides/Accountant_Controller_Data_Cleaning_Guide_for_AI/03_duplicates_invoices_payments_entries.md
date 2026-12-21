# 03 — Duplicates: Invoices, Payments, Journal Entries, Bank Lines

Duplicate payments are among the most common and most recoverable AP losses. Detection must be aggressive; **resolution is always human.**

## Duplicate types in accounting
| Type | Example | Legit? |
|---|---|---|
| Same invoice entered twice | Same vendor, invoice #, amount | No |
| Invoice # formatting variants | `INV-00123`, `INV123`, `123`, `I0123` | No |
| Same invoice under two vendor records | Vendor master duplicate | No |
| Statement vs invoice | Vendor statement paid as if it were an invoice | No |
| PDF + paper / email + portal submissions | Same invoice, two channels | No |
| Recurring charges | Monthly rent, same amount, different periods | **Yes** |
| Installments / progress billing | Same contract, same amount, different milestone | **Yes** |
| Split invoices | Invoice split to stay under an approval limit | Not a duplicate, but a **control red flag** |
| Reversal + re-entry | JE posted, reversed, re-posted | Yes, but the net effect must be verified |
| Bank lines | Same amount/date, two transactions | Often legit (two equal deposits); verify with reference IDs |
| Extract duplicates | Join fan-out, overlapping extract dates | No: fix the extract |

## Detection rules (layered)
| Tier | Match keys | Confidence |
|---|---|---|
| 1. Exact | vendor_id + invoice_no + amount | Very high |
| 2. Normalized invoice # | vendor_id + normalize(invoice_no) + amount | High |
| 3. Amount + date window | vendor_id + amount + invoice_date ± 7–30 days | Medium |
| 4. Cross-vendor | normalize(vendor_name/tax_id/bank_account) + invoice_no + amount | Medium (vendor master dup) |
| 5. Near amount | vendor + invoice_no + amount within 1% or transposed digits | Low–medium |
| 6. Split detection | same vendor, same day/week, amounts summing above the approval limit, each below it | Control exception |

**Invoice number normalization:** uppercase; strip spaces, punctuation, and prefixes (`INV`, `#`, `NO`); strip leading zeros; watch for O↔0 and I↔1 confusions.

```sql
-- Tier 2 example
WITH n AS (
  SELECT *, REGEXP_REPLACE(UPPER(invoice_no), '^(INV|INVOICE|NO|#)|[^A-Z0-9]', '') AS inv_norm
  FROM ap_invoices
), n2 AS (SELECT *, LTRIM(inv_norm, '0') AS inv_key FROM n)
SELECT vendor_id, inv_key, amount, COUNT(*) AS n, ARRAY_AGG(invoice_id) AS ids
FROM n2 GROUP BY vendor_id, inv_key, amount HAVING COUNT(*) > 1;
```

## Resolution workflow
1. Classify each candidate (true duplicate / legit repeat / needs info).
2. **Unpaid duplicate:** place on hold → AP voids per policy.
3. **Paid duplicate:** recovery request to the vendor (credit memo or refund), track to closure, and record the receivable.
4. Root cause: vendor master dup? missing PO match? control gap?
5. Log everything in `templates/exception_log.md`.

## Journal entry duplicates
- Same amount, accounts, and description posted twice (often a manual upload re-run): compare by entry hash (date, accounts, amounts, description) and source batch.
- Recurring entries posted twice in a period: check against the recurring schedule.
- Fix via a reversing entry (proposed), never deletion.

## In extracts (analysis copies)
Removing extract duplicates (join fan-out, overlapping pulls) is fine **if** the result re-ties to the TB/subledger. Document it.
