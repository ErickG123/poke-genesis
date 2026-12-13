"""All variant data below is synthetic software-fixture input, never a ROM or game variant."""

import unittest

from pokegenesis.variants import (
    VariantError,
    agent_variant_view,
    build_variant_manifest,
    preregister_splits,
    validate_split_manifest,
)


class PG24VariantTests(unittest.TestCase):
    def test_software_fixture_cannot_claim_a_modified_game(self):
        manifest = build_variant_manifest(variant_id="var-0123456789abcdef", simulated=True, backend="software_fixture")
        self.assertEqual(manifest["target"], "none")
        self.assertTrue(manifest["simulated"])
        self.assertIsNone(manifest["base_hash"])
        with self.assertRaisesRegex(VariantError, "non-synthetic"):
            agent_variant_view(manifest)

    def test_synthetic_mode_rejects_rom_patch_or_semantic_game_changes(self):
        with self.assertRaisesRegex(VariantError, "software-only"):
            build_variant_manifest(variant_id="var-0123456789abcdef", simulated=True, backend="software_fixture", base_hash="0" * 64)

    def test_real_variant_fails_closed_without_all_build_gates(self):
        with self.assertRaisesRegex(VariantError, "blocked until"):
            build_variant_manifest(variant_id="var-0123456789abcdef", simulated=False, backend="local_build")

    def test_real_manifest_requires_evidence_refs_for_each_gate(self):
        with self.assertRaisesRegex(VariantError, "references for every"):
            build_variant_manifest(variant_id="var-0123456789abcdef", simulated=False, backend="local_build",
                base_hash="0" * 64, patch_hash="1" * 64, semantic_changes=[{"change_id": "change-a"}],
                split_manifest_sha256="2" * 64, base_unchanged_verified=True, build_verified=True,
                boot_verified=True, playability_verified=True)

    def test_preregistered_splits_are_repeatable_and_nonempty(self):
        ids = [f"var-{index:016x}" for index in range(10)]
        first = preregister_splits(ids, b"a" * 32)
        second = preregister_splits(ids, b"a" * 32)
        self.assertEqual(first, second)
        self.assertEqual(set(first["split_map"].values()), {"train", "dev", "test"})
        validate_split_manifest(first)

    def test_split_manifest_tampering_is_detected(self):
        value = preregister_splits([f"var-{index:016x}" for index in range(3)], b"b" * 32)
        variant_id = next(iter(value["split_map"]))
        value["split_map"][variant_id] = "test" if value["split_map"][variant_id] != "test" else "train"
        with self.assertRaisesRegex(VariantError, "commitment does not match"):
            validate_split_manifest(value)

    def test_split_requires_opaque_ids_and_private_key(self):
        with self.assertRaisesRegex(VariantError, "opaque var-hex"):
            preregister_splits(["viridian", "pewter", "cave"], b"c" * 32)
        with self.assertRaisesRegex(VariantError, "32 bytes"):
            preregister_splits([f"var-{index:016x}" for index in range(3)], b"short")

    def test_blind_view_is_an_explicit_allowlist(self):
        # Adversarial in-memory manifest is a synthetic unit fixture, not a verified variant.
        manifest = {"schema_version": "pg24-v1", "variant_id": "var-0123456789abcdef",
            "status": "verified_variant", "simulated": False, "backend": "local_build", "mode": "VISION_ONLY",
            "base_hash": "0" * 64, "patch_hash": "1" * 64, "split_manifest_sha256": "2" * 64,
            "semantic_changes": [{"change_id": "hidden-change-1", "answer": "hidden-effectivity"}],
            "verification": {key: True for key in ("base_unchanged", "build", "boot", "playability")},
            "verification_refs": {key: "ev-test" for key in ("base_unchanged", "build", "boot", "playability")},
            "seed": "secret-seed", "oracle_answer": "hidden-answer"}
        view = agent_variant_view(manifest)
        encoded = str(view)
        self.assertNotIn("hidden-change-1", encoded)
        self.assertNotIn("hidden-effectivity", encoded)
        self.assertNotIn("secret-seed", encoded)
        self.assertNotIn("hidden-answer", encoded)
        self.assertEqual(set(view), {"schema_version", "variant_id", "mode", "task"})

    def test_real_manifest_cannot_use_descriptive_variant_id(self):
        with self.assertRaisesRegex(VariantError, "opaque var-hex"):
            build_variant_manifest(variant_id="fire-red-water-world", simulated=True, backend="software_fixture")


if __name__ == "__main__":
    unittest.main()
