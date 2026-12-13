"""Synthetic, offline tests for PG-00 helpers; no user ROM bytes are used."""

"""Synthetic offline tests; no protected ROM bytes are fixtures."""

import json
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pg


def synthetic_gba(game_code: bytes = b"TEST", software_version: int = 0) -> bytes:
    data = bytearray(0xC0)
    data[0xA0:0xAC] = b"SYNTHETIC   "
    data[0xAC:0xB0] = game_code
    data[0xB0:0xB2] = b"01"
    data[0xB2] = 0x96
    data[0xBC] = software_version
    data[0xBD] = (-(sum(data[0xA0:0xBD]) + 0x19)) & 0xFF
    return bytes(data)


class FoundationTests(unittest.TestCase):
    def test_parses_known_fields_from_synthetic_header(self):
        data = bytearray(synthetic_gba(b"ABCD", 7))
        data[0xA0:0xAC] = b"TEST GAME   "
        data[0xBD] = (-(sum(data[0xA0:0xBD]) + 0x19)) & 0xFF
        parsed = pg.parse_gba_header(data)
        self.assertEqual(parsed["title"], "TEST GAME")
        self.assertEqual(parsed["game_code"], "ABCD")
        self.assertEqual(parsed["maker_code_hex"], "3031")
        self.assertEqual(parsed["software_version"], 7)
        self.assertTrue(parsed["header_checksum_valid"])

    def test_rejects_truncated_header(self):
        with self.assertRaises(ValueError):
            pg.parse_gba_header(b"short")

    def test_manifest_hashes_and_unknowns_are_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.gba"
            path.write_bytes(synthetic_gba())
            manifest = pg.inspect_rom(path)
        self.assertEqual(manifest["size_bytes"], 0xC0)
        self.assertEqual(len(manifest["sha256"]), 64)
        self.assertIsNone(manifest["revision"])
        self.assertIsNone(manifest["language"])
        self.assertEqual(manifest["compatibility"]["status"], "not_tested")
        self.assertEqual(manifest["classification"], "unknown")
        self.assertFalse(manifest["oracle_enabled"])
        self.assertIsNone(manifest["offset_profile"])
        self.assertTrue(manifest["local_path"].endswith("fixture.gba"))

    def test_realistic_path_with_spaces_and_unicode_is_read_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "arquivo com espaço e ação"
            folder.mkdir()
            path = folder / "cópia de teste.gba"
            path.write_bytes(synthetic_gba())
            path.chmod(stat.S_IREAD)
            folder.chmod(stat.S_IREAD)
            try:
                manifest = pg.inspect_rom(path)
                registered = pg.register_rom(path, "fixture in read-only directory", Path(temporary) / "private registry")
            finally:
                folder.chmod(stat.S_IREAD | stat.S_IWRITE | stat.S_IEXEC)
                path.chmod(stat.S_IREAD | stat.S_IWRITE)
            self.assertEqual(manifest["size_bytes"], 0xC0)
            self.assertEqual(registered["rom_id"], manifest["rom_id"])
            self.assertEqual(list(folder.iterdir()), [path])

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell wrapper is only available on Windows/PowerShell hosts")
    def test_cli_wrapper_accepts_unicode_path_with_spaces_and_redacts_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "arquivo com espaço e ação"
            folder.mkdir()
            path = folder / "cópia de teste.gba"
            path.write_bytes(synthetic_gba())
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-File", str(pg.ROOT / "scripts" / "pg.ps1"), "rom", "inspect", str(path)],
                cwd=pg.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(str(path), result.stdout)
            self.assertEqual(json.loads(result.stdout)["classification"], "unknown")

    def test_header_checksum_mismatch_is_reported_without_claiming_identity(self):
        damaged = bytearray(synthetic_gba())
        damaged[0xBD] ^= 1
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad-checksum.gba"
            path.write_bytes(damaged)
            manifest = pg.inspect_rom(path)
        self.assertFalse(manifest["header"]["header_checksum_valid"])
        self.assertEqual(manifest["classification"], "unknown")

    def test_compressed_archive_is_rejected_without_extraction(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "compressed.zip"
            path.write_bytes(b"synthetic archive fixture")
            with self.assertRaisesRegex(ValueError, "not extracted"):
                pg.inspect_rom(path)

    def test_defensive_size_limit_rejects_oversized_file_before_hashing(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "too-large.gba"
            with path.open("wb") as stream:
                stream.truncate(pg.MAX_GBA_IMAGE_SIZE + 1)
            with self.assertRaisesRegex(ValueError, "32 MiB limit"):
                pg.inspect_rom(path)

    def test_symlink_is_rejected_when_platform_allows_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "target.gba"
            link = Path(temporary) / "link.gba"
            target.write_bytes(synthetic_gba())
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"symlinks unavailable: {type(error).__name__}")
            with self.assertRaisesRegex(ValueError, "symlink or junction"):
                pg.inspect_rom(link)

    def test_symlink_guard_branch_with_mocked_path_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            link = Path(temporary) / "linked.gba"
            with (
                patch("pg._is_link_or_junction", side_effect=lambda candidate: candidate.name == "linked.gba"),
                self.assertRaisesRegex(ValueError, "symlink or junction"),
            ):
                pg.validate_rom_path(link)

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell is required to create a Windows junction")
    def test_real_junction_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            target.mkdir()
            (target / "fixture.gba").write_bytes(synthetic_gba())
            junction = root / "junction"
            quoted_junction = str(junction).replace("'", "''")
            quoted_target = str(target).replace("'", "''")
            result = subprocess.run(
                ["pwsh", "-NoProfile", "-Command", f"New-Item -ItemType Junction -Path '{quoted_junction}' -Target '{quoted_target}' | Out-Null"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0 or not junction.is_junction():
                self.skipTest("Windows junction creation unavailable")
            with self.assertRaisesRegex(ValueError, "symlink or junction"):
                pg.inspect_rom(junction / "fixture.gba")

    def test_reference_classifier_requires_all_signature_fields(self):
        profile = pg.load_rom_signatures()["profiles"][0]
        fingerprint = {
            "size_bytes": profile["size_bytes"],
            "sha1": profile["sha1"],
            "crc32": profile["crc32"],
            "header": {
                "game_code": profile["game_code"],
                "title": profile["header_title"],
                "maker_code_hex": profile["maker_code_hex"],
                "fixed_value": profile["fixed_value"],
                "software_version": profile["software_version"],
                "header_checksum_valid": True,
            },
        }
        self.assertEqual(pg.classify_rom(fingerprint)["classification"], "known")
        fingerprint["crc32"] = "00000000"
        self.assertEqual(pg.classify_rom(fingerprint)["classification"], "unknown")

    def test_register_duplicate_and_verify_use_private_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            source_a = folder / "path A.gba"
            source_b = folder / "path B.gba"
            data = synthetic_gba()
            source_a.write_bytes(data)
            source_b.write_bytes(data)
            registry = folder / "private registry"
            first = pg.register_rom(source_a, "fixture supplied for a synthetic test", registry)
            second = pg.register_rom(source_b, "same synthetic fixture at another path", registry)
            entries = pg.load_registered_roms(registry)
            report, code = pg.verify_registered_rom(first["rom_id"], registry)
            self.assertEqual(first["rom_id"], second["rom_id"])
            self.assertEqual(len(entries), 1)
            self.assertEqual(len(entries[0]["local_paths"]), 2)
            self.assertEqual(code, 0)
            self.assertEqual(report["integrity"], "verified")
            self.assertFalse(report["oracle_enabled"])
            self.assertIsNone(report["offset_profile"])

    def test_public_view_redacts_private_locations_and_origin(self):
        manifest = {
            "rom_id": "rom-0123456789abcdef",
            "local_path": "C:/private/rom.gba",
            "local_paths": ["C:/private/rom.gba"],
            "origin_declared_by_user": "user at C:/private",
        }
        visible = pg.public_rom_view(manifest)
        self.assertEqual(visible, {"rom_id": "rom-0123456789abcdef"})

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
