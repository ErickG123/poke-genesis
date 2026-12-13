"""Manual mGBA GUI smoke test. Load the printed Lua file via Tools > Scripting."""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import GbaButton
from pokegenesis.mgba_adapter import MGBALuaAdapter


def main() -> int:
    runtime_dir = ROOT / ".local" / "runs" / "run-pg02-mgba-smoke"
    adapter = MGBALuaAdapter(runtime_dir, timeout_seconds=120.0)
    script = adapter.prepare()
    print(
        json.dumps(
            {
                "status": "WAITING_FOR_SCRIPT",
                "backend": "mGBA Lua TCP loopback",
                "script": str(script),
                "instructions": "Load this file with mGBA Tools > Scripting > Load script.",
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    report: dict[str, object] = {"backend": "mGBA Lua TCP loopback", "simulated": False}
    try:
        adapter.open()
        boot_started = time.perf_counter()
        initial = adapter.get_frame()
        report["boot_capture_ms"] = round((time.perf_counter() - boot_started) * 1000, 2)
        report["first_frame_index"] = initial.frame_index
        report["frame_shape"] = initial.shape
        report["pixel_format"] = "RGB8"
        report["initial_pixels_sha256"] = hashlib.sha256(initial.pixels).hexdigest()

        snapshot = adapter.snapshot()
        snapshot_anchor = adapter._last_frame
        advance_started = time.perf_counter()
        neutral = adapter.step(0, 60)
        report["noop_60_frames_ms"] = round((time.perf_counter() - advance_started) * 1000, 2)
        report["noop_60_frame_delta"] = neutral.frame_index - initial.frame_index
        report["noop_60_accepted_range"] = adapter._last_step_range
        report["noop_60_exact"] = (
            adapter._last_step_range is not None
            and adapter._last_step_range[1] - adapter._last_step_range[0] == 60
        )

        before_input = adapter.get_frame()
        input_frame = adapter.step(GbaButton.START, 15)
        input_range = adapter._last_step_range
        release_frame = adapter.step(0, 2)
        release_range = adapter._last_step_range
        report["input_frame_delta"] = input_frame.frame_index - before_input.frame_index
        report["release_frame_delta"] = release_frame.frame_index - input_frame.frame_index
        report["input_accepted_range"] = input_range
        report["input_frames_requested"] = 15
        report["release_accepted_range"] = release_range
        report["input_changed_frame_pixels"] = input_frame.pixels != before_input.pixels
        report["neutral_changed_frame_pixels"] = release_frame.pixels != input_frame.pixels

        adapter.restore(snapshot)
        restored = adapter._last_frame
        assert snapshot_anchor is not None and restored is not None
        report["restore_frame_index"] = restored.frame_index
        report["restore_pixels_match_snapshot"] = restored.pixels == snapshot_anchor.pixels
        report["health"] = adapter.health()
        report["accepted"] = (
            report["frame_shape"] == (160, 240, 3)
            and report["noop_60_exact"] is True
            and input_range is not None
            and input_range[1] - input_range[0] == 15
            and release_range is not None
            and release_range[1] - release_range[0] == 2
            and report["input_changed_frame_pixels"] is True
            and report["restore_pixels_match_snapshot"] is True
        )
    except Exception as error:  # noqa: BLE001 - preserve all runtime failure evidence in the private run directory.
        report["error"] = f"{type(error).__name__}: {error}"
        report["accepted"] = False
    finally:
        try:
            adapter.close()
        except Exception as error:  # noqa: BLE001 - record close failure after the primary run result.
            report["close_error"] = f"{type(error).__name__}: {error}"
    report["events_file"] = str(runtime_dir / "events.jsonl")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True), flush=True)
    (runtime_dir / "smoke-report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0 if report.get("accepted") else 1


if __name__ == "__main__":
    raise SystemExit(main())
