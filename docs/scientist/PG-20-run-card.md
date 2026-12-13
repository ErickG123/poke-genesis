# PG-20 scientist run card

## Current execution readiness

- State machine/journal implementation: available for local software validation.
- Scientific gameplay run: **PARTIAL**. `scripts/pg20_live_investigation.py` can run a bounded real VISION_ONLY comparison (fixed-UP heuristic / seeded random directional policy / no-op) through PG-17 BranchManager when given a verified private PG-17 snapshot. It verifies registered ROM hash, snapshot provenance and equal-frame arms, and writes artifacts under `.local/`. A single paired run is not enough to compare policy performance.
- Agent access: `VISION_ONLY`; no atlas/oracle reader or privileged fields are wired into this component.
- Synthetic mode: explicit `--simulated`; evidence is tagged `synthetic` and cannot be represented as a gameplay result.

## Resource defaults in CLI

10 cycles, 1,000 steps, 30,000 frames, 10 branches, 1,800 active seconds and 10,000,000 journal bytes. These are software guardrails, not validated gameplay capacity. Runs are private under `.local/scientist/runs/<run_id>`; creation fails if that directory exists.

## Operator commands

```powershell
$env:PYTHONPATH = 'python'
python scripts/pg20_scientist.py create smoke-pg20 --simulated
python scripts/pg20_scientist.py status .local/scientist/runs/smoke-pg20
```

The CLI above only creates/verifies a synthetic run card and journal. For the real path, the operator selects an existing PG-17 snapshot ID and the installed mGBA executable:

```powershell
$env:PYTHONPATH = 'python'
python scripts/pg20_live_investigation.py --run-id run-pg20-unique --snapshot-id snapshot-<id> --frames 16
```

Each of the three isolated mGBA workers opens a visible window. In each window, open **Ferramentas > Scripting**, focus the bottom command field, paste the exact `dofile("...")` printed by that worker, and press **Executar**. Match each window using the printed process ID and branch ID; do not load a worker script into the user's original mGBA session. ROM copies and saves are private under `.local/runs/<run-id>/branches/`. A completed software cycle alone does not qualify as the random-explorer comparison, independent replication or blind oracle evaluation.
