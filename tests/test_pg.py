"""Synthetic, offline tests for PG-00 helpers; no user ROM bytes are used."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import pg


class FoundationTests(unittest.TestCase):
    def test_parses_known_fields_from_synthetic_header(self):
        data = bytearray(0xC0)
        data[0xA0:0xAC] = b"TEST GAME   "
        data[0xAC:0xB0] = b"ABCD"
        data[0xB0:0xB2] = b"01"
        data[0xBC] = 7
        parsed = pg.parse_gba_header(bytes(data))
        self.assertEqual(parsed["title"], "TEST GAME")
        self.assertEqual(parsed["game_code"], "ABCD")
        self.assertEqual(parsed["maker_code_hex"], "3031")
        self.assertEqual(parsed["software_version"], 7)

    def test_rejects_truncated_header(self):
        with self.assertRaises(ValueError):
            pg.parse_gba_header(b"short")

    def test_manifest_hashes_and_unknowns_are_explicit(self):
        data = bytearray(0xC0)
        data[0xA0:0xAC] = b"SYNTHETIC   "
        data[0xAC:0xB0] = b"TEST"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.gba"
            path.write_bytes(data)
            manifest = pg.inspect_rom(path)
        self.assertEqual(manifest["size_bytes"], 0xC0)
        self.assertEqual(len(manifest["sha256"]), 64)
        self.assertIsNone(manifest["revision"])
        self.assertIsNone(manifest["language"])
        self.assertEqual(manifest["compatibility"]["status"], "unknown")
        self.assertTrue(manifest["local_path"].endswith("fixture.gba"))

    def test_atomic_json_is_parseable(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "manifest.json"
            pg.atomic_write_json(destination, {"schema_version": "1.0.0"})
            self.assertEqual(json.loads(destination.read_text(encoding="utf-8"))["schema_version"], "1.0.0")
            self.assertFalse(destination.with_suffix(".json.tmp").exists())

    @unittest.skipUnless(shutil.which("git"), "Git is required for the repository ignore policy")
    def test_private_data_patterns_are_gitignored(self):
        candidates = (
            "fixture.gba",
            "nested/save.sav",
            "nested/state.state0",
            "firmware.bios",
            ".local/runs/synthetic/events.jsonl",
            ".local/datasets/synthetic/manifest.json",
        )
        for candidate in candidates:
            with self.subTest(candidate=candidate):
                result = subprocess.run(
                    ["git", "check-ignore", "--no-index", "-q", candidate],
                    cwd=pg.ROOT,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, f"private path is not ignored: {candidate}")


if __name__ == "__main__":
    unittest.main()
