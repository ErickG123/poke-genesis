# PG-21 campaign diary

## 2026-12-12 — protocol implementation

- **Observed dependency state:** PG-20 PARTIAL; PG-17 branch worker is not attested. No actual terrain/encounter gameplay dataset is present.
- **Operator action:** did not open mGBA or issue game input because the selected ROM/save runtime is unknown and there is no isolated worker.
- **Design decision:** use opaque `ctx-` context identifiers; keep evaluation questions in a private local manifest and emit a reduced agent task; equal frame and branch allocations across active/passive/random.
- **Software checks:** fixtures use made-up context IDs and manifests in isolated test data. They do not describe FireRed locations, action outcomes, terrain types or encounter rates.
- **Failed attempt retained:** first Ruff pass reported missing `Any` and import formatting; corrected before the final validation.
- **Final CLI review:** preregistration smoke created six planned assignments and review of an empty result file returned `blocked`, with `mechanic_conclusion=null`. This is a fail-closed CLI check, not a campaign with zero discoveries.
- **Open:** isolated worker, visual labels, reviewed event evidence, separate oracle evaluator, real matched-budget campaign, maps, encounter table and plots.

Full commands, durations, exit codes, versions and outputs: `.local/runs/run-pg21-validation-20261212/validation-run.json`.
