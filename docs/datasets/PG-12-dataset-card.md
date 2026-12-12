# PG-12 dataset card — observed atlas

- **Status:** no game dataset collected; no training dataset.
- **Run:** `run-pg12-validation-20261212` (private software validation only).
- **Contents:** seven software tests generate explicitly synthetic cells, edges, landmarks, warps, and action outcomes in memory. The private validation directory stores logs only; it contains no ROM bytes, save, screenshots, or extracted game assets.
- **Provenance:** hand-authored test fixtures marked `simulated=true` and `source=synthetic_fixture`.
- **Labels:** no game labels or reference-map comparisons.
- **Splits:** not applicable; no model training or evaluation dataset was created.
- **Privacy:** `.local/runs/` is ignored by Git. Observed atlas exports use a caller-supplied private root.
- **Limitations:** all contract/graph results are synthetic software evidence; they do not demonstrate map reconstruction, traversability, warp discovery, exploration, or return in FireRed.
- **Next gate:** capture private sequential frames during an authorized/manual session, annotate pose/cells and traversals independently, then re-run in VISION_ONLY and compare to reference only after the run.
