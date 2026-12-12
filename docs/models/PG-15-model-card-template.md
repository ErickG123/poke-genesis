# Model card template — PG-15

No trained model exists at PG-15 start. Complete one card per immutable version after registration; never fill metrics from planned runs.

| Field | Required record |
|---|---|
| Identity | opaque `model_id`, semantic/opaque `version`, `algorithm`, architecture, framework/version/lockfile |
| Provenance | training run IDs, mode, code commit, dirty tree hash, resolved config hash, seeds, hardware and budget |
| Data | dataset ID/version/hash, license/access, lineage, private grouped split manifest hash, train/validation/test counts |
| Artifacts | private relative path, format, bytes, SHA-256; never deserialize during registration/hash verification |
| Evaluation | metric names/version, evaluator and benchmark IDs, per-seed results, unknown/success labels, confidence intervals when computed |
| Limits | simulated/real provenance, leakage exclusions, environment/task limitations, resume/warm-start fidelity and known failures |

Supported registry formats currently are `safetensors` and `onnx`, whose files are hashed but not loaded. PyTorch/SB3 loader integration is absent. Checkpoint serialization, optimizer, replay-buffer and exact resume claims must remain unknown until an implementation and real validation exist.
