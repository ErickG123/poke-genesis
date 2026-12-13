# PG-20 initial benchmark

## Result

One real scientist-versus-random comparison was executed at one base snapshot with matched branch and frame budgets. The scientist arm used fixed UP actions; the seeded random arm selected among four directions. A no-op control was included. This is a single paired observation, not a benchmark estimate: there are no independent snapshot replications, RNG/RTC control, blind oracle evaluation, or outcome labels. Benchmark conclusion remains **PARTIAL / insufficient evidence**; no comparative score, discovery count, efficiency estimate, or winner is reported.

The first comparison attempt (`run-pg20-policy-comparison-20261213`) was uninformative because all random choices happened to be UP, matching the fixed policy exactly. A subsequent 16-step random walk (`run-pg20-policy-walk-retry-20261213`) produced a different final pixel hash from scientist and no-op. This only records image-hash divergence; it does not show better play, discovery, or a causal effect. The earlier retry with a no-op step-count validation defect (`run-pg20-policy-walk-20261213`) is retained as a failed integration cycle and excluded from completed scientist cycles.

## Software contract checks only

The PG-20 unit suite exercises deterministic question ordering/deduplication, state order, hash-chain tamper detection and resume, pause/resume, finite budget enforcement, synthetic/real evidence separation, worker fail-closed behavior, and report creation. A real equal-frame/equal-branch comparison now exists for one snapshot, but unit tests and that single pair cannot substitute for independent replications or blind evaluation.

## Unlock conditions

1. PG-17 provides distinct independently prepared base snapshots and verified isolated workers per branch.
2. PG-19 receives independently reviewed VISION_ONLY action/outcome events and can run preregistered experiments.
3. An oracle evaluation process is separated from agent-visible stores and operates only after each run.
4. Execute multiple scientist and random comparisons against matched frame and branch budgets across independent snapshots; retain manifests, journal hashes, errors, and analysis.
