# PG-24 adaptation report

## Status: BLOCKED for game adaptation

No modified FireRed variant was built, booted, or played. The local ROM was not read or modified in this phase. No patch, decomp source, toolchain, or build/license compatibility was available and verified for a lawful local variant. The base hash remains an existing registry value outside this module; no new ROM hash was computed.

`variants.py` implements a private manifest contract, HMAC-keyed train/dev/test split commitment, and a strict allowlist for agent task views. A software fixture is represented with `target=none`, `simulated=true`, no ROM/patch hash and no game-semantic changes. It cannot be passed to the real agent view. This fixture checks the data contract only; it does not simulate a modified FireRed world.

No adaptation metric, surprise score, belief revision or holdout result exists. Future work needs a verified local build/patch with before/after base-hash evidence, boot and playability refs, private semantic truth, holdout manifest locked before training/adaptation, and an evaluator separated from agent-visible process/files. Base ROM and save remain immutable.
