# PG-25 model card

## Implemented estimator

Discrete counts of `next_state_id` conditional on opaque `(action_id, context_id)`, with configurable Laplace smoothing. No pixel encoder, recurrent model, latent neural model, GPU or PyTorch training is implemented. Persistence and Hamming-nearest transition baselines are included.

## Data contract

Training transitions must be `VISION_ONLY`, have `state_id`, `action_id`, `next_state_id`, context, episode/variant IDs and evidence refs. Real path requires `simulated=false`, `evidence_status=observed`, visual/human-review provenance, train split, and episode/variant IDs disjoint from preregistered holdout. Synthetic software tests require explicit `synthetic_test_mode=true`, `simulated=true`, `provenance=test_fixture`, `evidence_status=synthetic`.

## Output and limitations

Every prediction is marked `evidence_status=predicted`, never written to `observed`. Unknown action/context yields unknown, not a fabricated outcome. Holdout reports have top-1 accuracy, multiclass Brier score and unknown rate, plus persistence/nearest neighbor comparisons. This is one-step categorical evaluation only; caller labels/splits need independent audit. Predictive association is not a causal intervention effect.

## Current model result

No real model was fit and no game metric is available. The only exercised fit is synthetic contract validation. See [evaluation status](PG-25-world-model-evaluation.md) and the private validation manifest.
