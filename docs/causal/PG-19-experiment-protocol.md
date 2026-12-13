# PG-19 preregistered experiment protocol

## Before assignment

Declare the hypothesis/version, context, treatment/intervention, control, outcome, confounders and their controls, sample count per arm, independent replicate count, finite step/time budgets, randomization seed hash, alpha, minimum practical effect, missingness ceiling, multiple-comparison family size and stopping rule. The per-arm sample count must divide evenly across replicates. The canonical JSON hash binds the exact plan. The planner returns a separately balanced shuffled order for each replicate and does not drive an emulator.

## Execution and stopping

Run treatment and control in separate sessions/checkpoints or independently initialized branches. Preserve all planned assignments and deviations. Stop at the preregistered sample limit, budget exhaustion, safety abort or missingness ceiling. Do not peek to stop when results look favorable. Repeated runs from one checkpoint are not independent replication.

## Analysis

For a binary outcome, report arm counts, observed rates, missing fraction, risk difference, 95% Wilson intervals and a Newcombe-Wilson interval for the difference. Divide alpha by the declared comparison-family size (Bonferroni) when testing multiple hypotheses. No p-value or posterior probability is computed. Decision bounds respect the preregistered direction: increase/decrease require the interval to clear the practical-effect boundary; unknown direction requires an interval outside the equivalence band to support, or entirely inside the band to refute. Otherwise return `inconclusive`. Invalid randomization, uncontrolled confounders, missing preregistration, insufficient N or independent replications force `inconclusive`.

Fixtures may exercise every branch but must keep `simulated=true`. They are not game results. No real PG-19 experiment has been run because the available PG-17 bridge does not attest isolated runtime/save branches and no observed action/outcome trials are eligible.
