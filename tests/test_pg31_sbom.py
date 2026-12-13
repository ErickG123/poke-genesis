from __future__ import annotations

import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SBOM_SPEC = importlib.util.spec_from_file_location("pg31_sbom", ROOT / "scripts" / "pg31_sbom.py")
if _SBOM_SPEC is None or _SBOM_SPEC.loader is None:
    raise RuntimeError("cannot load the PG-31 SBOM generator")
_SBOM_MODULE = importlib.util.module_from_spec(_SBOM_SPEC)
_SBOM_SPEC.loader.exec_module(_SBOM_MODULE)
_canonical_lockfile_bytes = _SBOM_MODULE._canonical_lockfile_bytes


class SBOMSnapshotTests(unittest.TestCase):
    def test_lockfile_digest_input_is_stable_across_windows_line_endings(self) -> None:
        source = b"first = 1\nsecond = 2\n"
        windows_checkout = source.replace(b"\n", b"\r\n")
        self.assertEqual(_canonical_lockfile_bytes(source), _canonical_lockfile_bytes(windows_checkout))

    def test_cyclonedx_snapshot_covers_all_versioned_lockfiles(self) -> None:
        path = ROOT / "docs/security/sbom-local.cdx.json"
        sbom = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(sbom["bomFormat"], "CycloneDX")
        self.assertEqual(sbom["specVersion"], "1.5")
        components = sbom["components"]
        purls = [component["purl"] for component in components]
        self.assertEqual(len(purls), len(set(purls)))

        lockfiles = (
            "apps/desktop/package-lock.json",
            "apps/desktop/src-tauri/Cargo.lock",
            "crates/pg-logging/Cargo.lock",
            "requirements-pg09.lock",
            "requirements-pg14.lock",
        )
        properties = {item["name"]: item["value"] for item in sbom["metadata"]["properties"]}
        for relative in lockfiles:
            name = f"pokegenesis:lock-sha256:{relative}"
            with self.subTest(lockfile=relative):
                lock_bytes = _canonical_lockfile_bytes((ROOT / relative).read_bytes())
                self.assertEqual(properties[name], hashlib.sha256(lock_bytes).hexdigest())

        self.assertGreaterEqual(len(components), 500)
        self.assertTrue(all(component.get("name") and component.get("version") for component in components))


if __name__ == "__main__":
    unittest.main()
