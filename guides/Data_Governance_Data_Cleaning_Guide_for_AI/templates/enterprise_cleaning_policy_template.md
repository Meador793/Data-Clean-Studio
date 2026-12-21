# Enterprise Data Cleaning Policy (template)

1. **Purpose & scope:** all datasets in the enterprise catalog; applies to humans and AI agents.
2. **Definitions:** cleaning, standardization, imputation, deduplication, entity resolution, quarantine, CDE, system of record.
3. **Policy statements**
   3.1 Raw data is retained immutably for <period>.
   3.2 Systems of record are corrected only through source-system processes.
   3.3 Imputation is prohibited in records of reference; permitted in labeled analytical derivatives per Standard S1.
   3.4 Duplicates are resolved per Standard S2 with reversible crosswalks.
   3.5 Outliers are flagged, not deleted, in shared layers.
   3.6 AI agents operate under the autonomy matrix and are registered in the AI inventory.
   3.7 Cleaning rules affecting CDEs require owner approval and automated tests.
   3.8 All cleaning is logged and lineage-captured.
4. **Roles & responsibilities:** (RACI)
5. **Exceptions:** process, approver, expiry.
6. **Monitoring & enforcement:** scorecards, audits.
7. **Review cycle:** annual.
