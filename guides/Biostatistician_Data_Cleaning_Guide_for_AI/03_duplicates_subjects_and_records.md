# 03 — Duplicates: Subjects, Visits & Records

## Subject-level duplicates (data integrity priority)
| Situation | Handling |
|---|---|
| **Re-screened subject** with a new subject ID | Legitimate per protocol if allowed; link IDs (SDTM `DM`/`SUPPDM` or a re-screening variable); count once in disposition |
| **Same person enrolled twice** (same or different site, "professional subjects") | Detect via DOB + sex + initials + site + biometric/ID tokens (privacy-preserving); escalate to clinical operations/QA; protocol violation handling per SAP (population flags) |
| **Same subject in two studies** (pooled analyses) | Link via sponsor-level subject identifier (`USUBJID` is study-unique; pooling needs a crosswalk) |
| Twins/siblings at the same site | Not duplicates; don't merge on DOB/address alone |

## Record-level duplicates
| Domain | Possible duplicate | Legit repeat |
|---|---|---|
| LB | Same test/time transferred twice by the vendor | Repeat test after hemolysis; unscheduled retest; local + central lab |
| VS | Same vital entered twice | Triplicate BP measurements by protocol (analyze the mean per SAP) |
| AE | Same event entered on two pages/visits | Recurrence after resolution = new episode; change in severity may be recorded as a new record per conventions |
| CM | Same drug recorded twice | Dose change creates a new record |
| ECG | Duplicate transfer | Triplicate ECGs (average) |

## Rules for repeated measurements per visit (from SAP)
- Choose the **analysis value** per visit: last non-missing within window, closest to the target day, average, or worst case (for safety). Set `ANL01FL` (analysis record flag) instead of deleting the others.
- Unscheduled visits: map into analysis visits by **visit windows** (05), or include only in worst-case/any-time summaries.

## Detection
- Key uniqueness tests on SDTM (`USUBJID` + `--TESTCD` + `--DTC` + `--SEQ` logic).
- Fuzzy AE duplicates: same subject, same MedDRA PT, overlapping dates → query to the site; never auto-delete.
