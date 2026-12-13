# PG-21 experiment reports

## `campaign-pg21-interior-pilot-20261213` — exploratory pilot

- **Run:** `run-pg21-interior-pilot-20261213`; `manifest_complete_review_required`; `simulated=false`.
- **Scope:** one opaque interior context, three private branches (active fixed sweep, passive no-button, seeded-random), 16 frames each; 289.625 s wall time.
- **Outcome:** all 3 assignments and evidence bundles were accepted structurally. Selected RGB frames show the interior scene and different visible character placement in the active/random branches; some first-step frames are black during branch startup. This is a single-reviewer qualitative observation only, not a validated step count, clean comparison metric, or causal result. `scientific_result=null`, `effective_steps=null`.
- **Identity:** ROM game code BPRE, SHA-256 `575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d`; revision unknown. mGBA 0.10.5, commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`. Base snapshot `snapshot-54118643f3254797b9a8760625639b32`, frame 30763, SHA-256 `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`. Assignment/policy seeds: `20261213` / `20261214`.
- **Branches:** active `br-23b79e95e469fbf8` final frame `70f90788185a5035ae8618a1b3bb2a2e256d3ebc842c7e0575547da13064f9d7`; random `br-d5b67793deaba963` final frame `2e91965c429c28c27204eff5208d7748c7696d6f3a2e23297268e038acd34dc8`; passive `br-1fab2861587ce57d` final frame matches base `8c0c50aa21b78f31c7fea3410cf08865fc49141262fb0a65f1c4ff02028bb94c`.
- **Evidence:** raw action traces, 59 JSONL events and 19 versioned branch manifests per arm, 16 step PNGs per arm, runtime copies and full campaign reports are retained privately under `.local/runs/run-pg21-interior-pilot-20261213/`; every referenced step-PNG digest matched its file during audit.
- **Limits:** one dependent base snapshot; no independent replication, RNG/RTC control, validated visual observer, blinded oracle, independent image annotation, terrain labels, grass, encounter, collision, warp, or interaction outcome. No result was promoted to `observed`.

There are no statistical plots or confirmed mechanic rules. The prior empty-results CLI check under `.local/runs/run-pg21-validation-20261212/` remains a software-contract check and not a game run. Synthetic test rows remain excluded from game evidence.
