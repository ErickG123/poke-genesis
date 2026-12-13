# PG-23 campaign diary

## 2026-12-12 — scheduler and coverage checks

- Pre-edit inspection confirmed observed atlas supports cells/frontiers but no map observations with trustworthy denominator. PG-20/21/22 protocols do not establish journey runtime.
- No emulator, ROM, save, reference atlas or battle oracle opened or queried.
- Implemented an opaque target planner over caller-provided observed targets; tasks with unknown prerequisites block. Campaign costs/priorities are caller assumptions, not learned values.
- Implemented coverage with null denominator unless an explicit reviewed scope is provided, plus a non-mutating diff between observed snapshots.
- Initial budget test failed because its assertion selected the first blocked task instead of the eligible task deferred by budget; corrected to assert by task ID.
- Initial CLI smoke also failed because PowerShell serialized a one-item collection as a JSON object while the planner contract requires an array. Added a typed container guard that returns a clear error and adjusted the replay fixture to serialize an array; this failure is retained in the validation manifest.
- A later CLI rerun targeted an existing output file and was rejected by exclusive-create policy; the clean smoke was repeated with a new output path. No output was overwritten.
- All test fixtures are synthetic software inputs. No FireRed progression claims or region reports were produced.
- Next: isolated worker, actual journey evidence, reviewed area/scope inventory and human action log.
