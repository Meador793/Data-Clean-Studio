# 04.01 — Drift Triage Decision Tree (master)

```
ALERT (drift metric / null rate / perf drop / prediction shift)
│
├─ STEP 1: Is the pipeline healthy?
│   ├─ Schema hash changed?                       → SCHEMA DRIFT → block/alias (03.03)
│   ├─ Row count / dup rate / freshness abnormal? → INGESTION ISSUE → quarantine, backfill
│   ├─ Spike at a single exact value?             → SENTINEL DRIFT → map to null, fix upstream
│   ├─ Median ratio ≈ round factor?               → UNIT DRIFT → convert, confirm owner
│   ├─ Drift only in cleaned layer, not raw?      → CLEANING BUG → fix code; roll back artifact
│   └─ Drift starts at a deploy/vendor change?    → SEMANTIC DRIFT → confirm, version definition
│        any YES → treat as DATA QUALITY. Do NOT retrain. Fix → re-score affected window.
│
├─ STEP 2: Is the drift material to the model?
│   ├─ Feature importance-weighted drift low AND estimated/realized perf within SLA
│   │     → LOG & WATCH (no action). Widen review cadence if recurring.
│   └─ else ↓
│
├─ STEP 3: What kind of real drift?
│   ├─ Seasonal/recurring (matches last cycle's pattern)?
│   │     → Expected. Use the seasonal reference; ensure seasonal features; consider a
│   │       seasonal model or a model library. No emergency retrain.
│   ├─ Prior/label shift only (P(y) moved; P(X|y) stable)?
│   │     → RECALIBRATE (Platt/isotonic on recent labeled data) or adjust thresholds /
│   │       priors (EM-based prior adjustment). Cheaper than retraining.
│   ├─ Covariate shift, performance stable?
│   │     → Monitor; optionally importance-reweight at the next scheduled retrain.
│   ├─ Covariate shift + performance drop, or concept drift?
│   │     → RETRAIN (04.03): recent window or recency-weighted; refit ALL cleaning
│   │       artifacts with the model; validate on the most recent holdout slice.
│   └─ Sudden regime change (policy, market event)?
│         → Retrain on post-change data only (may be small: use simpler models,
│           strong regularization, or transfer/fine-tuning); consider a rule-based
│           fallback meanwhile.
│
└─ STEP 4: Release gate
      golden set ✓ · recent backtest ✓ · beats champion on latest slice ✓ ·
      segment fairness check ✓ · shadow/canary ✓ · rollback plan ✓ → promote
```

## Severity matrix
| Severity | Condition | Response time |
|---|---|---|
| SEV1 | Schema break / model receiving garbage / perf collapse | Immediate: fallback/rollback |
| SEV2 | Top-feature drift + estimated perf drop beyond SLA | Within 1–2 days |
| SEV3 | Moderate drift, perf OK | Next scheduled cycle |
| SEV4 | Low-importance feature drift | Log only |
