"""PG-07 tests use only curated public metadata and temporary SQLite stores."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.isolation import AccessDenied, AccessRole, Namespace, open_namespace
from pokegenesis.reference_atlas import (
    AtlasContractError,
    coverage_report,
    load_bundle,
    render_markdown,
    search_catalog,
    sync_catalog,
    verify_catalog,
)


class ReferenceAtlasTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_curated_bundle_is_pinned_and_does_not_claim_rom_compatibility(self):
        bundle = load_bundle()
        profile = bundle["source_profile"]
        self.assertEqual(profile["revision"], "ce6406d8c2eaf46d543c8a2606de0c3cb1951982")
        self.assertEqual(profile["license_status"], "not_declared")
        self.assertEqual(profile["target_rom_compatibility"], "unverified")
        self.assertEqual(len(bundle["entries"]), 7)
        self.assertTrue(all(entry["compatibility"] == "source_profile_only" for entry in bundle["entries"]))
        self.assertEqual(bundle["denominators"]["maps"], None)

    def test_entry_rejects_mismatched_source_revision_and_invalid_line_ranges(self):
        bundle = copy.deepcopy(load_bundle())
        bundle["entries"][0]["source"]["revision"] = "0" * 40
        with self.assertRaises(AtlasContractError):
            sync_catalog(bundle, private_root=self.root)
        bundle = copy.deepcopy(load_bundle())
        bundle["entries"][0]["evidence"][0]["line_start"] = 0
        with self.assertRaises(AtlasContractError):
            sync_catalog(bundle, private_root=self.root)

    def test_sync_is_idempotent_and_creates_private_searchable_coverage_catalog(self):
        first = sync_catalog(private_root=self.root)
        second = sync_catalog(private_root=self.root)
        self.assertEqual(first["new_versions"], 7)
        self.assertEqual(second["new_versions"], 0)
        self.assertEqual(second["idempotent_versions"], 7)
        with open_namespace(self.root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "read") as reference:
            self.assertEqual(reference._store.database_path.parent.resolve(), (self.root / "atlas" / "reference").resolve())
            integrity = reference.verify_integrity()
        self.assertEqual(integrity["status"], "PASS")
        verification = verify_catalog(private_root=self.root)
        self.assertEqual(verification["status"], "PASS")
        self.assertEqual(verification["indexed_entries"], 7)

        maps = search_catalog("pallet", private_root=self.root, category="maps")
        self.assertEqual([row["payload"]["entity_id"] for row in maps["matches"]], ["MAP_PALLET_TOWN"])
        edges = search_catalog("viridian", private_root=self.root, category="map_connections")
        self.assertEqual(len(edges["matches"]), 2)
        self.assertEqual(search_catalog("pallet%", private_root=self.root)["matches"], [])

        coverage = coverage_report(private_root=self.root)
        self.assertEqual(coverage["total_entries"], 7)
        self.assertEqual(coverage["categories"]["maps"]["entries"], 3)
        self.assertEqual(coverage["categories"]["map_connections"]["entries"], 4)
        self.assertEqual(coverage["categories"]["maps"]["denominator"], "unknown")
        self.assertIsNone(coverage["categories"]["maps"]["coverage_fraction"])

    def test_agent_cannot_open_reference_namespace_and_projection_has_no_catalog_data(self):
        with self.assertRaises(AccessDenied):
            open_namespace(self.root, AccessRole.AGENT, Namespace.REFERENCE_ATLAS, "read")
        from pokegenesis.isolation import AccessMode, build_agent_payload

        payload = build_agent_payload(
            AccessMode.VISION_ONLY, run_id="run-synthetic001", episode_id="episode-synthetic001",
            pixels_rgb8=bytes(240 * 160 * 3), action_history=[],
        )
        serialized = json.dumps(payload)
        for identifier in ("MAP_PALLET_TOWN", "MAP_ROUTE1", "MAP_VIRIDIAN_CITY"):
            self.assertNotIn(identifier, serialized)
        self.assertNotIn("reference_atlas", serialized)

    def test_generated_markdown_is_attributed_and_calls_out_gaps(self):
        rendered = render_markdown()
        self.assertIn("ce6406d8c2eaf46d543c8a2606de0c3cb1951982", rendered)
        self.assertIn("Licença declarada", rendered)
        self.assertIn("MAP_PALLET_TOWN", rendered)
        self.assertIn("Denominadores: desconhecidos", rendered)
        self.assertIn("não foi entregue ao agente", rendered)
        self.assertIn("permanecem sem cobertura inicial", rendered)
        self.assertNotIn("SYNTHETIC", rendered)


if __name__ == "__main__":
    unittest.main()
