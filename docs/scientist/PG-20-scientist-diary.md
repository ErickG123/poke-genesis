# PG-20 scientist diary

## 2026-12-12 — implementation and readiness review

- **Reference/contract:** prompt PG-20 requires an observe → question → hypothesize → plan → experiment → analyze → revise → publish → select-next loop, budgets, replayable journal, blind post-run oracle, random explorer comparison and short real FireRed session.
- **Observed repository state:** PG-12/17/18/19 are PARTIAL. PG-18's real image evidence is limited to the title screen; PG-19 has no real eligible action/outcome events; PG-17 lacks an attested isolated experiment worker.
- **Decision:** implement the auditable local state machine, finite budget accounting, append-only chain, deterministic caller-heuristic scheduler, synthetic provenance gates, pause/resume and report export. Leave live play blocked; do not use GUI, ROM, save or oracle.
- **Experiment:** unit and CLI checks use local temporary directories and synthetic software fixtures only. Their outputs are contract tests, not discoveries or a benchmark against a random game-playing agent.
- **Failure retained:** first focused run had one failing assertion because the report correctly captures the journal head before appending its own publication event; the assertion was corrected to compare against that preceding hash.
- **Final validation:** 14 focused tests passed; workspace suite ran 220 tests with 1 skip. Ruff, compileall, JSON syntax parsing and synthetic CLI create/resume smoke returned exit 0. Full outputs and durations are in `.local/runs/run-pg20-validation-20261212/validation-run.json`.
- **Open issues:** no blind oracle evaluator or equal-budget random-vs-scientist gameplay comparison is available; no FireRed discovery can be reported.
