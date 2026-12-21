# 09 — Returns, Cancellations & Negative Quantities

| Event | Effect on demand | Effect on revenue | Effect on inventory |
|---|---|---|---|
| Cancel before fulfillment | Policy: usually excluded from fulfilled demand; may count as "demand signal" in some models | Reversed | None (allocation released) |
| Cancel due to stockout | **Was demand** (censored fulfillment) | Reversed | — |
| Return (refund) | Gross demand unchanged; net sales reduced | Refund (by return date) | Returns to stock after inspection (or scrap) |
| Exchange | Original demand stands; new item shipped | Usually neutral | Swap |
| Partial refund (no return) | No change | Reduced | None |
| Chargeback | — | Reversed, plus fees | — |

## Rules
- Keep returns as separate transactions linked to the original order line; analyze the **return rate by original order date** (cohort), not by return date, for product quality analytics.
- Never net returns against sales in demand history used for replenishment of the sale date, unless the method requires it. Model returns separately (return rate × sales, plus lag).
- Return reason codes: normalize free text with a mapping table (LLM-assisted, human-reviewed) into a fixed taxonomy (size/fit, damaged, not as described, changed mind, late delivery, fraud).
- Watch for return fraud patterns (wardrobing, empty-box returns): flag for loss prevention, don't "clean".
