# 06 — LLM-Based Cleaning Under Drift

LLMs are excellent for normalizing the *new, weird values* that drift produces, but they introduce their own drift (model updates, prompt changes, non-determinism).

## Architecture
```
new raw value → mapping table hit? ─yes→ apply
                      │no
                      ▼
              rules / fuzzy match (≥ threshold) → add to mapping (auto)
                      │no
                      ▼
              LLM (pinned model version, temp 0, JSON schema, enum outputs)
                      │
         confidence ≥ 0.9 → add to mapping (auto, audited sample)
         0.6–0.9          → human review queue
         < 0.6            → leave raw + flag "UNMAPPED"
```

## Controls
1. **Pin the model version.** A provider upgrade is a change event: rerun the golden set before switching.
2. **Version prompts** like code; any change → golden-set eval.
3. **Golden set grows with drift:** each human-reviewed mapping becomes a test case.
4. **Monitor:** LLM call volume (a drift proxy: more unseen values), confidence distribution, review-queue size, disagreement rate on audits.
5. **Cache** decisions by normalized-input hash; the same raw value always maps the same way (determinism for training/serving parity).
6. **Never let the LLM change values that feed the label** or numeric facts; restrict it to categorical/text normalization and extraction.
7. **Privacy:** redact PII before calls; prefer in-database/in-region models.

## When the LLM sees a genuinely new concept
If many unmapped values cluster around something not in the canonical list (e.g., a new product category), the right outcome is **"propose new category" → human approves → vocabulary update → model retrain**, not forcing it into the nearest old category.
