import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from pg29_docs_catalog import build_catalog, private_rom_fingerprints  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]


class DocumentCatalogTests(unittest.TestCase):
    def test_catalog_is_stable_redacted_and_keeps_atlas_namespaces_separate(self) -> None:
        catalog = build_catalog(ROOT, generated_at="2026-12-13T00:00:00Z")
        docs = {item["id"]: item for item in catalog["documents"]}
        self.assertEqual(catalog["document_count"], len(docs))
        self.assertIn("game/reference-atlas.md", docs)
        self.assertIn("game/cobertura.md", docs)
        self.assertEqual(docs["game/reference-atlas.md"]["namespace"], "reference_atlas")
        self.assertEqual(docs["game/cobertura.md"]["namespace"], "observed_atlas")
        self.assertNotIn("game/rom-identity.md", docs)
        self.assertNotIn("reports/PG-01-report.md", docs)
        self.assertNotIn("operations/inventario-ambiente.md", docs)
        self.assertTrue(all(not item["path"].startswith(".local/") for item in docs.values()))
        serialized = "\n".join(item["content"] for item in docs.values())
        for fingerprint in private_rom_fingerprints(ROOT):
            self.assertNotIn(fingerprint.lower(), serialized.lower())
        self.assertIn("[LOCAL_ROM_FINGERPRINT_REDACTED]", serialized)
        for item in docs.values():
            for reference in item["references"]:
                self.assertIn(reference["target_id"], docs)
        repeated = build_catalog(ROOT, generated_at="2026-12-13T00:00:00Z")
        self.assertEqual(catalog, repeated)

    def test_internal_references_are_resolved_only_inside_allowlist(self) -> None:
        catalog = build_catalog(ROOT, generated_at="2026-12-13T00:00:00Z")
        docs = {item["id"]: item for item in catalog["documents"]}
        phase_report = docs["reports/PG-28-report.md"]
        targets = {reference["target_id"] for reference in phase_report["references"]}
        self.assertIn("specifications/SPEC-0028-treinamento-paralelo.md", targets)
        self.assertTrue(all(target in docs for target in targets))


if __name__ == "__main__":
    unittest.main()
