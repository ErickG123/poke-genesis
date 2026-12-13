# PG-26 mission run report

- **Status:** PARTIAL — one real action sequence executed; mission goal not verified.
- **Date:** 2026-12-13 (review of run created 2026-12-12).
- **Private run:** `.local/runs/run-pg26-live-title-menu-retry1-20261212/mission-report-reconciled.json` and `mission-visual-review-final.json`.
- **Target:** local ROM registry ID `rom-575ba876bc795f23`, header `AGB-BPRE`, mGBA GUI Lua bridge 0.10.5; `simulated=false`.
- **Mode/objective:** `VISION_ONLY`; show the start menu, stopping before selecting any save/menu item.
- **Precondition:** operator reviewed title artwork and “PRESS START” in frame 460998 (hash `dea338…e35a`). No atlas/oracle was consulted.
- **Plan:** experimental skill `open_title_menu_experimental_v1`; START (mask 8) for 15 frames, then neutral for 2 frames; request budget 60,000.
- **Execution:** adapter accepted START frames `[461002, 461017]`, then neutral `[461021, 461023]`. Captures and event log are private and SHA-256 listed in the visual review.
- **Observed outcome:** captured action frames retain title artwork; no menu choices or cursor are visible. Mission outcome is `inconclusive_goal_not_verified`; adapter completion does not mean task success.
- **Interventions/failed procedure:** an earlier runner attempt exited on stdin EOF before sending input (`cancelled_before_action`). A subsequent retry with a longer neutral wait was aborted before action because the mGBA scripting window exposed disabled script-loading controls; the runner was interrupted while waiting for the bridge and did not produce a valid run report. These do not add mission outcomes.
- **Safety and coverage:** no save/menu item selected, no save or ROM writes requested, no external data sent, and no write to `observed`. No skill was promoted; gameplay coverage stays 0/unknown.
- **Remaining gates:** obtain a verified successful mission transition with independently reviewed evidence; establish an eligible isolated worker and common task/budget; compare against an eligible RL baseline. Until those prerequisites exist, MISSION-REAL is partial and COMPARE-RL blocked.
