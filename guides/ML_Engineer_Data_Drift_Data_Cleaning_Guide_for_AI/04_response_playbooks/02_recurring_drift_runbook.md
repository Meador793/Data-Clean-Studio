# 04.02 — Runbook: Data That Drifts Every Few Weeks

Scenario: the data distribution shifts on a roughly 2–4-week rhythm (promotions, pay cycles, product releases, vendor batch changes, seasonal demand). Goal: the system keeps up **without** a human firefight each cycle.

## Design principles
1. **Expect drift, budget for it.** Make retraining routine and automated, but gated.
2. **Make cleaning drift-tolerant:** mapping tables for categories, unseen buckets, indicators for missingness, robust scaling, native-NaN models.
3. **Separate the fast loop from the slow loop:**
   | Loop | Cadence | What changes |
   |---|---|---|
   | Fast (daily/batch) | Every batch | Contract checks, quarantine, mapping-table additions, monitoring |
   | Medium (weekly) | Weekly | Recalibration, threshold tuning, review queue → new labels |
   | Slow (every cycle, 2–4 weeks) | Per drift cycle | Full retrain with refit cleaning artifacts, champion/challenger |

## Cycle checklist
**Daily (automated)**
- [ ] Contract/schema checks pass; quarantined batches = 0 (or ticketed).
- [ ] Null rates, unseen-category rates, dup rates within bands (per segment).
- [ ] PSI vs rolling window and vs training snapshot logged.
- [ ] Prediction distribution and estimated performance logged.
- [ ] New unmapped categorical values sent to the normalization queue.

**Weekly (semi-automated)**
- [ ] Review normalization queue; approve mappings (LLM-suggested + human).
- [ ] Realized performance on matured labels by cohort/segment.
- [ ] Calibration check; recalibrate if ECE exceeds the threshold.
- [ ] Review the % capped by outlier rules; if rising, flag for retrain.
- [ ] Spot-audit 1–2% of AI-cleaned values.

**Per cycle (2–4 weeks)**
- [ ] Assemble training window (see 04.03 for window choice).
- [ ] Exclude quarantined or incident periods; include post-change data.
- [ ] Refit cleaning artifacts + model together; version both.
- [ ] Evaluate: most recent slice (primary), golden set, segment metrics, vs champion.
- [ ] Shadow → canary → promote; archive the previous champion for rollback.
- [ ] Update reference snapshot for drift monitors to the new training data.
- [ ] Write the retrain decision record.

## If drift is truly cyclical (returns to earlier states)
- Add cycle-phase features (day-of-cycle, promo flag, pay-period flag).
- Keep a **model library** keyed by regime, and select by a regime detector (or ensemble with weights by recent performance).
- Use **same-phase reference windows** for monitoring so expected changes don't alert.

## Anti-patterns
- Retraining nightly on everything ("train on whatever came in"). It absorbs bugs and adds noise.
- Refitting imputers/encoders on live data without retraining the model.
- Raising alert thresholds until alerts stop.
- Clipping new-normal values as outliers for weeks.
