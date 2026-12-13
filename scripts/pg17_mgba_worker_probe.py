"""Live no-op smoke for one private, process-isolated mGBA runtime."""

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

from pokegenesis.mgba_worker import MGBARuntimeWorker


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, help="registered local .gba path; defaults to the private registry entry")
    parser.add_argument("--emulator", type=Path, default=Path(r"C:\Program Files\mGBA\mGBA.exe"))
    parser.add_argument("--run-id", help="filesystem-safe ID; generated uniquely when omitted")
    parser.add_argument("--bridge-timeout", type=float, default=180.0)
    args = parser.parse_args()

    registry = json.loads((ROOT / ".local" / "rom-registry" / "registry.json").read_text(encoding="utf-8"))
    entries = registry.get("entries", [])
    entry = next((item for item in entries if item.get("game_code") == "BPRE" or
                  item.get("header", {}).get("game_code") == "BPRE"), None)
    if entry is None:
        raise SystemExit("no registered BPRE ROM entry is available")
    source = args.rom or Path(entry["local_path"])
    expected_sha256 = entry["sha256"]
    run_id = args.run_id or datetime.now(timezone.utc).strftime("run-pg17-worker-probe-%Y%m%dT%H%M%SZ")
    run_root = ROOT / ".local" / "runs" / run_id
    worker = MGBARuntimeWorker(
        branch_id="branch-live-probe",
        source_rom=source,
        run_root=run_root,
        executable=args.emulator,
        expected_sha256=expected_sha256,
        expected_game_code="AGB-BPRE",
        startup_timeout_seconds=args.bridge_timeout,
    )
    lua_script = worker.prepare()
    identity = worker.start()
    lua_command = 'dofile(' + json.dumps(str(lua_script.resolve()).replace("\\", "/")) + ')'
    print(json.dumps({
        "status": "WAITING_FOR_SCRIPT",
        "script": str(lua_script.resolve()),
        "lua_command": lua_command,
        "process_id": identity.process_id,
        "private_rom_copy": str(Path(identity.rom_copy).resolve()),
        "instructions": "In the new private mGBA window, open Tools > Scripting and execute lua_command in its console; do not use the existing mGBA window.",
        "simulated": False,
    }, ensure_ascii=False), flush=True)
    started = time.perf_counter()
    report_path = worker.branch_dir / "worker-probe-report.json"
    try:
        worker.attach()
        adapter = worker.adapter
        assert adapter is not None
        before = adapter.get_frame()
        neutral = adapter.step(0, 60)
        health = adapter.health()
        report = {
            "status": "PASS",
            "run_id": run_id,
            "branch_id": worker.branch_id,
            "process_id": identity.process_id,
            "backend": "mGBA Lua TCP loopback",
            "game_code": health["game_code"],
            "simulated": False,
            "initial_frame_index": before.frame_index,
            "initial_frame_shape": [before.height, before.width, 3],
            "initial_frame_pixels_sha256": hashlib.sha256(before.pixels).hexdigest(),
            "neutral_frame_index": neutral.frame_index,
            "neutral_frames_requested": 60,
            "neutral_frame_pixels_sha256": hashlib.sha256(neutral.pixels).hexdigest(),
            "step_range": adapter.last_step_range,
            "rom_copy_sha256": identity.rom_sha256,
            "save_path_expected": identity.save_path_expected,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            "scope": "process/ROM/config/bridge isolation and neutral frame stepping only; no gameplay outcome inferred",
        }
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"status": "RESULT", "report_file": str(report_path.resolve()), **report}, ensure_ascii=False), flush=True)
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        report = {
            "status": "FAIL",
            "run_id": run_id,
            "branch_id": worker.branch_id,
            "process_id": identity.process_id,
            "simulated": False,
            "error_type": type(error).__name__,
            "error": str(error),
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"status": "RESULT", "report_file": str(report_path.resolve()), **report}, ensure_ascii=False), flush=True)
        return 1
    finally:
        worker.close()


if __name__ == "__main__":
    raise SystemExit(main())
