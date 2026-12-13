"""Interactive lifecycle check for the mGBA GUI bridge.

Pause/resume and close/reconnect require manual GUI actions. This runner records
each instruction and verifies that a pending capture blocks during pause,
completes after resume, detects frontend shutdown, and accepts a fresh bridge
after the frontend is relaunched.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.mgba_adapter import MGBALuaAdapter


def _process_count() -> int | None:
    try:
        output = subprocess.run(
            ["tasklist", "/NH", "/FI", "IMAGENAME eq mGBA.exe"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    return sum(line.lstrip().lower().startswith("mgba.exe") for line in output.splitlines())


def _announce(status: str, **details: object) -> None:
    print(json.dumps({"status": status, **details}, ensure_ascii=False), flush=True)


def main() -> int:
    runtime_dir = ROOT / ".local" / "runs" / "run-pg02-lifecycle"
    adapter = MGBALuaAdapter(runtime_dir, timeout_seconds=180.0)
    reconnect = MGBALuaAdapter(runtime_dir / "reconnect", timeout_seconds=180.0)
    report: dict[str, object] = {
        "backend": "mGBA Lua TCP loopback",
        "simulated": False,
        "protocol_version": MGBALuaAdapter.PROTOCOL_VERSION,
    }
    try:
        script = adapter.prepare()
        _announce(
            "WAITING_FOR_SCRIPT",
            script=str(script),
            instructions="Load and execute this script in mGBA Tools > Scripting.",
        )
        adapter.open()
        initial = adapter.get_frame()
        report["initial_frame"] = initial.frame_index

        _announce(
            "PAUSE_READY",
            frame_index=initial.frame_index,
            instructions="Pause mGBA via Emulation > Pause, then press Enter in this terminal.",
        )
        input()
        with ThreadPoolExecutor(max_workers=1) as pool:
            capture = pool.submit(adapter.get_frame)
            time.sleep(2.0)
            paused_pending = not capture.done()
            report["capture_remained_pending_while_paused"] = paused_pending
            _announce(
                "RESUME_READY",
                capture_pending=paused_pending,
                instructions="Resume mGBA via Emulation > Resume, then press Enter here.",
            )
            input()
            try:
                resumed_frame = capture.result(timeout=20.0)
            except FutureTimeout:
                raise RuntimeError("capture did not resume within 20 seconds") from None
        report["resumed_frame"] = resumed_frame.frame_index
        report["capture_returned_after_resume"] = True
        report["pause_resume_passed"] = paused_pending

        _announce(
            "CLOSE_READY",
            instructions="Close the mGBA window, wait until it exits, then press Enter here.",
        )
        input()
        process_count = _process_count()
        report["mgba_process_count_after_close"] = process_count
        adapter._connection.settimeout(8.0) if adapter._connection is not None else None
        try:
            adapter.health()
            disconnected = False
        except RuntimeError as error:
            disconnected = "detached" in str(error)
            report["disconnect_error"] = f"{type(error).__name__}: {error}"
        report["disconnect_detected"] = disconnected
        report["no_mgba_process_after_close"] = process_count == 0

        reconnect_script = reconnect.prepare()
        _announce(
            "RECONNECT_READY",
            script=str(reconnect_script),
            instructions=(
                "Relaunch mGBA with the private runtime ROM, load and execute the new script, "
                "then press Enter here."
            ),
        )
        input()
        reconnect.open()
        reconnected_frame = reconnect.get_frame()
        report["reconnected_frame"] = reconnected_frame.frame_index
        report["reconnect_passed"] = True
        report["accepted"] = (
            report["pause_resume_passed"] is True
            and report["disconnect_detected"] is True
            and report["no_mgba_process_after_close"] is True
            and report["reconnect_passed"] is True
        )
    except Exception as error:  # noqa: BLE001 - preserve all runtime failure details in the run report.
        report["error"] = f"{type(error).__name__}: {error}"
        report["accepted"] = False
    finally:
        for current in (adapter, reconnect):
            try:
                current.close()
            except Exception as error:  # noqa: BLE001 - record close failures and continue releasing resources.
                report.setdefault("close_errors", []).append(
                    f"{type(error).__name__}: {error}"
                )

    report_path = runtime_dir / "lifecycle-report.json"
    report["report_file"] = str(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    _announce("RESULT", **report)
    return 0 if report.get("accepted") else 1


if __name__ == "__main__":
    raise SystemExit(main())
