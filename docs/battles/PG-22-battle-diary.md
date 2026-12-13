# PG-22 battle diary

## 2026-12-12 — study protocol and fail-closed trial validation

- No battle was reached or run. No ROM/save/atlas/oracle/mGBA interaction was performed.
- Implemented preregistration and trial summaries based on PG-13's frame evidence contract. The output stores only visible text, status/turn, opaque opponent ID, optional visible level and HP bar ratio.
- First Ruff attempt found import ordering and one nested test context; corrected before final run.
- Tests use synthetic-only records explicitly tagged `simulated=true`, `provenance=test_fixture`; normal production validator rejects them.
- No observed battle entities, rule revisions, matchups, effectiveness labels or metrics were created.
- Resume requires PG-17 isolated worker, PG-13 real battle UI/labels, independent JOURNEY runs and isolated post-run oracle assessment.
