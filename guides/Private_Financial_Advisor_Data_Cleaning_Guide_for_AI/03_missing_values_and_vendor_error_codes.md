# 03 — Missing Values & Vendor Error Codes

## Bloomberg Excel error strings (examples; treat as data, not values)
| String | Meaning | Action |
|---|---|---|
| `#N/A N/A` | No data for that field/date | Missing. Check the date range, field availability, or the alternative field |
| `#N/A Field Not Applicable` | Field doesn't apply to this security type | **Structural N/A**: don't impute, display "N/A" |
| `#N/A Invalid Security` | Ticker/yellow key not recognized | Identifier problem: fix the security syntax |
| `#N/A Invalid Field` | Field mnemonic wrong | Fix the field |
| `#N/A Requesting Data...` | Still loading at the time of copy | Re-pull; never save this as data |
| `#N/A History` / similar | History not available for the range | Shorter range or a different source |
Also normalize Morningstar blanks, `--`, `N/A`, and Excel errors (`#VALUE!`, `#DIV/0!`).

## Decision tree
```
Missing value for security S, field F, date D
│
├─ Error/placeholder string?         → classify via the table above; fix extraction first
├─ Structurally not applicable?      → e.g., P/E for an ETF in some sources, yield for a non-dividend
│                                       stock (0, not missing), expense ratio for a stock
│                                       → display "N/A" / 0 with meaning; no imputation
├─ Security didn't exist yet?        → e.g., 10-yr return for a 6-yr-old fund → "N/A"
│                                       (don't substitute category average; if showing
│                                       extended or since-inception figures, label them)
├─ Not yet published?                → e.g., month-end NAV return before the vendor
│                                       finalizes → wait or use the preliminary value labeled "prelim"
├─ Vendor gap?                       → Use the secondary vendor (reconciled, documented)
│                                       or show "N/A" with a footnote
└─ Client data missing (cost basis, acquisition date)?
                                     → "Basis unknown" (custodian marks as uncovered/
                                       noncovered); request from the client/prior custodian;
                                       never assume basis = current value or 0 in tax
                                       analysis without explicit labeling
```

## Analysis vs client-facing
- **Internal screening/research:** you may exclude securities with missing key fields, or use category medians to rank, with disclosure in the internal notes.
- **Client-facing:** no imputed figures. Use "N/A" plus a footnote.
