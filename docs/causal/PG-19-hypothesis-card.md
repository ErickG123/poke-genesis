# PG-19 hypothesis card (template and contract)

Every generated card is a **proposal**. Co-occurrence is an association candidate, not a causal discovery.

| Field | Meaning |
|---|---|
| `hypothesis_id` | Stable opaque ID derived from the structured statement unless supplied |
| `context` | Explicit observation context or environment stratum |
| `antecedent` | Condition under which an intervention is applied |
| `intervention` | Action to randomize or compare |
| `outcome` | Observable binary event/measurement, not hidden game state |
| `alternative` / `null_hypothesis` | Competing prediction and no-practical-effect baseline |
| `evidence_refs` / `source_event_ids` | Traceable source observations; no names/paths of private assets |
| `status` | Starts as `proposed`; no generated card is accepted automatically |

All events eligible to seed gameplay cards must be real, non-privileged `VISION_ONLY` events explicitly marked `evidence_status=observed`. Synthetic fixtures are rejected. The current importer expects PG-19 `payload.pg19_role`, `value`, `context_id`, `simulated=false`, `evidence_status=observed`, and `evidence_ref` fields; legacy events lacking them are ignored or rejected, never inferred.
