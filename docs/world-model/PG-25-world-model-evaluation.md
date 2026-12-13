# PG-25 world model evaluation

**Status: BLOCKED for FireRed.** There are no eligible observed transition sequences or episode/variant holdouts. Therefore no FireRed accuracy, Brier score, calibration, accumulated error or model-versus-baseline gain is reported.

The software evaluator supports one-step categorical next-state scoring and persistence/nearest baselines. It is exercised only with synthetic fixture rows. Multi-step rollouts, calibration curves, surprise scoring and equal-budget planner comparison are not implemented. Imagined predictions cannot become observations; no real planner integration is enabled.
