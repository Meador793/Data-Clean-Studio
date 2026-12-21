# 09 — Client Report / Proposal Data QC Checklist

## Identification
- [ ] Every security matched by CUSIP/ISIN/FIGI and **correct share class**
- [ ] Household accounts complete; no duplicate account feeds; held-away labeled

## Data integrity
- [ ] All figures have source + as-of date; dates aligned across comparison tables
- [ ] No vendor error strings (`#N/A …`) or placeholder values remain
- [ ] Missing figures shown as "N/A" with a footnote; none imputed
- [ ] Vendor conflicts above tolerance resolved per the source-of-record policy
- [ ] Corporate actions/distributions verified for extreme returns
- [ ] Stale prices flagged; illiquid/alternative valuations dated

## Performance
- [ ] Return type labeled (total/price; NAV/market; gross/net; TWR/MWR)
- [ ] Net-of-fee shown wherever gross is shown (per Marketing Rule/firm policy)
- [ ] Required periods (1/5/10-year or since inception) where applicable; no cherry-picking
- [ ] Benchmarks appropriate, same return type and currency
- [ ] Extended (pre-inception) performance labeled if used
- [ ] Hypothetical/backtested results only per policy, with disclosures

## Client data
- [ ] Cost basis complete or flagged; lot method correct
- [ ] Cash-flow classification verified for the period
- [ ] PII masked (account numbers last 4)

## Records & approvals
- [ ] Raw vendor pulls and calculation workbook retained (books and records)
- [ ] Compliance review where required (marketing materials, ratings usage)
- [ ] Advisor sign-off on recommendations
