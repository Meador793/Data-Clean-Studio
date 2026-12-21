# 09 — Confidentiality & Disclosure Avoidance

## Legal frameworks (US examples)
Title 13 (Census Bureau), Title 26 (IRS FTI), CIPSEA (statistical agencies, confidential statistical information), the Privacy Act, HIPAA (health), FERPA (education), 42 CFR Part 2 (substance-use treatment), and state laws. Requirements govern access, use, linkage, and release.

## Disclosure risks created by cleaning
- Linking datasets increases re-identification risk.
- Fine geography + detailed demographics → unique individuals.
- Dedup/linkage crosswalks are sensitive files.
- Outlier lists (e.g., the highest-income household in a county) identify people.

## Methods
| Method | Use |
|---|---|
| Cell suppression (primary + complementary) | Tables with small counts (thresholds such as < 3, < 5, < 10, or < 11 for some CMS data, per agency rule) |
| Rounding / controlled rounding | Counts |
| Topcoding / bottom-coding | Income, age, extreme values |
| Coarsening | Geography and category collapse |
| Swapping | Census-style data swapping (pre-2020) |
| Noise infusion / **differential privacy** | Formal guarantees; used for the 2020 Census |
| Synthetic data | Public-use microdata alternatives; validate utility |
| Secure access | Federal Statistical Research Data Centers, secure enclaves |

## Rules for the agent
- Run disclosure checks on **every** table before release, including complementary suppression so suppressed cells can't be recovered from totals.
- Don't release small-cell counts even in charts or footnotes.
- Differences between overlapping tables can reveal suppressed cells. Check across the release.
- Document methods in the methodology note.
