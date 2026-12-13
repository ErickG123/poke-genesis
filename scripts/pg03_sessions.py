"""PG-03 local session control. Real commands attach to an mGBA Lua bridge."""

from __future__ import annotations

import argparse
import json
import os
import queue
import sys
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.mgba_adapter import MGBALuaAdapter
from pokegenesis.sessions import (
    SessionManager,
    SessionMode,
    replay_session,
)

RUNS = ROOT / ".local" / "runs"


def _run_dir(kind: str) -> Path:
    path = RUNS / f"run-pg03-{kind}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def _write_run_card(run_dir: Path, *, kind: str, status: str, session_id: str | None = None,
                    details: dict | None = None, provenance: dict | None = None) -> None:
    provenance = provenance or {}
    path = run_dir / "run-card.json"
    try:
        created_at = json.loads(path.read_text(encoding="utf-8")).get("created_at")
    except (OSError, ValueError, json.JSONDecodeError):
        created_at = None
    now = datetime.now(timezone.utc).isoformat()
    card = {
        "schema_version": "1.0.0",
        "run_id": run_dir.name,
        "kind": kind,
        "mode": "manual" if kind in {"record", "play"} else "replay",
        "status": status,
        "created_at": created_at or now,
        "updated_at": now,
        "session_id": session_id,
        "backend": "mGBA Lua TCP loopback",
        "simulated": False,
        "rom_id": provenance.get("rom_id", "unknown"),
        "rom_sha256": provenance.get("rom_sha256", "unknown; no unique registry entry"),
        "game_code": provenance.get("game_code", "unknown"),
        "emulator_build": "mGBA GUI; process build is not exposed by the bridge handshake",
        "configuration": {"control": "terminal bitmask", "frame_capture": "RGB8 hashes only"},
        "artifacts": ["backend/events.jsonl", "session/manifest.json", "session/events.jsonl",
                      "session/initial.snapshot", "replay/replay-report.json"],
        "privacy": "private local artifact; not for Git",
        "details": details or {},
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _private_provenance(adapter: MGBALuaAdapter) -> dict:
    values: dict = {"emulator_build": "unknown"}
    registry_path = ROOT / ".local" / "rom-registry" / "registry.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        entries = registry.get("entries", [])
        if len(entries) == 1:
            values["rom_id"] = entries[0].get("rom_id", "unknown")
            values["rom_sha256"] = entries[0].get("sha256", "unknown")
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    try:
        health = adapter.health()
        values["game_code"] = health.get("game_code", "unknown")
    except (OSError, RuntimeError):
        values["game_code"] = "unknown"
    return values


def _connect(run_dir: Path) -> MGBALuaAdapter:
    adapter = MGBALuaAdapter(run_dir / "backend", timeout_seconds=180.0)
    script = adapter.prepare()
    print(json.dumps({"status": "WAITING_FOR_SCRIPT", "backend": "mGBA Lua TCP loopback",
                      "script": str(script),
                      "instructions": "Load this file in mGBA Tools > Scripting, then wait for connection."}, ensure_ascii=False), flush=True)
    adapter.open()
    return adapter


def _reader(q: queue.Queue[str | None]) -> None:
    while True:
        line = sys.stdin.readline()
        if line == "":
            q.put(None)
            return
        q.put(line.rstrip("\r\n"))


def _interactive(manager: SessionManager, run_dir: Path) -> int:
    manager.start()
    print(json.dumps({"status": "RECORDING", "session_id": manager.session_id,
                      "session_dir": str(manager.session_dir), "mode": manager.mode.value,
                      "instructions": "Enter <GBA mask> <hold frames>, focus, pause, resume, or stop."}, ensure_ascii=False), flush=True)
    q: queue.Queue[str | None] = queue.Queue()
    threading.Thread(target=_reader, args=(q,), daemon=True).start()
    request_path = run_dir / "stop.request"
    while True:
        if request_path.exists():
            manager.emergency_stop("external_stop_command")
            break
        try:
            command = q.get(timeout=0.2)
        except queue.Empty:
            continue
        if command is None:
            manager.emergency_stop("stdin_closed")
            break
        fields = command.strip().split()
        if not fields:
            continue
        verb = fields[0].lower()
        try:
            if verb in {"stop", "q", "quit"}:
                manager.stop("operator_stop")
                break
            if verb == "pause":
                manager.pause()
                print(json.dumps({"status": "PAUSED"}), flush=True)
                continue
            if verb == "resume":
                manager.resume()
                print(json.dumps({"status": "RUNNING"}), flush=True)
                continue
            if verb == "focus":
                row = manager.focus_lost()
                print(json.dumps({"status": "PAUSED", "event": row}, ensure_ascii=False), flush=True)
                continue
            if len(fields) != 2:
                raise ValueError("use: <GBA bitmask> <hold frames>")
            row = manager.act(int(fields[0], 0), int(fields[1]))
            print(json.dumps({"status": "ACTION_RECORDED", "event": row}, ensure_ascii=False), flush=True)
        except (ValueError, RuntimeError) as error:
            print(json.dumps({"status": "COMMAND_ERROR", "error": str(error)}, ensure_ascii=False), flush=True)
    manager._write_manifest(status=manager.state.value, run_dir=str(run_dir.name))
    return 0 if manager.state.value == "COMPLETED" else 1


def command_record(args: argparse.Namespace) -> int:
    run_dir = _run_dir("record")
    _write_run_card(run_dir, kind="record", status="WAITING_FOR_SCRIPT")
    adapter = _connect(run_dir)
    provenance = _private_provenance(adapter)
    manager = SessionManager(adapter, run_dir / "session", mode=SessionMode.MANUAL,
                             authority="manual-terminal", metadata={"run_id": run_dir.name, **provenance})
    try:
        status = _interactive(manager, run_dir)
    except KeyboardInterrupt:
        manager.emergency_stop("keyboard_interrupt")
        status = 0
    except BaseException as error:  # noqa: BLE001 - transition the session and release input on any interruption.
        manager.fail(error)
        print(json.dumps({"status": "FAILED", "error": type(error).__name__}), file=sys.stderr, flush=True)
        status = 1
    finally:
        adapter.close()
        _write_run_card(run_dir, kind="record", status=manager.state.value,
                        session_id=manager.session_id, details={"action_trace": str(manager.session_dir)},
                        provenance=provenance)
    print(json.dumps({"status": manager.state.value, "session_id": manager.session_id,
                      "session_dir": str(manager.session_dir), "run_dir": str(run_dir)}, ensure_ascii=False), flush=True)
    return status


def command_replay(args: argparse.Namespace) -> int:
    run_dir = _run_dir("replay")
    _write_run_card(run_dir, kind="replay", status="WAITING_FOR_SCRIPT",
                    details={"source_session_id": str(Path(args.session).resolve().name)})
    adapter = _connect(run_dir)
    provenance = _private_provenance(adapter)
    try:
        report = replay_session(adapter, args.session, run_dir / "replay", metadata=provenance)
        _write_run_card(run_dir, kind="replay", status=report["status"],
                        session_id=report["replay_session_id"], details=report, provenance=provenance)
        print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
        return 0 if report["status"] == "PASS" else 4
    finally:
        adapter.close()


def command_stop(args: argparse.Namespace) -> int:
    session = Path(args.session).resolve()
    if not (session / "manifest.json").is_file():
        raise FileNotFoundError("session manifest not found")
    run_dir = session.parent
    (run_dir / "stop.request").write_text(json.dumps({"requested_at": datetime.now(timezone.utc).isoformat(),
                                                       "reason": "pg03_stop_command"}) + "\n", encoding="utf-8")
    print(json.dumps({"status": "STOP_REQUESTED", "session_dir": str(session)}))
    return 0


def command_export(args: argparse.Namespace) -> int:
    session = Path(args.session).resolve()
    manifest = json.loads((session / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    with (session / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row.get("event_type") == "action_completed":
                rows.append({key: row.get(key) for key in (
                    "action_id", "button_mask", "hold_frames", "release_frames", "previous_frame",
                    "next_frame", "frame_sha256", "timestamp_utc", "monotonic_ns", "mode", "simulated")})
    exported = {"schema_version": "1.0.0", "session_id": manifest["session_id"],
                "mode": manifest["mode"], "status": manifest["status"], "simulated": manifest["simulated"],
                "action_count": len(rows), "actions": rows,
                "redactions": ["local paths", "ROM identity/hash", "savestate", "raw frames"]}
    destination = Path(args.output).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(exported, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "EXPORTED", "file": str(destination), "action_count": len(rows)}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("record", help="record a manual session through mGBA terminal controls")
    record.set_defaults(func=command_record)
    play = sub.add_parser("play", help="manual play alias for record")
    play.set_defaults(func=command_record)
    replay = sub.add_parser("replay", help="replay a recorded session from its initial snapshot")
    replay.add_argument("session", help="source session directory containing manifest.json")
    replay.set_defaults(func=command_replay)
    stop = sub.add_parser("stop", help="request a running terminal-controlled session to stop")
    stop.add_argument("session", help="active session directory")
    stop.set_defaults(func=command_stop)
    export = sub.add_parser("export", help="export redacted session metadata and action trace")
    export.add_argument("session", help="session directory")
    export.add_argument("output", help="destination JSON path")
    export.set_defaults(func=command_export)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "ERROR", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
