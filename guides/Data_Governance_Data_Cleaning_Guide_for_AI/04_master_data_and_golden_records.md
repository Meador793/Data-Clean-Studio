# 04 — Master Data & Golden Records

## Governance decisions to make per domain (customer, vendor, product, employee, location)
1. **Implementation style:** registry (crosswalk only) · consolidation (golden record for analytics) · coexistence (golden record synced back) · centralized (MDM authoring).
2. **Match rules:** deterministic keys (tax ID, email, LEI, GTIN) and probabilistic features; thresholds for auto-merge, review, and no-match, approved by the steward.
3. **Survivorship rules** per attribute:
   | Attribute | Rule example |
   |---|---|
   | Legal name | Source precedence: ERP > CRM > web |
   | Email/phone | Most recent verified |
   | Address | Most recent validated (postal standardization) |
   | Consent / opt-out | **Most restrictive wins** (any opt-out is honored) |
   | Credit limit | Most conservative pending review |
   | Created date | Earliest |
4. **Unmerge procedure:** how false merges are reversed, and how downstream systems are notified.
5. **Stewardship queue SLAs:** review times for the uncertain match band.

## Golden record controls
- Persistent master ID independent of source IDs.
- Full lineage per attribute (which source, when, which rule).
- Match/merge decisions logged with scores and the rule version.
- Periodic false-merge and missed-merge audits (sampled precision/recall).

## AI in MDM
- Embedding/LLM matching is acceptable for **candidate generation and adjudication proposals**.
- Auto-merge thresholds for AI scores must be validated on labeled pairs and re-validated after model changes.
- Never merge on AI judgment alone where the merge affects legal, financial, or consent outcomes.
