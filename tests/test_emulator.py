from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.emulator import (  # noqa: E402
    FRAME_HEIGHT,
    FRAME_WIDTH,
    EmulatorAdapter,
    GbaButton,
    RGBFrame,
    SyntheticEmulatorAdapter,
    validate_frame_count,
    validate_input,
)


class EmulatorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter: EmulatorAdapter = SyntheticEmulatorAdapter()
        self.adapter.open()

    def tearDown(self) -> None:
        self.adapter.close()

    def test_synthetic_adapter_is_explicitly_marked_and_returns_native_rgb_frame(self):
        frame = self.adapter.get_frame()
        self.assertTrue(self.adapter.capabilities.simulated)
        self.assertTrue(frame.simulated)
        self.assertEqual(frame.shape, (FRAME_HEIGHT, FRAME_WIDTH, 3))
        self.assertEqual(frame.dtype, "uint8")
        self.assertEqual(len(frame.pixels), FRAME_WIDTH * FRAME_HEIGHT * 3)

    def test_step_advances_exact_synthetic_frame_count_and_releases_input(self):
        frame = self.adapter.step(GbaButton.A | GbaButton.UP, 12)
        health = self.adapter.health()
        self.assertEqual(frame.frame_index, 12)
        self.assertEqual(health["frame_index"], 12)
        self.assertEqual(self.adapter._held_mask, 0)

    def test_snapshot_restore_round_trip_is_synthetic_only(self):
        self.adapter.step(GbaButton.RIGHT, 7)
        snapshot = self.adapter.snapshot()
        self.adapter.step(GbaButton.B, 4)
        self.adapter.restore(snapshot)
        self.assertEqual(self.adapter.get_frame().frame_index, 7)
        self.assertTrue(self.adapter.get_frame().simulated)

    def test_close_and_reset_lifecycle(self):
        self.adapter.step(GbaButton.START, 2)
        self.adapter.reset()
        self.assertEqual(self.adapter.get_frame().frame_index, 0)
        self.adapter.close()
        self.assertEqual(self.adapter.health()["status"], "closed")
        with self.assertRaisesRegex(RuntimeError, "not open"):
            self.adapter.get_frame()

    def test_input_and_frame_count_validation(self):
        self.assertEqual(validate_input(GbaButton.A | GbaButton.L), 1 | (1 << 9))
        self.assertEqual(validate_input(0), 0)
        for bad in (-1, 1 << 15, True, "A"):
            with self.subTest(bad=bad), self.assertRaises((TypeError, ValueError)):
                validate_input(bad)  # type: ignore[arg-type]
        for bad in (0, 60_001, True, 1.5):
            with self.subTest(bad=bad), self.assertRaises((TypeError, ValueError)):
                validate_frame_count(bad)  # type: ignore[arg-type]

    def test_frame_rejects_wrong_shape_or_pixel_length(self):
        with self.assertRaisesRegex(ValueError, "must be 240x160"):
            RGBFrame(0, 160, 240, b"" )
        with self.assertRaisesRegex(ValueError, "byte length"):
            RGBFrame(0, 240, 160, b"\x00")


if __name__ == "__main__":
    unittest.main()
