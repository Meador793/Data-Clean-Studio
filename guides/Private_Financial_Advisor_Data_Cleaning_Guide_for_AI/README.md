# Private Financial Advisor — Data Cleaning Guide for AI
*(Stocks, ETFs, mutual funds, and client portfolio data from Morningstar, Bloomberg, and custodians)*

> **Purpose:** Guide an AI agent cleaning security and fund data pulled from **Morningstar** (Direct, Office, data feeds) and **Bloomberg** (Terminal, Excel add-in, data license), plus **custodian/portfolio data** (positions, transactions, cost basis), so research, proposals, performance reports, and client reviews are accurate and compliant.

## What's different for an advisor
1. **Client-facing accuracy and regulation:** numbers go into client reports and recommendations. Errors can mislead clients and violate rules (SEC Marketing Rule, books-and-records, fiduciary duty / Reg BI suitability).
2. **Vendor methodology differences:** Bloomberg and Morningstar can disagree legitimately (return methodology, expense ratio definitions, category assignments, as-of dates).
3. **Share classes and identifiers:** the same fund has many share classes with different fees and histories.
4. **Client data:** positions across custodians, held-away accounts, cost basis, and tax lots. Mistakes affect taxes and real money.
5. **Licensing:** vendor data use and redistribution are contract-restricted.

## Folder map
| File | Decides |
|---|---|
| `00_agent_operating_rules.md` | Compliance-first guardrails, no autonomous advice, data licensing, client privacy |
| `01_data_sources_and_extraction.md` | Bloomberg/Morningstar/custodian extraction pitfalls |
| `02_identifiers_share_classes_tickers.md` | Ticker vs CUSIP/ISIN/FIGI/SecId; share-class mapping |
| `03_missing_values_and_vendor_error_codes.md` | **Decision tree**: #N/A codes, blanks, not-applicable fields |
| `04_vendor_conflicts_bloomberg_vs_morningstar.md` | Which source wins for which field, and how to reconcile |
| `05_returns_and_performance_data.md` | Price vs total return, NAV vs market, TWR vs MWR, gross vs net |
| `06_client_portfolio_and_custodian_data.md` | Positions, transactions, cost basis, duplicates across accounts |
| `07_outliers_corporate_actions_stale_prices.md` | Splits, spin-offs, stale/illiquid prices, extreme returns |
| `08_fund_data_expenses_holdings_ratings.md` | Expense ratios, holdings lags, categories, ratings, fund events |
| `09_client_report_compliance_checklist.md` | Pre-delivery checklist for proposals and reports |
| `templates/` | Data source log, security master, reconciliation, report QC |
