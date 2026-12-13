#!/usr/bin/env python3
"""Capture real PG-02 loopback bridge input and neighboring RGB8 frames."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import GbaButton
from pokegenesis.mgba_adapter import MGBALuaAdapter
from pokegenesis.png import encode_rgb8_png


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--button", choices=("START", "A", "NONE"), default="START")
    parser.add_argument("--frames", type=int, default=1,
                        help="button hold frames (1..120), or neutral frames with NONE (1..1200)")
    parser.add_argument("--reset-before", action="store_true",
                        help="reset the emulator before capturing the initial frame")
    parser.add_argument("--boot-frames", type=int, default=0,
                        help="neutral frames after reset and before the initial capture (0..1200)")
    parser.add_argument("--run-id", help="new private run directory name; never overwritten")
    args = parser.parse_args()
    frame_limit = 1200 if args.button == "NONE" else 120
    if not 1 <= args.frames <= frame_limit:
        parser.error(f"--frames must be between 1 and {frame_limit} for {args.button}")
    if not 0 <= args.boot_frames <= 1200:
        parser.error("--boot-frames must be between 0 and 1200")
    if args.boot_frames and not args.reset_before:
        parser.error("--boot-frames requires --reset-before")
    run_id = args.run_id or f"run-pg10-{args.button.lower()}-20261212"
    if not run_id.startswith("run-pg10-") or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in run_id):
        parser.error("--run-id must be a safe run-pg10-* identifier")
    run_dir = ROOT / ".local" / "runs" / run_id
    if run_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing run: {run_id}")
    adapter = MGBALuaAdapter(run_dir, timeout_seconds=120.0)
    script = adapter.prepare()
    print(json.dumps({"status": "WAITING_FOR_SCRIPT", "run_id": run_id,
                      "script": str(script), "backend": "mGBA Lua TCP loopback",
                      "simulated": False}, ensure_ascii=False), flush=True)
    report: dict[str, object] = {
        "run_id": run_id,
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "execution_kind": "real_manual_frontend_automated_bridge_input",
        "mode": "VISION_ONLY",
        "simulated": False,
        "input": {"button": args.button, "frames_requested": args.frames},
        "reset_before": args.reset_before,
        "boot_neutral_frames": args.boot_frames,
    }
    try:
        adapter.open()
        report["protocol_version"] = adapter.PROTOCOL_VERSION
        report["initial_game_code"] = adapter.health()["game_code"]
        if args.reset_before:
            adapter.reset()
            report["reset_frame_index"] = adapter.health()["frame_index"]
        if args.boot_frames:
            adapter.step(0, args.boot_frames)
            report["boot_neutral_accepted_range"] = adapter.last_step_range
        before = adapter.get_frame()
        report["before_frame_index"] = before.frame_index
        report["before_rgb_sha256"] = hashlib.sha256(before.pixels).hexdigest()
        (run_dir / "before.png").write_bytes(encode_rgb8_png(before.width, before.height, before.pixels))

        started = time.perf_counter()
        input_mask = 0 if args.button == "NONE" else getattr(GbaButton, args.button)
        after = adapter.step(input_mask, args.frames)
        report["action_wall_ms"] = round((time.perf_counter() - started) * 1000, 3)
        report["start_accepted_range"] = adapter.last_step_range
        report["after_start_frame_index"] = after.frame_index
        report["after_start_rgb_sha256"] = hashlib.sha256(after.pixels).hexdigest()
        report["pixels_changed_after_start"] = before.pixels != after.pixels
        (run_dir / "after-start.png").write_bytes(encode_rgb8_png(after.width, after.height, after.pixels))

        released = adapter.step(0, 2)
        report["release_accepted_range"] = adapter.last_step_range
        report["after_release_frame_index"] = released.frame_index
        report["after_release_rgb_sha256"] = hashlib.sha256(released.pixels).hexdigest()
        (run_dir / "after-release.png").write_bytes(
            encode_rgb8_png(released.width, released.height, released.pixels)
        )
        start_range = report["start_accepted_range"]
        release_range = report["release_accepted_range"]
        report["command_delivered"] = (
            before.shape == (160, 240, 3)
            and isinstance(start_range, tuple)
            and start_range[1] - start_range[0] == args.frames
            and isinstance(release_range, tuple)
            and release_range[1] - release_range[0] == 2
        )
        report["accepted"] = report["command_delivered"]
        report["screen_transition_observed"] = None
        report["interpretation"] = (
            "the exact frame input command and release were delivered; visual change and "
            "screen transition must be reviewed independently"
        )
    except (OSError, RuntimeError, ValueError, AssertionError) as error:
        # Keep expected bridge/protocol/file failures with this private run.
        report["accepted"] = False
        report["error"] = f"{type(error).__name__}: {error}"
    finally:
        try:
            adapter.close()
        except (OSError, RuntimeError) as error:
            report["close_error"] = f"{type(error).__name__}: {error}"
    report["events_file"] = str(run_dir / "events.jsonl")
    (run_dir / "navigation-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True), flush=True)
    return 0 if report.get("accepted") else 1


if __name__ == "__main__":
    raise SystemExit(main())
