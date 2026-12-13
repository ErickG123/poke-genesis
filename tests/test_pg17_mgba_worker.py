from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.mgba_worker import MGBARuntimeError, MGBARuntimeWorker


class MGBARuntimeWorkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rom = self.root / "source.gba"
        self.rom.write_bytes(bytes(range(256)) * 16)
        self.rom_hash = hashlib.sha256(self.rom.read_bytes()).hexdigest()
        self.fake_emulator = self.root / "fake_mgba.py"
        self.fake_emulator.write_text(textwrap.dedent("""
            import json, os, pathlib, sys, time
            pathlib.Path(sys.argv[1]).write_text(json.dumps({
                "argv": sys.argv[1:], "appdata": os.environ["APPDATA"],
                "localappdata": os.environ["LOCALAPPDATA"]
            }))
            while True:
                time.sleep(0.05)
        """), encoding="utf-8")

    def _worker(self, branch_id: str) -> MGBARuntimeWorker:
        return MGBARuntimeWorker(
            branch_id=branch_id,
            source_rom=self.rom,
            run_root=self.root / "run",
            executable=Path(sys.executable),
            expected_sha256=self.rom_hash,
            expected_game_code="AGB-BPRE",
            command_prefix=(sys.executable, str(self.fake_emulator),
                            str(self.root / f"{branch_id}.json")),
            startup_timeout_seconds=1,
        )

    def test_parallel_workers_have_distinct_rom_config_bridge_and_processes(self):
        original_stat = self.rom.stat()
        original_bytes = self.rom.read_bytes()
        left, right = self._worker("branch-left"), self._worker("branch-right")
        try:
            left_script, right_script = left.prepare(), right.prepare()
            self.assertNotEqual(left_script, right_script)
            self.assertIn("ROLLBACK_BETWEEN_CALLS = true",
                          left_script.read_text(encoding="utf-8"))
            left_id = left.start()
            right_id = right.start()
            self.assertNotEqual(left_id.process_id, right_id.process_id)
            self.assertNotEqual(left_id.rom_copy, right_id.rom_copy)
            self.assertEqual(left_id.rom_sha256, self.rom_hash)
            self.assertEqual(right_id.rom_sha256, self.rom_hash)
            self.assertNotEqual(left_id.save_path_expected, right_id.save_path_expected)
            self.assertNotEqual(left_id.config_home, right_id.config_home)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline and not (self.root / "branch-right.json").exists():
                time.sleep(0.01)
            left_process = json.loads((self.root / "branch-left.json").read_text(encoding="utf-8"))
            right_process = json.loads((self.root / "branch-right.json").read_text(encoding="utf-8"))
            self.assertEqual(left_process["appdata"], str(left.config_home / "roaming"))
            self.assertEqual(right_process["appdata"], str(right.config_home / "roaming"))
            left.close()
            self.assertIsNone(right.process.poll())
            self.assertEqual(self.rom.read_bytes(), original_bytes)
            self.assertEqual((self.rom.stat().st_size, self.rom.stat().st_mtime_ns),
                             (original_stat.st_size, original_stat.st_mtime_ns))
        finally:
            left.close()
            right.close()

    def test_existing_branch_is_never_overwritten(self):
        worker = self._worker("branch-existing")
        worker.branch_dir.mkdir(parents=True)
        marker = worker.branch_dir / "keep.txt"
        marker.write_text("preserve", encoding="utf-8")
        with self.assertRaisesRegex(MGBARuntimeError, "already exists"):
            worker.prepare()
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")

    def test_source_hash_mismatch_fails_before_branch_creation(self):
        worker = self._worker("branch-wrong-hash")
        worker.expected_sha256 = "0" * 64
        with self.assertRaisesRegex(MGBARuntimeError, "differs"):
            worker.prepare()
        self.assertFalse(worker.branch_dir.exists())

    def test_worker_attests_branchmanager_runtime_contract_after_process_start(self):
        runtime_dir = self.root / "manager" / "branch-contract" / "runtime"
        runtime_dir.mkdir(parents=True)
        worker = MGBARuntimeWorker(
            branch_id="branch-contract",
            source_rom=self.rom,
            run_root=self.root / "manager",
            executable=Path(sys.executable),
            expected_sha256=self.rom_hash,
            expected_game_code="AGB-BPRE",
            command_prefix=(sys.executable, str(self.fake_emulator),
                            str(self.root / "contract-worker.json")),
            startup_timeout_seconds=1,
            branch_runtime_dir=runtime_dir,
        )
        try:
            worker.prepare()
            worker.start()
            self.assertEqual(Path(worker.runtime_dir), runtime_dir)
            self.assertFalse(worker.capabilities.simulated)
            self.assertEqual(worker.branch_isolation, {
                "private_runtime": True,
                "save_isolated": True,
                "rom_sha256": self.rom_hash,
                "process_id": worker.process.pid,
            })
            frame = runtime_dir / "frame.png"
            frame.write_bytes(b"selected-frame")
            evidence = worker._preserve_frame("restore")
            self.assertEqual(evidence.read_bytes(), b"selected-frame")
            second_evidence = worker._preserve_frame("restore")
            self.assertNotEqual(evidence, second_evidence)
            self.assertEqual(second_evidence.read_bytes(), b"selected-frame")
        finally:
            worker.close()


if __name__ == "__main__":
    unittest.main()
