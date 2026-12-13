from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SBOMSnapshotTests(unittest.TestCase):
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
                self.assertEqual(properties[name], hashlib.sha256((ROOT / relative).read_bytes()).hexdigest())

        self.assertGreaterEqual(len(components), 500)
        self.assertTrue(all(component.get("name") and component.get("version") for component in components))


if __name__ == "__main__":
    unittest.main()
