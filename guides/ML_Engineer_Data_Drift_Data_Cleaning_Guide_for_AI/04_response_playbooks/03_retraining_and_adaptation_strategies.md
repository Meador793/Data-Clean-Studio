# 04.03 — Retraining & Adaptation Strategies

## Training-window choice
| Strategy | How | Best when |
|---|---|---|
| Expanding window | All history | Stable concept; rare events need history |
| **Sliding window** | Last N weeks | Concept changes; old data misleading |
| **Recency weighting** | Sample weight = exp(−λ·age) | Gradual drift; keep history but favor recent |
| Post-change only | Data after a regime break | Sudden drift |
| Regime-matched | Train on past periods resembling the current regime | Recurring drift |
Tune N or λ by **backtesting**: simulate retraining at past cycle boundaries and score on the following period.

## Adaptation options (cheapest first)
1. **Threshold adjustment:** decision threshold re-optimized on recent labels.
2. **Recalibration:** Platt/isotonic on recent data; handles prior shift.
3. **Prior-shift correction:** EM-based adjustment of class priors (Saerens et al., 2002) when labels are scarce.
4. **Importance reweighting:** weight training rows by p(current)/p(reference), estimated via the domain classifier; handles covariate shift.
5. **Warm-start / fine-tune:** continue training on recent data (boosting: add trees; NN: fine-tune).
6. **Full retrain:** new window, refit all cleaning artifacts.
7. **Online learning:** incremental updates (`river`, SGD, Vowpal Wabbit) for high-velocity streams; requires strong guards against poisoning and bugs.
8. **Ensembles over time:** weighted ensemble of models from different windows; weights by recent performance.

## Labels for retraining under drift
- **Label delay:** retrain on matured labels; for recent unlabeled data use semi-supervised methods or proxy labels with care.
- **Feedback loops:** if the model's decisions affect which labels you observe (approved loans only), use exploration/holdout groups or reject inference to avoid self-reinforcing bias.
- **Label quality drift:** monitor annotator agreement and label-source changes.

## Cleaning artifacts during retraining
| Artifact | At retrain |
|---|---|
| Imputer stats / KNN reference | Refit on the new training window |
| Outlier caps | Recompute; check how many recent values exceed old caps |
| Category vocab / rare grouping | Rebuild; include new categories above min frequency |
| Mapping tables (raw→clean) | Carry forward (they're cumulative knowledge), with version bump |
| Entity-resolution crosswalk | Keep stable IDs; version |
| Drift reference snapshot | Replace with the new training set profile |
