"""Tests for atomic one-shot PG-26 review authorization files."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pokegenesis.mission_authorization import (
    MissionAuthorizationError,
    publish_authorization,
    validate_authorization,
)


class MissionAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.run_dir = Path(tempfile.mkdtemp())
        self.decision = "tutorial_a_next_confirmed"
        self.evidence_ref = "pg26-tutorial-before-0123456789abcdef"

    def test_publish_exposes_complete_json_and_leaves_no_temporary_file(self):
        target = publish_authorization(self.run_dir, decision=self.decision,
                                       evidence_ref=self.evidence_ref)

        value = json.loads(target.read_text(encoding="utf-8"))
        accepted = validate_authorization(value, decision=self.decision,
                                          evidence_ref=self.evidence_ref)
        self.assertEqual(accepted["decision"], self.decision)
        self.assertTrue(accepted["authorized_at_utc"].endswith("+00:00"))
        self.assertEqual(list(self.run_dir.iterdir()), [target])

    def test_existing_request_is_never_replaced(self):
        target = publish_authorization(self.run_dir, decision=self.decision,
                                       evidence_ref=self.evidence_ref)
        before = target.read_bytes()

        with self.assertRaisesRegex(MissionAuthorizationError, "one-shot"):
            publish_authorization(self.run_dir, decision=self.decision,
                                 evidence_ref=self.evidence_ref)

        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(list(self.run_dir.iterdir()), [target])

    def test_publish_rejects_unknown_decision_or_malformed_evidence_ref(self):
        with self.assertRaisesRegex(MissionAuthorizationError, "decision"):
            publish_authorization(self.run_dir, decision="save_game", evidence_ref=self.evidence_ref)
        with self.assertRaisesRegex(MissionAuthorizationError, "evidence_ref"):
            publish_authorization(self.run_dir, decision=self.decision, evidence_ref="wrong-run")

    def test_dialogue_mission_uses_its_own_evidence_namespace(self):
        target = publish_authorization(
            self.run_dir,
            decision="dialogue_continue_arrow_confirmed",
            evidence_ref="pg26-dialogue-before-0123456789abcdef",
        )

        value = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(value["decision"], "dialogue_continue_arrow_confirmed")
        self.assertIn("pg26-dialogue-before-", value["evidence_ref"])

    def test_validation_rejects_stale_frame_schema_timestamp_and_extra_fields(self):
        target = publish_authorization(self.run_dir, decision=self.decision,
                                       evidence_ref=self.evidence_ref)
        value = json.loads(target.read_text(encoding="utf-8"))
        variants = [
            {**value, "evidence_ref": "pg26-tutorial-before-fedcba9876543210"},
            {**value, "schema_version": "v0"},
            {**value, "authorized_at_utc": "2026-12-13T12:00:00"},
            {**value, "unexpected": True},
        ]
        for variant in variants:
            with self.subTest(variant=variant), self.assertRaises(MissionAuthorizationError):
                validate_authorization(variant, decision=self.decision,
                                       evidence_ref=self.evidence_ref)

    def test_publish_requires_existing_run_directory(self):
        with self.assertRaisesRegex(MissionAuthorizationError, "does not exist"):
            publish_authorization(self.run_dir / "missing", decision=self.decision,
                                 evidence_ref=self.evidence_ref)


if __name__ == "__main__":
    unittest.main()
