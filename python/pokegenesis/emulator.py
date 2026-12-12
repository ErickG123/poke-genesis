"""Backend-neutral emulator contract and explicitly synthetic test adapter."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntFlag
from typing import Any, Protocol


class GbaButton(IntFlag):
    A = 1 << 0
    B = 1 << 1
    SELECT = 1 << 2
    START = 1 << 3
    RIGHT = 1 << 4
    LEFT = 1 << 5
    UP = 1 << 6
    DOWN = 1 << 7
    R = 1 << 8
    L = 1 << 9


VALID_INPUT_MASK = sum(button.value for button in GbaButton)
FRAME_WIDTH = 240
FRAME_HEIGHT = 160
FRAME_CHANNELS = 3


@dataclass(frozen=True, slots=True)
class EmulatorCapabilities:
    frame_advance: bool
    frame_capture: bool
    reset: bool
    snapshots: bool
    audio_capture: bool = False
    simulated: bool = False


@dataclass(frozen=True, slots=True)
class RGBFrame:
    """Native GBA frame as tightly packed row-major RGB8 pixels."""

    frame_index: int
    width: int
    height: int
    pixels: bytes
    status: str = "ok"
    simulated: bool = False

    def __post_init__(self) -> None:
        if self.frame_index < 0:
            raise ValueError("frame_index must be non-negative")
        if self.width != FRAME_WIDTH or self.height != FRAME_HEIGHT:
            raise ValueError(f"GBA frame must be {FRAME_WIDTH}x{FRAME_HEIGHT}")
        if len(self.pixels) != self.width * self.height * FRAME_CHANNELS:
            raise ValueError("RGB8 byte length does not match frame dimensions")
        if self.status not in {"ok", "stale", "unavailable"}:
            raise ValueError("unsupported frame status")

    @property
    def shape(self) -> tuple[int, int, int]:
        return (self.height, self.width, FRAME_CHANNELS)

    @property
    def dtype(self) -> str:
        return "uint8"


class EmulatorAdapter(Protocol):
    """Agent-facing contract. Memory inspection is deliberately absent."""

    @property
    def capabilities(self) -> EmulatorCapabilities: ...

    def open(self) -> None: ...

    def reset(self) -> None: ...

    def step(self, input_mask: int | GbaButton, n_frames: int = 1) -> RGBFrame: ...

    def get_frame(self) -> RGBFrame: ...

    def snapshot(self) -> bytes: ...

    def restore(self, snapshot: bytes) -> None: ...

    def close(self) -> None: ...

    def health(self) -> dict[str, Any]: ...


def validate_input(input_mask: int | GbaButton) -> int:
    if isinstance(input_mask, bool) or not isinstance(input_mask, (int, GbaButton)):
        raise TypeError("input_mask must be an integer GBA button bitmask")
    mask = int(input_mask)
    if mask < 0 or mask & ~VALID_INPUT_MASK:
        raise ValueError("input_mask contains unsupported GBA buttons")
    return mask


def validate_frame_count(n_frames: int) -> int:
    if isinstance(n_frames, bool) or not isinstance(n_frames, int):
        raise TypeError("n_frames must be an integer")
    if not 1 <= n_frames <= 60_000:
        raise ValueError("n_frames must be between 1 and 60000")
    return n_frames


class SyntheticEmulatorAdapter:
    """Deterministic synthetic output for contract tests; never a game emulator."""

    simulated = True

    def __init__(self) -> None:
        self._opened = False
        self._frame_index = 0
        self._held_mask = 0
        self._last_frame: RGBFrame | None = None

    @property
    def capabilities(self) -> EmulatorCapabilities:
        return EmulatorCapabilities(True, True, True, True, simulated=True)

    def open(self) -> None:
        self._opened = True
        self._frame_index = 0
        self._held_mask = 0
        self._last_frame = self._render()

    def reset(self) -> None:
        self._require_open()
        self._frame_index = 0
        self._held_mask = 0
        self._last_frame = self._render()

    def step(self, input_mask: int | GbaButton, n_frames: int = 1) -> RGBFrame:
        self._require_open()
        mask = validate_input(input_mask)
        count = validate_frame_count(n_frames)
        self._held_mask = mask
        self._frame_index += count
        self._last_frame = self._render()
        self._held_mask = 0  # Every step guarantees a released input afterward.
        return self._last_frame

    def get_frame(self) -> RGBFrame:
        self._require_open()
        assert self._last_frame is not None
        return self._last_frame

    def snapshot(self) -> bytes:
        self._require_open()
        return f"synthetic-v1:{self._frame_index}:{self._held_mask}".encode("ascii")

    def restore(self, snapshot: bytes) -> None:
        self._require_open()
        try:
            prefix, index, held = snapshot.decode("ascii").split(":")
            if prefix != "synthetic-v1":
                raise ValueError
            frame_index, held_mask = int(index), int(held)
            validate_input(held_mask)
            if frame_index < 0:
                raise ValueError
        except (UnicodeDecodeError, ValueError) as error:
            raise ValueError("invalid synthetic snapshot") from error
        self._frame_index, self._held_mask = frame_index, held_mask
        self._last_frame = self._render()

    def close(self) -> None:
        self._held_mask = 0
        self._opened = False
        self._last_frame = None

    def health(self) -> dict[str, Any]:
        return {
            "status": "healthy" if self._opened else "closed",
            "backend": "synthetic-test-only",
            "simulated": True,
            "frame_index": self._frame_index if self._opened else None,
        }

    def _require_open(self) -> None:
        if not self._opened:
            raise RuntimeError("emulator adapter is not open")

    def _render(self) -> RGBFrame:
        # Explicitly synthetic pixel pattern, independent of ROM/game semantics.
        rows = bytearray()
        for y in range(FRAME_HEIGHT):
            for x in range(FRAME_WIDTH):
                rows.extend(((x + self._frame_index) & 255, (y + (self._held_mask & 255)) & 255, (x ^ y) & 255))
        return RGBFrame(self._frame_index, FRAME_WIDTH, FRAME_HEIGHT, bytes(rows), simulated=True)
