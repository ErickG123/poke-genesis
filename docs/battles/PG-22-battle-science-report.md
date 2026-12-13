# PG-22 battle science report

## Status: BLOCKED for game research

No real battle trace, move option, species identity, HP bar, turn, miss, critical, status or outcome was observed in this phase. The PG-13 battle contracts do not imply that a real battle was reached. The profile/ROM identity remains unmatched; no battle reference table or oracle was consulted.

`battle_science.py` preregisters trials from opaque IDs for visible action options, with equal frame budget, randomized order, separate run IDs, JOURNEY mode and rewind disabled. Agent view omits outcome contract and claim policy. A trial stores literal observed text/status, opaque opponent ID, turn, optional visible level and HP-bar ratios. It cannot store exact HP, type effectiveness or oracle fields. Summary is descriptive; `effectiveness_relation` is always null and `causal_claim=false`. Ten focused contract tests and the 239/1 skipped workspace test run passed, along with lint, compile, schema syntax and an empty CLI review that returned BLOCKED; details are in the private run manifest.

No rule revisions are made. No actual experiment card/results exist. Future reports need independently reviewed RGB/text refs, independent JOURNEY battles and contexts, and a post-run oracle/evaluator process isolated from agent inputs. Holdout generalization is still unimplemented; no conclusions can be generalized.
