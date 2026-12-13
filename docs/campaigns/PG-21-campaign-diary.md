# PG-21 campaign diary

## 2026-12-12 — protocol implementation

- **Observed dependency state:** PG-20 PARTIAL; PG-17 branch worker is not attested. No actual terrain/encounter gameplay dataset is present.
- **Operator action:** did not open mGBA or issue game input because the selected ROM/save runtime is unknown and there is no isolated worker.
- **Design decision:** use opaque `ctx-` context identifiers; keep evaluation questions in a private local manifest and emit a reduced agent task; equal frame and branch allocations across active/passive/random.
- **Software checks:** fixtures use made-up context IDs and manifests in isolated test data. They do not describe FireRed locations, action outcomes, terrain types or encounter rates.
- **Failed attempt retained:** first Ruff pass reported missing `Any` and import formatting; corrected before the final validation.
- **Final CLI review:** preregistration smoke created six planned assignments and review of an empty result file returned `blocked`, with `mechanic_conclusion=null`. This is a fail-closed CLI check, not a campaign with zero discoveries.
- **Open:** isolated worker, visual labels, reviewed event evidence, separate oracle evaluator, real matched-budget campaign, maps, encounter table and plots.

Full commands, durations, exit codes, versions and outputs: `.local/runs/run-pg21-validation-20261212/validation-run.json`.

## 2026-12-13 — isolated interior pilot

- **Preflight:** confirmed the BPRE source ROM hash against the private registry and used snapshot `snapshot-54118643f3254797b9a8760625639b32` in `VISION_ONLY`/`LAB`. The existing user mGBA process was PID 25408 and was not controlled. Workers used per-branch private ROM/save/config paths.
- **Execution:** mGBA 0.10.5; fixed clockwise direction sweep, no-button passive arm, and seeded uniform directions. Each received 16 one-frame calls from the same base snapshot. All three branches completed; each produced 16 step PNGs, 59 event records and 19 branch-manifest versions. The full run took 289.625 seconds.
- **Operator observations:** selected frames visually show the interior room and different character placement in active/random branches; passive final frame hash matches the base image. Some first-step frames in active/passive branches are black, suggesting a startup/rendering transient. This informal visual inspection is not independent annotation and does not establish effective movement steps or causality.
- **Integrity:** all step-PNG references matched SHA-256 hashes of the corresponding private image files. Worker identities recorded `simulated=false` and `process_running=false` after completion. The original ROM hash after the run remained `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`.
- **Outcome:** manifest completeness only; `scientific_result=null`, `effective_steps=null/unknown`, no map/terrain/encounter claim, no change to `observed`. The three branches are dependent because they share one snapshot; RNG/RTC and independent review are unavailable.
- **Artifacts:** `.local/runs/run-pg21-interior-pilot-20261213/campaign-report.json`, `.local/runs/run-pg21-interior-pilot-20261213/campaign-results-partial.json` (its internal status is `branches_complete`; filename reflects the original writer path), per-branch journals/manifests/images; preregistration and task are under `.local/campaigns/PG-21/campaign-pg21-interior-pilot-20261213/`. The run card captured base HEAD `641c6c96a4db189c23f5b1c4025f08755b9115e4` while PG-21 implementation files were dirty; private source copies and hashes are archived in `.local/runs/run-pg21-interior-pilot-20261213/source/source-manifest.json`.
- **Runner correction:** successful future runs will use `campaign-results-execution.json`; interrupted/failed runs continue to use `campaign-results-partial.json`. Existing private artifacts were preserved as written.

The final phase report records commands, source and test validation. This pilot does not satisfy the terrain/encounter completion gate.

- **Validation-command issues retained:** two initial Ruff calls used an unavailable venv executable or the desktop subdirectory as cwd; the corrected root invocation passed. Two first-draft audit scripts also exited nonzero due to an assumed return field and to treating repeated passive-frame hashes as invalid; the corrected audit passed. These were validation script/invocation mistakes, not campaign worker failures. Details and exit codes are in the private validation manifest.

## 2026-12-13 — completion campaign and route probes

- **Preregistration:** `campaign-pg21-interior-128f-20261213`, protocol SHA-256 `8cff08028eef6bfb26f99c9df26dcb7809401f94896d67ce99d481fc3c0f9e0f`. Agent task remained generic; question bank was held in the private campaign plan. No atlas/oracle access.
- **Execution:** `run-pg21-interior-128f-20261213`; mGBA 0.10.5, BPRE ROM hash unchanged, `VISION_ONLY`/`LAB`, 3/3 real branches accepted. Active, random and passive each used 4 commands × 32 frames (128 frames); 114.718 seconds reported. Four image checkpoints per branch were preserved. Original user ROM was not modified.
- **Observed outputs:** distinct checkpoint RGB hashes were active 4/4, random 4/4, passive 1/4. This is a descriptive image-hash count only. `effective_steps=null`, `scientific_result=null`; no claim was added to observed coverage. Branches share one starting snapshot; RNG/RTC not controlled.
- **Route probes:** real, isolated probes for room exit/stairs, directional approaches and settle durations are in `.local/runs/run-pg21-route-*`. Outcomes included unchanged-room frames and transient black frames; no destination scene was stably confirmed. Failed/partial probes and images were preserved, not converted into positive warp evidence. No grass/encounter was accessed.
- **Plot:** `scripts/pg21_make_plot.py` reads the private `campaign-report.json`, verifies campaign ID and `simulated=false`, and generates the tracked descriptive SVG. It labels its counts as non-movement/non-performance data. Unit tests cover real-report handling and synthetic-report rejection.
- **Phase gate:** PASS for the prompt's required real accessible campaign, pre-run task/question separation, evidence and honest comparison report. The discovery goal itself remains open: there are no terrain/encounter or accepted gameplay rules. The next research campaign must use a relevant accessible context, independent starting snapshots, a validated observer and controlled/recorded RNG/RTC.
- **Run artifact:** `.local/runs/run-pg21-interior-128f-20261213/campaign-report.json` and `campaign-results-execution.json`; private campaign plan/task/run card and branch evidence are under `.local/campaigns/PG-21/campaign-pg21-interior-128f-20261213/` and `.local/runs/run-pg21-interior-128f-20261213/`.
