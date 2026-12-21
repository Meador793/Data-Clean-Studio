# Retrain Decision Record — RDR-<id>

- **Trigger:** scheduled cycle / incident INC-… / performance SLA
- **Training window:** <start>–<end> · strategy: sliding / weighted (λ=…) / post-change
- **Excluded periods & why:**
- **Cleaning artifacts refit:** imputers ✓ caps ✓ vocab ✓ mapping vN ✓ reference profile ✓
- **Evaluation**
| Metric | Champion | Challenger | Slice |
|---|---|---|---|
| AUC | | | latest 2 weeks |
| Calibration (ECE) | | | latest 2 weeks |
| Golden set | | | — |
| Worst segment | | | — |
- **Decision:** promote / reject / shadow longer
- **Rollback plan:** previous bundle <version>
- **Approver:**
