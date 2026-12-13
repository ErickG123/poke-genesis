"""Run a single, review-gated PG-26 mission step through mGBA Lua.

Modes are `title-start`, `tutorial-next`, `tutorial-back`, `tutorial-menu`, and
`dialogue-next`.
None selects a save/menu item.
The operator reviews the private preflight frame and authorizes its exact hash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import GbaButton
from pokegenesis.hybrid import Planner, SkillExecutor, create_action_request
from pokegenesis.mgba_adapter import MGBALuaAdapter
from pokegenesis.mission_authorization import validate_authorization
from pokegenesis.png import encode_rgb8_png

DEFAULT_RUN_ID = "run-pg26-live-title-menu-20261212"


def write_new(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--mode", choices=("title-start", "tutorial-next", "tutorial-back", "tutorial-menu",
                                             "dialogue-next"), default="title-start")
    parser.add_argument("--wait-timeout", type=float, default=300.0)
    args = parser.parse_args()
    if not args.run_id.startswith("run-pg26-live-title-menu-") or any(
        char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in args.run_id
    ):
        parser.error("--run-id must be a safe run-pg26-live-title-menu-* identifier")
    if not 1 <= args.wait_timeout <= 900:
        parser.error("--wait-timeout must be 1..900 seconds")
    run_id = args.run_id
    mode_settings = {
        "title-start": {"mission": "open_title_start_menu_and_stop_before_save_selection",
                        "skill_id": "open_title_menu_experimental_v1", "button": GbaButton.START,
                        "hold_frames": 1, "decision": "title_screen_confirmed",
                        "goal": "start_menu_visible", "precondition": "fire_red_title_visible"},
        "tutorial-next": {"mission": "advance_one_visible_tutorial_page_without_selecting_save",
                          "skill_id": "advance_tutorial_page_experimental_v1", "button": GbaButton.A,
                          "hold_frames": 1, "decision": "tutorial_a_next_confirmed",
                          "goal": "next_tutorial_page_visible", "precondition": "tutorial_a_next_visible"},
        "tutorial-back": {"mission": "return_to_prior_tutorial_page_without_selecting_save",
                          "skill_id": "return_tutorial_page_experimental_v1", "button": GbaButton.B,
                          "hold_frames": 1, "decision": "tutorial_b_back_confirmed",
                          "goal": "previous_tutorial_page_visible", "precondition": "tutorial_b_back_visible"},
        "tutorial-menu": {"mission": "open_start_menu_without_selecting_any_item",
                          "skill_id": "open_start_menu_experimental_v1", "button": GbaButton.START,
                          "hold_frames": 1, "decision": "tutorial_start_menu_confirmed",
                          "goal": "start_menu_visible", "precondition": "tutorial_start_opens_menu_visible"},
        "dialogue-next": {"mission": "advance_one_dialogue_line_without_selecting_any_option",
                          "skill_id": "advance_dialogue_experimental_v1", "button": GbaButton.A,
                          "hold_frames": 1, "decision": "dialogue_continue_arrow_confirmed",
                          "goal": "next_dialogue_page_visible", "precondition": "dialogue_continue_arrow_visible"},
    }[args.mode]
    run_dir = ROOT / ".local" / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    preflight_dir = run_dir / "preflight"
    preflight_dir.mkdir()
    adapter = MGBALuaAdapter(run_dir / "backend", expected_game_code="AGB-BPRE", timeout_seconds=180.0)
    script = adapter.prepare()
    print(json.dumps({"status": "WAITING_FOR_SCRIPT", "run_id": run_id,
                      "script": str(script), "instructions": "Load this exact script in mGBA Tools > Scripting."}), flush=True)
    report: dict = {
        "schema_version": "pg26-live-mission-v1", "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "mode": "VISION_ONLY",
        "simulated": False,
        "mission": mode_settings["mission"],
        "mission_outcome": "pending_visual_review",
        "skill_id": mode_settings["skill_id"],
        "rom_id": "rom-575ba876bc795f23",
        "rom_sha256_registry": "575ba876bc795f233febadc8e1fb2f95a732ef232812a233016d4dfc75256b5d",
        "game_code_expected": "AGB-BPRE", "emulator": "mGBA GUI Lua bridge 0.10.5",
        "configuration": {"button": mode_settings["button"].name,
                           "button_mask": int(mode_settings["button"]),
                           "hold_frames": mode_settings["hold_frames"], "release_frames": 60,
                           "frame_budget": 60_000, "save_menu_selection": False},
        "external_data_sent": False, "observed_namespace_written": False,
    }
    status = 1
    try:
        adapter.open()
        health = adapter.health()
        report["bridge"] = {"protocol_version": adapter.PROTOCOL_VERSION,
                            "game_code": health.get("game_code"), "frame_index": health.get("frame_index"),
                            "backend": health.get("backend"), "simulated": health.get("simulated")}
        def capture_preflight(sequence: int) -> dict:
            frame = adapter.get_frame()
            screen_context = ("title" if args.mode == "title-start" else
                              "dialogue" if args.mode == "dialogue-next" else "tutorial")
            prefix = f"{screen_context}-before"
            filename = f"{prefix}-{sequence:03d}.png"
            (preflight_dir / filename).write_bytes(encode_rgb8_png(frame.width, frame.height, frame.pixels))
            digest = hashlib.sha256(frame.pixels).hexdigest()
            evidence_prefix = f"pg26-{screen_context}-before-"
            value = {"frame_index": frame.frame_index, "pixels_sha256": digest,
                     "file": f"preflight/{filename}", "evidence_ref": evidence_prefix + digest[:16],
                     "visual_review_required": True}
            report.setdefault("preflight_observations", []).append(value)
            return value

        latest = capture_preflight(0)
        print(json.dumps({"status": "PREFLIGHT_READY", "mode": args.mode, "frame_index": latest["frame_index"],
                          "pixels_sha256": latest["pixels_sha256"],
                          "image": str(run_dir / latest["file"]),
                          "instructions": ("Review this frame. Authorize only if the FireRed title is visible."
                                           if args.mode == "title-start" else
                                           "Review this frame and authorize only if the matching on-screen cue is visible: "
                                           + mode_settings["decision"]),
                          "authorization_command": (
                              "python scripts/pg26_authorize.py --run-id " + run_id
                              + " --decision " + mode_settings["decision"]
                              + " --evidence-ref " + latest["evidence_ref"]
                          )}), flush=True)
        deadline = time.monotonic() + args.wait_timeout
        processed_refresh: set[str] = set()
        while time.monotonic() < deadline:
            if (run_dir / "abort.request").exists():
                report["status"] = "cancelled_before_action"
                status = 2
                break
            refresh_signals = sorted(run_dir.glob("refresh-*.request"))
            new_refreshes = [path for path in refresh_signals if path.name not in processed_refresh]
            if new_refreshes:
                for signal in new_refreshes:
                    processed_refresh.add(signal.name)
                    latest = capture_preflight(len(report["preflight_observations"]))
                    print(json.dumps({"status": "PREFLIGHT_REFRESHED", "signal": signal.name,
                                      "frame_index": latest["frame_index"], "pixels_sha256": latest["pixels_sha256"],
                                      "image": str(run_dir / latest["file"])}), flush=True)
                continue
            execute_path = run_dir / "execute.request"
            if not execute_path.exists():
                time.sleep(0.05)
                continue
            decision = mode_settings["decision"]
            try:
                validate_authorization(
                    json.loads(execute_path.read_text(encoding="utf-8")),
                    decision=decision,
                    evidence_ref=latest["evidence_ref"],
                )
            except (ValueError, TypeError) as exc:
                report["authorization_rejected"] = {
                    "reason": str(exc), "latest_evidence_ref": latest["evidence_ref"],
                }
                raise
            skill = {"skill_id": mode_settings["skill_id"],
                     "preconditions": [mode_settings["precondition"] + ":" + latest["pixels_sha256"][:16]],
                     "effects": [mode_settings["goal"]],
                     "actions": [{"buttons": int(mode_settings["button"]),
                                  "frames": mode_settings["hold_frames"]},
                                 {"buttons": 0, "frames": 60}],
                     "cost": mode_settings["hold_frames"] + 60,
                     "source": "experimental_skill_card", "simulated": False}
            goal_fact = mode_settings["goal"]
            plan = Planner().plan(observed_facts=skill["preconditions"],
                                  goal_facts=[goal_fact], skills=[skill],
                                  max_depth=1, max_actions=2, max_frames=60_000)
            request = create_action_request(plan, request_id=run_id[:80] + "-action-001")
            report["plan"] = plan
            report["action_request"] = request
            report["visual_precondition_review"] = {"reviewer": "operator", "decision": decision,
                                                    "evidence_ref": latest["evidence_ref"]}
            execution = SkillExecutor().execute(request, adapter,
                                                evidence_dir=run_dir / "execution-evidence",
                                                max_frames=60_000)
            report["execution"] = execution
            report["execution_status"] = execution["status"]
            report["action_request"]["status"] = execution["status"]
            report["action_request"]["executor_called"] = execution["executor_called"]
            report["action_request"]["execution_ref"] = "pg26-execution-" + request["request_id"]
            report["mission_outcome"] = "pending_visual_review"
            report["status"] = "execution_completed_review_pending" if execution["status"] == "completed" else "execution_failed"
            status = 0 if execution["status"] == "completed" else 1
            break
        else:
            report["status"] = "preflight_timeout_no_action"
            status = 2
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, AttributeError) as exc:
        report["status"] = "failed"
        report["error"] = f"{type(exc).__name__}: {exc}"
        status = 1
    finally:
        try:
            adapter.close()
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            report["close_error"] = f"{type(exc).__name__}: {exc}"
        report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_new(run_dir / "mission-report.json", report)
        print(json.dumps({"status": report["status"], "run_id": run_id,
                          "report": str(run_dir / "mission-report.json"),
                          "error": report.get("error")}, ensure_ascii=False), flush=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
