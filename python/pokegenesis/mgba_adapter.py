"""Real mGBA 0.10+ Lua bridge adapter (local loopback only)."""

from __future__ import annotations

import hashlib
import json
import socket
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .emulator import (
    EmulatorCapabilities,
    GbaButton,
    RGBFrame,
    validate_frame_count,
    validate_input,
)
from .png import decode_rgb8_png


class MGBALuaAdapter:
    """Attach to an mGBA GUI session after loading the generated Lua bridge.

    `prepare()` starts a loopback listener and generates the script to load in
    Tools > Scripting. `open()` accepts the script connection and validates the
    ROM header code. The process itself remains owned by the user/frontend.
    """

    def __init__(
        self,
        runtime_dir: Path,
        *,
        expected_game_code: str = "AGB-BPRE",
        timeout_seconds: float = 10.0,
        rollback_between_calls: bool = False,
    ) -> None:
        self.runtime_dir = Path(runtime_dir)
        self.expected_game_code = expected_game_code
        self.timeout_seconds = timeout_seconds
        self.rollback_between_calls = rollback_between_calls
        self._listener: socket.socket | None = None
        self._connection: socket.socket | None = None
        self._reader: Any = None
        self._frame_path = self.runtime_dir / "frame.png"
        self._state_path = self.runtime_dir / "savestate.bin"
        self._script_path = self.runtime_dir / "mgba_bridge.lua"
        self._current_frame: int | None = None
        self._last_step_range: tuple[int, int] | None = None
        self._last_frame: RGBFrame | None = None
        self._last_snapshot_frame: RGBFrame | None = None
        self._snapshot_pixels: bytes | None = None
        self._opened = False
        self._started_at: float | None = None
        self._attempt_id = f"pg02-{time.time_ns()}"

    PROTOCOL_VERSION = 1

    @property
    def capabilities(self) -> EmulatorCapabilities:
        return EmulatorCapabilities(
            frame_advance=True,
            frame_capture=True,
            reset=True,
            snapshots=True,
            audio_capture=False,
            simulated=False,
        )

    @property
    def bridge_script(self) -> Path:
        return self._script_path

    @property
    def last_step_range(self) -> tuple[int, int] | None:
        """Exact frame interval reported by the last STEP request, if any."""
        return self._last_step_range

    @property
    def last_snapshot_frame(self) -> RGBFrame | None:
        """Frame captured at the exact emulator frame saved by ``snapshot``."""
        return self._last_snapshot_frame

    def prepare(self) -> Path:
        if self._listener is not None:
            return self._script_path
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(self.timeout_seconds)
        port = listener.getsockname()[1]
        source = Path(__file__).with_name("mgba_bridge.lua").read_text(encoding="utf-8")
        source = source.replace("__PORT__", str(port))
        source = source.replace("__FRAME_PATH__", _lua_string(str(self._frame_path)))
        source = source.replace("__STATE_PATH__", _lua_string(str(self._state_path)))
        source = source.replace("__ROLLBACK_BETWEEN_CALLS__", "true" if self.rollback_between_calls else "false")
        if ("__PORT__" in source or "__FRAME_PATH__" in source or "__STATE_PATH__" in source
                or "__ROLLBACK_BETWEEN_CALLS__" in source):
            listener.close()
            raise RuntimeError("mGBA bridge template contains unresolved placeholders")
        self._script_path.write_text(source, encoding="utf-8", newline="\n")
        self._listener = listener
        self._started_at = time.perf_counter()
        self._event("bridge_prepared", port=port)
        return self._script_path

    def open(self) -> None:
        if self._opened:
            return
        if self._listener is None:
            self.prepare()
        assert self._listener is not None
        try:
            connection, peer = self._listener.accept()
            if peer[0] != "127.0.0.1":
                connection.close()
                raise RuntimeError("mGBA bridge accepted only on loopback")
            connection.settimeout(self.timeout_seconds)
            reader = connection.makefile("rb")
            self._connection, self._reader = connection, reader
            hello = self._read_response(reader)
            if len(hello) != 4 or hello[0] != "HELLO":
                raise RuntimeError("mGBA Lua bridge sent an invalid handshake")
            self._event("bridge_handshake", fields=hello)
            if int(hello[1]) != self.PROTOCOL_VERSION:
                raise RuntimeError(
                    f"mGBA Lua bridge protocol {hello[1]!r} is not supported; "
                    f"expected {self.PROTOCOL_VERSION}"
                )
            if hello[2] != self.expected_game_code:
                raise RuntimeError(
                    f"loaded ROM header code {hello[2]!r} does not match configured candidate "
                    f"{self.expected_game_code!r}"
                )
            self._current_frame = int(hello[3])
            self._opened = True
            self._event(
                "bridge_connected", protocol_version=self.PROTOCOL_VERSION,
                game_code=hello[2], frame_index=self._current_frame
            )
        except (OSError, ValueError, RuntimeError):
            self._close_transport()
            raise

    def reset(self) -> None:
        response = self._request("RESET")
        self._expect(response, "OK", "RESET")
        self._current_frame = int(response[2])
        self._last_frame = None
        self._event("reset", frame_index=self._current_frame)

    def step(self, input_mask: int | GbaButton, n_frames: int = 1) -> RGBFrame:
        mask = validate_input(input_mask)
        count = validate_frame_count(n_frames)
        return self._step_command(f"STEP {mask} {count}", count, "STEP")

    def step_with_neutral(
        self, input_mask: int | GbaButton, n_frames: int, neutral_frames: int
    ) -> RGBFrame:
        """Advance a neutral interval then an input hold in one Lua callback schedule."""
        mask = validate_input(input_mask)
        count = validate_frame_count(n_frames)
        neutral = validate_frame_count(neutral_frames)
        return self._step_command(
            f"STEP_SEQUENCE {neutral} {mask} {count}", count, "STEP_SEQUENCE"
        )

    def step_at(self, input_mask: int | GbaButton, n_frames: int, target_frame: int) -> RGBFrame:
        """Schedule an action at its recorded absolute emulator frame."""
        mask = validate_input(input_mask)
        count = validate_frame_count(n_frames)
        if isinstance(target_frame, bool) or not isinstance(target_frame, int) or target_frame < 0:
            raise ValueError("target_frame must be a non-negative integer")
        return self._step_command(
            f"STEP_AT {target_frame} {mask} {count}", count, "STEP_AT"
        )

    def _step_command(self, command: str, count: int, response_kind: str) -> RGBFrame:
        response = self._request(command)
        self._expect(response, "OK", response_kind)
        if len(response) != 4:
            raise RuntimeError("mGBA STEP response must include accepted and completed frames")
        start_frame, completed_frame = int(response[2]), int(response[3])
        if completed_frame - start_frame != count:
            raise RuntimeError(
                f"mGBA advanced {completed_frame - start_frame} frames for a {count}-frame step"
            )
        self._last_step_range = (start_frame, completed_frame)
        parts = command.split()
        mask = int(parts[1] if parts[0] == "STEP" else parts[2])
        neutral_frames = int(parts[1]) if parts[0] == "STEP_SEQUENCE" else 0
        self._event(
            "step_completed",
            command=parts[0],
            input_mask=mask,
            pre_action_neutral_frames=neutral_frames,
            requested_frames=count,
            start_frame=start_frame,
            completed_frame=completed_frame,
            exact_frame_count=True,
        )
        return self._capture(completed_frame, "step")

    def get_frame(self) -> RGBFrame:
        response = self._request("CAPTURE")
        self._expect(response, "OK", "CAPTURE")
        return self._capture(int(response[2]), "capture")

    def snapshot(self) -> bytes:
        response = self._request("SAVE")
        self._expect(response, "OK", "SAVE")
        snapshot = self._state_path.read_bytes()
        anchor = self._capture(int(response[2]), "snapshot")
        self._snapshot_pixels = anchor.pixels
        self._last_snapshot_frame = anchor
        self._event(
            "snapshot",
            frame_index=int(response[2]),
            size_bytes=len(snapshot),
            sha256=hashlib.sha256(snapshot).hexdigest(),
        )
        return snapshot

    def restore(self, snapshot: bytes) -> None:
        self._require_open()
        if not snapshot:
            raise ValueError("snapshot is empty")
        self._state_path.write_bytes(snapshot)
        response = self._request("RESTORE")
        self._expect(response, "OK", "RESTORE")
        self._current_frame = int(response[2])
        restored = self._capture(self._current_frame, "restore")
        pixels_match = getattr(self, "_snapshot_pixels", None) == restored.pixels
        self._event("restore", frame_index=self._current_frame, pixels_match_snapshot=pixels_match)

    def health(self) -> dict[str, Any]:
        if not self._opened:
            return {"status": "closed", "backend": "mgba-lua", "simulated": False}
        response = self._request("HEALTH")
        self._expect(response, "OK", "HEALTH")
        self._current_frame = int(response[2])
        return {
            "status": "healthy",
            "backend": "mgba-lua",
            "simulated": False,
            "game_code": response[3],
            "frame_index": self._current_frame,
        }

    def close(self) -> None:
        if self._opened:
            try:
                response = self._request("RELEASE")
                self._expect(response, "OK", "RELEASE")
                self._event("input_released", frame_index=int(response[2]))
            finally:
                self._opened = False
        self._close_transport()
        self._event("adapter_closed")

    def _request(self, command: str) -> list[str]:
        self._require_open()
        assert self._connection is not None and self._reader is not None
        self._connection.sendall((command + "\n").encode("ascii"))
        try:
            response = self._read_response(self._reader)
        except (OSError, TimeoutError, ValueError, RuntimeError) as error:
            self._opened = False
            self._close_transport()
            raise RuntimeError("mGBA bridge stopped responding; adapter detached") from error
        if response and response[0] == "ERROR":
            raise RuntimeError("mGBA bridge rejected a request: " + " ".join(response[1:]))
        return response

    def _capture(self, frame_index: int, reason: str) -> RGBFrame:
        from .emulator import FRAME_HEIGHT, FRAME_WIDTH

        png_data = self._frame_path.read_bytes()
        width, height, pixels = decode_rgb8_png(png_data)
        if (width, height) != (FRAME_WIDTH, FRAME_HEIGHT):
            raise ValueError(f"mGBA core screenshot is {width}x{height}, expected 240x160")
        frame = RGBFrame(frame_index, width, height, pixels, simulated=False)
        self._current_frame = frame_index
        self._last_frame = frame
        self._event(
            "frame_capture",
            frame_index=frame_index,
            width=width,
            height=height,
            pixel_format="RGB8",
            pixels_sha256=hashlib.sha256(pixels).hexdigest(),
            simulated=False,
            source="mGBA Lua Core.screenshot",
            operation=reason,
        )
        return frame

    def _require_open(self) -> None:
        if not self._opened:
            raise RuntimeError("mGBA adapter is not open")

    @staticmethod
    def _read_response(reader: Any) -> list[str]:
        line = reader.readline()
        if not line:
            raise RuntimeError("mGBA Lua bridge disconnected")
        return line.decode("utf-8", errors="strict").strip().split("\t")

    @staticmethod
    def _expect(response: list[str], status: str, operation: str) -> None:
        if len(response) < 2 or response[0] != status or response[1] != operation:
            raise RuntimeError(f"unexpected mGBA response for {operation}")

    def _close_transport(self) -> None:
        if self._reader is not None:
            try:
                self._reader.close()
            except OSError:
                pass
            self._reader = None
        if self._connection is not None:
            try:
                self._connection.close()
            except OSError:
                pass
            self._connection = None
        if self._listener is not None:
            try:
                self._listener.close()
            except OSError:
                pass
            self._listener = None

    def _event(self, event: str, **details: Any) -> None:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        event_row = {
            "attempt_id": self._attempt_id,
            "event": event,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "monotonic_ns": time.perf_counter_ns(),
            **details,
        }
        with (self.runtime_dir / "events.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(event_row, ensure_ascii=False, sort_keys=True) + "\n")


def _lua_string(value: str) -> str:
    escaped = value.replace("\\", "/").replace('"', '\\"').replace("\n", "")
    return '"' + escaped + '"'
