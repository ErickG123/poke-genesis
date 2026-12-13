from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from pg31_audit import is_private_path


class PrivatePathAuditTests(unittest.TestCase):
    def test_rom_save_state_bios_dump_and_private_local_paths_are_flagged(self) -> None:
        for path in (
            "firered.gba",
            "backup.sav",
            "runtime.state1",
            "firmware.bios",
            "capture.dmp",
            ".local/runs/run-1/report.json",
            "nested/.env.production",
        ):
            with self.subTest(path=path):
                self.assertTrue(is_private_path(path))

    def test_documented_examples_and_ordinary_source_are_allowed(self) -> None:
        for path in (
            ".env.example",
            "docs/game/cobertura.md",
            "python/pokegenesis/backups.py",
            "configs/rom-signatures/firered.json",
        ):
            with self.subTest(path=path):
                self.assertFalse(is_private_path(path))


if __name__ == "__main__":
    unittest.main()
