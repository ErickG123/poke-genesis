"""Process-isolated mGBA workers for private PG-17 branches.

Each worker receives a verified ROM copy, a private mGBA configuration home,
and an independent Lua bridge/runtime directory. Loading the bridge remains a
frontend action on mGBA 0.10.5; ``attach`` waits for that script to connect.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .emulator import EmulatorCapabilities
from .mgba_adapter import MGBALuaAdapter


class MGBARuntimeError(RuntimeError):
    """A private mGBA runtime could not be prepared or verified."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class MGBARuntimeIdentity:
    branch_id: str
    process_id: int
    executable: str
    command_line: tuple[str, ...]
    runtime_dir: str
    rom_copy: str
    rom_sha256: str
    save_path_expected: str
    config_home: str
    simulated: bool = False


class MGBARuntimeWorker:
    """Own one mGBA process and one ``MGBALuaAdapter`` bridge.

    ``command_prefix`` exists for process-lifecycle tests. Production callers
    should omit it so the installed mGBA executable is launched directly.
    """

    def __init__(
        self,
        *,
        branch_id: str,
        source_rom: Path,
        run_root: Path,
        executable: Path,
        expected_sha256: str,
        expected_game_code: str,
        command_prefix: Sequence[str] = (),
        startup_timeout_seconds: float = 10.0,
        branch_runtime_dir: Path | None = None,
    ) -> None:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", branch_id):
            raise ValueError("branch_id must be a short filesystem-safe identifier")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
            raise ValueError("expected_sha256 must be lowercase SHA-256")
        if (isinstance(startup_timeout_seconds, bool)
                or not isinstance(startup_timeout_seconds, (int, float))
                or startup_timeout_seconds <= 0):
            raise ValueError("startup_timeout_seconds must be positive")
        self.branch_id = branch_id
        source_path = Path(os.path.abspath(source_rom))
        executable_path = Path(os.path.abspath(executable))
        run_path = Path(os.path.abspath(run_root))
        if self._contains_link_or_junction(source_path) or self._contains_link_or_junction(executable_path):
            raise ValueError("ROM and emulator executable paths cannot contain symlinks")
        if self._contains_link_or_junction(run_path):
            raise ValueError("worker run root cannot contain symlinks")
        self.source_rom = source_path.resolve(strict=True)
        self.run_root = run_path.resolve()
        self.executable = executable_path.resolve(strict=True)
        self.expected_sha256 = expected_sha256
        self.expected_game_code = expected_game_code
        self.command_prefix = tuple(command_prefix)
        self.startup_timeout_seconds = float(startup_timeout_seconds)
        self.branch_dir = self.run_root / branch_id
        self.runtime_dir = (Path(os.path.abspath(branch_runtime_dir)) if branch_runtime_dir
                             else self.branch_dir / "bridge")
        if self._contains_link_or_junction(self.runtime_dir):
            raise ValueError("worker runtime directory cannot contain symlinks")
        if branch_runtime_dir is not None and self.runtime_dir.resolve() != (self.branch_dir / "runtime").resolve():
            raise ValueError("BranchManager worker runtime must be <run_root>/<branch_id>/runtime")
        self.rom_dir = self.runtime_dir / "rom"
        self.rom_copy = self.rom_dir / "runtime.gba"
        self.config_home = self.runtime_dir / "config"
        self.save_path_expected = self.rom_copy.with_suffix(".sav")
        self.adapter: MGBALuaAdapter | None = None
        self.process: subprocess.Popen[bytes] | None = None
        self.identity: MGBARuntimeIdentity | None = None
        self._created = False
        self._evidence_counts = {"step": 0, "snapshot": 0, "restore": 0}

    @property
    def capabilities(self) -> EmulatorCapabilities:
        return EmulatorCapabilities(True, True, True, True, simulated=False)

    @property
    def branch_isolation(self) -> dict[str, object]:
        if self.identity is None:
            return {}
        return {
            "private_runtime": True,
            "save_isolated": True,
            "rom_sha256": self.identity.rom_sha256,
            "process_id": self.identity.process_id,
        }

    def prepare(self) -> Path:
        """Create a private ROM/config/bridge area and return its Lua script."""
        if self._created:
            assert self.adapter is not None
            return self.adapter.bridge_script
        if self.source_rom.suffix.lower() != ".gba" or not self.source_rom.is_file():
            raise MGBARuntimeError("source ROM must be an existing uncompressed .gba file")
        if self._contains_link_or_junction(self.run_root):
            raise MGBARuntimeError("worker run root cannot be a symlink or junction")
        before = self.source_rom.stat()
        source_hash = _sha256(self.source_rom)
        if source_hash != self.expected_sha256:
            raise MGBARuntimeError("source ROM SHA-256 differs from the pinned identity")
        self.run_root.mkdir(parents=True, exist_ok=True)
        if self.runtime_dir == self.branch_dir / "bridge":
            try:
                self.branch_dir.mkdir()
            except FileExistsError as error:
                raise MGBARuntimeError("branch directory already exists; existing data is preserved") from error
            self._created = True
            self.runtime_dir.mkdir()
        else:
            if not self.runtime_dir.is_dir():
                raise MGBARuntimeError("BranchManager runtime directory must already exist")
            if any(self.runtime_dir.iterdir()):
                raise MGBARuntimeError("branch runtime directory is not empty; existing data is preserved")
            self._created = True
        self.rom_dir.mkdir()
        (self.config_home / "roaming").mkdir(parents=True)
        (self.config_home / "local").mkdir()
        shutil.copyfile(self.source_rom, self.rom_copy)
        copied_hash = _sha256(self.rom_copy)
        after = self.source_rom.stat()
        if (copied_hash != self.expected_sha256 or
                (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)):
            raise MGBARuntimeError("ROM copy verification failed or source metadata changed")
        self.adapter = MGBALuaAdapter(
            self.runtime_dir,
            expected_game_code=self.expected_game_code,
            timeout_seconds=self.startup_timeout_seconds,
            rollback_between_calls=True,
        )
        return self.adapter.prepare()

    def start(self, *, savestate: Path | None = None) -> MGBARuntimeIdentity:
        """Launch mGBA visibly with branch-local configuration and ROM paths."""
        if not self._created:
            self.prepare()
        if self.process is not None:
            raise MGBARuntimeError("worker process was already started")
        assert self.adapter is not None
        args = [*self.command_prefix, str(self.executable)]
        if savestate is not None:
            state_candidate = Path(os.path.abspath(savestate))
            if self._contains_link_or_junction(state_candidate):
                raise MGBARuntimeError("savestate path cannot contain linked paths")
            state_path = state_candidate.resolve(strict=True)
            try:
                state_path.relative_to(self.run_root)
            except ValueError as error:
                raise MGBARuntimeError("savestate must reside under the private worker run root") from error
            if not state_path.is_file():
                raise MGBARuntimeError("savestate must be a regular private file")
            args.extend(("--savestate", str(state_path)))
        args.append(str(self.rom_copy))
        env = os.environ.copy()
        env["APPDATA"] = str(self.config_home / "roaming")
        env["LOCALAPPDATA"] = str(self.config_home / "local")
        try:
            self.process = subprocess.Popen(
                args,
                cwd=self.branch_dir,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
            )
        except OSError as error:
            self.adapter.close()
            raise MGBARuntimeError("mGBA process could not be launched") from error
        time.sleep(min(0.25, self.startup_timeout_seconds))
        if self.process.poll() is not None:
            raise MGBARuntimeError(f"mGBA exited during startup (exit {self.process.returncode})")
        self.identity = MGBARuntimeIdentity(
            branch_id=self.branch_id,
            process_id=self.process.pid,
            executable=str(self.executable),
            command_line=tuple(args),
            runtime_dir=str(self.runtime_dir),
            rom_copy=str(self.rom_copy),
            rom_sha256=_sha256(self.rom_copy),
            save_path_expected=str(self.save_path_expected),
            config_home=str(self.config_home),
        )
        self._write_identity()
        return self.identity

    def attach(self) -> None:
        """Wait for the Lua bridge to be loaded in this worker's mGBA window."""
        if self.process is None or self.process.poll() is not None:
            raise MGBARuntimeError("mGBA worker process is not running")
        if self.adapter is None:
            raise MGBARuntimeError("worker has not been prepared")
        try:
            self.adapter.open()
        except (OSError, RuntimeError, ValueError) as error:
            self.close()
            raise MGBARuntimeError("private Lua bridge did not attach") from error
        health = self.adapter.health()
        if health.get("status") != "healthy" or health.get("simulated") is not False:
            self.close()
            raise MGBARuntimeError("attached worker did not report a healthy real backend")

    def open(self) -> None:
        """EmulatorAdapter-compatible open; the bridge script must be loaded first."""
        if self.process is None:
            self.start()
        print(json.dumps({
            "status": "WAITING_FOR_LUA_BRIDGE",
            "branch_id": self.branch_id,
            "process_id": self.process.pid if self.process else None,
            "script": str(self.adapter.bridge_script.resolve()) if self.adapter else None,
            "lua_command": self._lua_command(),
            "instructions": "In the matching mGBA window, open Tools > Scripting and execute lua_command in its console.",
        }, ensure_ascii=False), flush=True)
        self.attach()

    def reset(self) -> None:
        self._require_adapter().reset()

    def step(self, input_mask: int, n_frames: int = 1):
        frame = self._require_adapter().step(input_mask, n_frames)
        self._preserve_frame("step")
        return frame

    def get_frame(self):
        return self._require_adapter().get_frame()

    def snapshot(self) -> bytes:
        state = self._require_adapter().snapshot()
        self._preserve_frame("snapshot")
        return state

    def restore(self, snapshot: bytes) -> None:
        self._require_adapter().restore(snapshot)
        self._preserve_frame("restore")

    def health(self) -> dict[str, object]:
        return self._require_adapter().health()

    def _require_adapter(self) -> MGBALuaAdapter:
        if self.adapter is None:
            raise MGBARuntimeError("worker has not been prepared")
        return self.adapter

    def _preserve_frame(self, kind: str) -> Path:
        if kind not in self._evidence_counts or not self._created:
            raise MGBARuntimeError("unsupported frame evidence kind or unprepared worker")
        source = self.runtime_dir / "frame.png"
        if source.is_symlink() or not source.is_file():
            raise MGBARuntimeError("selected worker frame evidence is missing or unsafe")
        evidence_dir = self.runtime_dir / "evidence"
        if self._contains_link_or_junction(evidence_dir):
            raise MGBARuntimeError("worker evidence directory cannot contain symlinks")
        evidence_dir.mkdir(exist_ok=True)
        index = self._evidence_counts[kind] + 1
        target = evidence_dir / f"{kind}-{index:04d}.png"
        if target.exists() or target.is_symlink():
            raise MGBARuntimeError("refusing to overwrite selected frame evidence")
        shutil.copyfile(source, target)
        self._evidence_counts[kind] = index
        return target

    def _lua_command(self) -> str | None:
        if self.adapter is None:
            return None
        script_path = str(self.adapter.bridge_script.resolve()).replace("\\", "/")
        return "dofile(" + json.dumps(script_path) + ")"

    def close(self) -> None:
        """Close only the process owned by this worker; never kills siblings."""
        if self.adapter is not None:
            try:
                self.adapter.close()
            except (OSError, RuntimeError):
                pass
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self._write_identity()

    def _write_identity(self) -> None:
        if self.identity is None or not self._created:
            return
        record = {
            **self.identity.__dict__,
            "process_running": self.process is not None and self.process.poll() is None,
            "bridge_connected": bool(self.adapter and self.adapter.health().get("status") == "healthy"),
            "recorded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        target = self.branch_dir / "worker-identity.json"
        temporary = target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temporary, target)

    @staticmethod
    def _is_link_or_junction(path: Path) -> bool:
        if path.is_symlink():
            return True
        is_junction = getattr(path, "is_junction", None)
        return bool(is_junction and is_junction())

    @classmethod
    def _contains_link_or_junction(cls, path: Path) -> bool:
        return any(cls._is_link_or_junction(parent) for parent in (path, *path.parents))
