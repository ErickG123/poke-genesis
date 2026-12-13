# PG-20 scientist run card

## Current execution readiness

- State machine/journal implementation: available for local software validation.
- Scientific gameplay run: **BLOCKED**. PG-17 does not yet attest an isolated runtime/save worker, and PG-19 has no real action/outcome dataset. No real game experiment can be started from this run card.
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

The CLI only creates/verifies the run card and journal. It does not open a ROM, mGBA, send input, or train. Observation references are stored as caller-provided strings; the module does not verify that each reference resolves to an independently reviewed artifact.
