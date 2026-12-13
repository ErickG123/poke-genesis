# PG-27 generation cards

Private raw manifests and responses are in `.local/runs/run-pg27-transfer-qwen-final-20261213/`. This committed summary contains no ROM or image data.

## Shared protocol

- Run: `run-pg27-transfer-qwen-final-20261213` (2026-12-13 UTC)
- Model: local Ollama `qwen2.5:3b`, SHA-256 `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`; Ollama 0.34.2
- Seed: 27013; temperature: 0; 256 generated tokens and 90 seconds maximum per arm
- Environment: `offline-ollama-protocol`; variant: `firered-title-text-only`; ROM hash: null because no game environment was used
- Mode: `VISION_ONLY`; no screenshots, emulator calls or external service requests
- All arms have the same caps: 0 game steps, 0 frames, 0 branches, 90 seconds and 256 output tokens
- All arms share code commit `3483f7ede31e8865b35e9912951c6ca3e9b794b6` and dirty tree fingerprint `23fa063fb890fa94291c6c9fa9de18efee7c5b79b4b1cb237e5ed7f8c59da4ea`
- Source prior: PG-18 claim `kg-078cd4d95049a932b2f3a505098d361879074d10` v3, status `inconclusive`, evidence refs `artifact-0412fe685b984df9` and `artifact-25787832dcfc7dcc`

## Arms

| Generation ID | Role | Inheritance | Outcome | Protocol observations |
|---|---|---|---|---|
| `gen-run-pg27-transfer-qwen-final-20261213-no_inheritance` | scientist | none | completed | Correctly emitted `unknown`, no inherited refs, and a structured proposal. 279 prompt tokens, 141 output tokens, 10,584.930 ms. |
| `gen-run-pg27-transfer-qwen-final-20261213-text` | scientist | text | completed | Emitted `unknown`, cited the exact claim and both evidence IDs, and preserved source uncertainty. 416 prompt tokens, 217 output tokens, 3,270.280 ms. |
| `gen-run-pg27-transfer-qwen-final-20261213-structured` | scientist | structured | completed | Emitted `unknown`, cited the exact claim and evidence IDs, and preserved source uncertainty. Its proposed control mixed neutral input with any other key, so the contrast is confounded despite passing structural validation. 468 prompt tokens, 222 output tokens, 3,485.160 ms. |

`completed` means the arm completed the bounded protocol and passed mechanical checks; it does not mean game success, truth, or learned behavior. The run-level scientific interpretation is `completed_inconclusive`.

## Limits

These are three serial calls to one pretrained model in one fixed order and one seed. Prior exposure of model weights to Pokémon is unknown. `no_inheritance` removes the PG-18 source from the prompt only. There was no gameplay, independent evaluator, blinded holdout, or distinct descendant policy. This card records prompt-level provenance handling only.
