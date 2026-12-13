# PG-21 campaign manifest and blind protocol

This is a protocol specification, not a record of gameplay. The real campaign is **BLOCKED**. The CLI creates a private preregistration and a separate agent task view under `.local/campaigns/PG-21/<campaign_id>`; it does not open mGBA, load the ROM, send inputs or write results. Development’s empty-results CLI check is archived under `.local/runs/run-pg21-validation-20261212/` and is explicitly not a game campaign.

Evaluation questions live only in `campaign-plan-private.json`. `agent-task.json` contains a generic instruction, strategy assignments, context IDs and matched budgets, without the private question bank. Use opaque `ctx-...` identifiers. The manifest does not include answers or terrain names. The evaluator must be run only after the agent run closes; this repo does not yet provide a separately permissioned oracle evaluator.

Active, passive and random conditions receive the same fixed frame budget per independent branch. Assignment order is seeded and preregistered. Logs must record exact frames, commands sent, effective steps, closed branch ID, protocol hash, and evidence references. A missing encounter or transition in a finite sample is reported as “not observed in this sample”; it cannot be promoted to evidence that the mechanic is absent.

The validator checks manifest integrity and completeness only. It does not establish that evidence references resolve, OCR labels are true, an oracle remained blind, or an emulator worker was isolated. Contract tests use synthetic rows and do not count as game results.
