# 06 — Consistency: Chart of Accounts, Signs, FX, Rounding, Periods, Intercompany

## Chart of accounts (CoA) mapping
- Multi-entity or post-acquisition data often has **different CoAs**. Build a mapping table: `entity, local_account → group_account, fs_line, mapping_version, effective_from`.
- Every local account must map (test: no unmapped accounts with balances). Unmapped → "Suspense – unmapped" + exception, never silently excluded.
- CoA changes mid-year: use effective-dated mappings so prior periods remain comparable.
- AI can **suggest** mappings from account names/descriptions (embeddings or LLM against the group CoA). Accountants approve them; the approved mapping table is the deliverable.

## Sign conventions
| Convention | Where |
|---|---|
| Debits positive, credits negative | Most GL tables |
| All positive + DR/CR indicator | Many exports |
| Natural sign (revenue positive) | FP&A/reporting |
Normalize to one convention at load time and document it. Test: total debits = total credits for every journal entry (`SUM(signed_amount) = 0` per entry).

## Foreign currency
- Store **transaction currency amount, functional currency amount, reporting currency amount, rate, rate type, rate date, rate source**.
- Rate types by policy (ASC 830 / IAS 21): monetary balance sheet items at closing rate; income statement often at average rate (as an approximation when appropriate); equity at historical rates; CTA arises on translation.
- Never re-translate historical posted amounts with today's rate in analysis without labeling it ("constant currency" analysis is a separate, labeled view).

## Rounding
- Sum unrounded detail, then round the total. Don't sum rounded lines (penny differences).
- Allocations: use largest-remainder rounding so allocated parts sum exactly to the total.
- Use DECIMAL arithmetic, never binary floating point, for money.

## Period & cutoff
- Distinguish **document date, posting date, service period, and payment date**. Cutoff testing uses service/receipt date vs posting period.
- Fiscal calendars (4-4-5, 52/53 week): map dates to fiscal periods through a calendar table, never by calendar month assumptions.
- Adjustment periods (period 13 / "adjusting period") must be included in annual totals and excluded from monthly trend analyses, or shown separately.

## Intercompany
- Match by counterparty, amount, currency, and reference; differences come from timing, FX, or misposting.
- Elimination entries must zero out both sides; residual differences are exceptions.

## Text consistency
- Vendor/customer names: normalize for matching (legal suffixes `Inc`, `LLC`, `Ltd`, punctuation), while keeping the legal name as recorded.
- JE descriptions: optional LLM extraction of structured info (invoice refs, periods) **for analysis only**.
