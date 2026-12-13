# PG-26 mission run report

- **Status:** PARTIAL — real START action executed; title menu goal not verified. Separate tutorial page transitions were observed in earlier runs but do not satisfy the menu mission.
- **Date:** 2026-12-13.
- **Private runs:** `.local/runs/run-pg26-live-title-menu-retry6-20261213/mission-report-reconciled.json` and `mission-visual-review.json`; earlier evidence remains in `.local/runs/run-pg26-live-title-menu-retry1-20261212/`.
- **Target:** local ROM registry ID `rom-575ba876bc795f23`, header `AGB-BPRE`, mGBA GUI Lua bridge 0.10.5; `simulated=false`.
- **Mode/objective:** `VISION_ONLY`; show the start menu, stopping before selecting any save/menu item.
- **Precondition:** operator reviewed title artwork and “PRESS START” in frame 460998 (hash `dea338…e35a`). No atlas/oracle was consulted.
- **Plan:** experimental skill `open_title_menu_experimental_v1`; START (mask 8) for 15 frames, then neutral for 60 frames; request budget 60,000.
- **Execution:** adapter accepted START frames `[37800, 37815]`, then neutral `[37818, 37878]`. The exact title precondition was reviewed in `title-before-001.png`; private captures and event log are covered by the reconciled report hashes.
- **Observed outcome:** before, immediate post-START, and post-neutral captures show the FireRed BR title art and “PRESS START”; no menu choices or cursor are visible. Mission outcome is `inconclusive_goal_not_verified`; adapter completion does not mean task success.
- **Additional observations:** the title is animated and alternates with a demo battle and tutorial screens. Retry4 was cancelled before action on a demo battle frame. Retry5 captured the title but was cancelled before action during a panel loading issue. Tap1 and tap2 used one-frame START configuration and were cancelled before action because their preflight frames showed a tutorial/control page, not the title. Raw reports remain immutable; individual reconciliations are private in their run directories.
- **Interventions/failed procedure:** an earlier runner attempt exited on stdin EOF before sending input (`cancelled_before_action`). The initial claim that the mGBA scripting UI could not load scripts was incorrect: later inspection confirmed the menu and exact full path selection. These no-input attempts do not add mission outcomes.
- **Safety and coverage:** no save/menu item selected, no save or ROM writes requested, no external data sent, and no write to `observed`. No skill was promoted; gameplay coverage stays 0/unknown.
- **Remaining gates:** obtain a verified successful menu transition with independently reviewed evidence; establish an eligible isolated worker and common task/budget; compare against an eligible RL baseline. Until those prerequisites exist, MISSION-REAL is partial and COMPARE-RL blocked.
