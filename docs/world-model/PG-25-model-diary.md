# PG-25 world-model diary

## 2026-12-12 — discrete transition contract

- PG-09 is visual pipeline PASS, but known PG-18 observed data is title-screen only; no eligible transition triples or holdout episodes/variants exist.
- No ROM, screenshot, map, atlas, oracle, GPU or emulator was opened/queried; no long training started.
- Implemented a small discrete conditional next-state model and persistence/nearest baselines. Predicted output cannot be written to observed data.
- Test records are explicitly synthetic (`simulated=true`, `test_fixture`, `evidence_status=synthetic`). The fixture-only holdout metric is not a FireRed score.
- First Ruff pass found import layout and dict-iteration issues; corrected. Initial unknown-action test exposed accidental smoothing into unseen action contexts; code now returns `unknown` instead.
- Later adversarial test added strict allowlist for transition fields and opaque evidence refs so arbitrary debug/filename metadata cannot enter the model.
- No planner rollout, multi-step generation, belief change or causal claim is produced.
- Next gate: independently reviewed VISION_ONLY transition triples across train and holdout episodes/variants, followed by observed-holdout review and a real baseline comparison.
