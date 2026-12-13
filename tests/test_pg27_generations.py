from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pokegenesis.generation_experiment import score_transfer_response
from pokegenesis.generations import (
    GenerationError,
    GenerationLedger,
    export_view,
    inherited_claim_from_record,
    make_message,
    source_ref_from_record,
    validate_critic_test,
    validate_lineage,
    validate_manifest,
    validate_message,
    validate_paired_budgets,
    write_exclusive_json,
)


def budget(**overrides):
    return {"steps": 100, "frames": 6000, "branches": 1, "wall_seconds": 60.0, "tokens": 1024} | overrides


def manifest(generation_id="g-parent", **overrides):
    return {
        "schema_version": "pg27-v1", "generation_id": generation_id,
        "created_at_utc": "2026-12-13T12:00:00Z", "parent_ids": [],
        "source_refs": [],
        "agent_id": f"agent-{generation_id}", "role": "scientist", "model_id": "qwen-local",
        "model_sha256": None, "inheritance": ["none"], "inherited_claims": [], "artifact_refs": [],
        "environment_id": "environment-offline", "variant_id": "variant-local",
        "rom_sha256": None, "code_commit": "1" * 40, "dirty_hash": "2" * 64,
        "access_mode": "VISION_ONLY", "budget": budget(), "seed": 17, "status": "created",
    } | overrides


class GenerationManifestTests(unittest.TestCase):
    def test_root_manifest_is_valid_and_hash_deterministic(self):
        item = validate_manifest(manifest())
        self.assertEqual(item["generation_id"], "g-parent")
        self.assertEqual(validate_manifest(manifest()), item)

    def test_child_requires_existing_parent_and_explicit_transfer_type(self):
        parent = manifest()
        child = manifest("g-child", parent_ids=["g-parent"], inheritance=["structured"])
        with self.assertRaisesRegex(GenerationError, "parent generation is missing"):
            validate_manifest(child, known_generations={})
        validate_manifest(child, known_generations={"g-parent": parent})

    def test_lineage_rejects_cycles_and_orphan_parents(self):
        first = manifest("g-first", parent_ids=["g-second"], inheritance=["text"])
        second = manifest("g-second", parent_ids=["g-first"], inheritance=["text"])
        with self.assertRaisesRegex(GenerationError, "cycle"):
            validate_lineage({"g-first": first, "g-second": second})
        with self.assertRaisesRegex(GenerationError, "missing"):
            validate_lineage({"g-first": manifest("g-first", parent_ids=["missing"], inheritance=["text"])})

    def test_none_inheritance_cannot_hide_parent_or_claim(self):
        parent = manifest()
        validate_manifest(manifest("g-child", parent_ids=["g-parent"]), known_generations={"g-parent": parent})
        claim = {"claim_id": "claim-1", "version": 1, "statement": "A prior hypothesis remains uncertain.",
                 "status": "inconclusive", "context_id": "title",
                 "namespace": "agent_knowledge", "evidence_refs": ["evidence-1"], "provenance": {"source": "visual"},
                 "decision": "defer", "decision_reason": "retain source uncertainty", "representation": "structured"}
        with self.assertRaisesRegex(GenerationError, "none inheritance"):
            validate_manifest(manifest(inherited_claims=[claim]))

    def test_claim_transfer_preserves_epistemic_status_and_rejects_privileged_source(self):
        parent = manifest()
        claim = {"claim_id": "claim-1", "version": 2, "statement": "A prior hypothesis remains uncertain.",
                 "status": "inconclusive", "context_id": "title",
                 "namespace": "agent_knowledge", "evidence_refs": ["evidence-1"], "provenance": {"source": "real_visual_run"},
                 "decision": "adopt_as_prior", "decision_reason": "test as an uncertain prior", "representation": "structured"}
        claim["provenance"]["source_run_id"] = "run-source-1"
        source_ref = {"source_kind": "legacy_agent_knowledge", "run_id": "run-source-1", "record_id": "claim-1",
                      "version": 2, "namespace": "agent_knowledge"}
        child = manifest("g-child", parent_ids=["g-parent"], inheritance=["structured"],
                         inherited_claims=[claim], source_refs=[source_ref])
        self.assertEqual(validate_manifest(child, known_generations={"g-parent": parent})["inherited_claims"][0]["status"], "inconclusive")
        forbidden = {**child, "inherited_claims": [{**claim, "namespace": "oracle_eval"}]}
        with self.assertRaisesRegex(GenerationError, "only non-privileged"):
            validate_manifest(forbidden, known_generations={"g-parent": parent})

    def test_inheritance_artifacts_must_resolve_and_match_hash(self):
        artifact = {"artifact_id": "weights-a", "kind": "weights", "sha256": "a" * 64,
                    "source_generation_id": "g-parent"}
        child = manifest("g-child", parent_ids=["g-parent"], inheritance=["weights"], artifact_refs=[artifact])
        parent = manifest()
        with self.assertRaisesRegex(GenerationError, "not resolvable"):
            validate_manifest(child, known_generations={"g-parent": parent})
        validate_manifest(child, known_generations={"g-parent": parent},
                          available_artifacts={"weights-a": {"kind": "weights", "sha256": "a" * 64}})
        with self.assertRaisesRegex(GenerationError, "differs"):
            validate_manifest(child, known_generations={"g-parent": parent},
                              available_artifacts={"weights-a": {"kind": "weights", "sha256": "b" * 64}})

    def test_paired_budgets_require_equal_per_agent_caps(self):
        self.assertEqual(validate_paired_budgets([manifest(), manifest("g2")]), budget())
        with self.assertRaisesRegex(GenerationError, "identical"):
            validate_paired_budgets([manifest(), manifest("g2", budget=budget(tokens=2048))])

    def test_critic_must_propose_refutable_test_with_budget(self):
        proposal = {"null_hypothesis": "input delivery has no effect", "alternative_hypothesis": "input changes the screen",
                    "intervention": "one confirmed input", "control": "matched neutral frames",
                    "refuting_outcome": "repeatable visual change after input",
                    "budget": budget()}
        self.assertEqual(validate_critic_test(proposal)["refuting_outcome"], "repeatable visual change after input")
        with self.assertRaisesRegex(GenerationError, "refuting outcome"):
            validate_critic_test({key: value for key, value in proposal.items() if key != "refuting_outcome"})
        with self.assertRaisesRegex(GenerationError, "placeholder"):
            validate_critic_test({**proposal, "null_hypothesis": "proposed"})

    def test_role_rights_and_claim_evidence_references_are_allowlisted(self):
        message = make_message(generation_id="g-1", sender_id="critic-1", role="critic",
                               proposal_kind="falsifiable_test", body="Test input against neutral control.",
                               claim_refs=[{"id": "claim-1", "version": 2}],
                               evidence_refs=[{"id": "evidence-1", "version": 1}],
                               critic_test={"null_hypothesis": "input causes no screen change",
                                            "alternative_hypothesis": "input changes screen",
                                            "intervention": "one input", "control": "neutral frames",
                                            "refuting_outcome": "repeatable change",
                                            "budget": budget()}, message_id="msg-1",
                               created_at_utc="2026-12-13T12:00:00Z")
        checked = validate_message(message, claim_refs={("claim-1", 2)}, evidence_refs={("evidence-1", 1)})
        self.assertIn("propose_refutation_test", checked["rights"])
        self.assertNotIn("revise_knowledge", checked["rights"])

    def test_noncritic_cannot_write_critic_test_or_change_mode(self):
        message = make_message(generation_id="g-1", sender_id="teacher-1", role="teacher",
                               proposal_kind="inheritance_note", body="Retain the original uncertainty.")
        validate_message(message, claim_refs=set(), evidence_refs=set())
        with self.assertRaisesRegex(GenerationError, "only the critic"):
            validate_message({**message, "critic_test": {"untrusted": True}}, claim_refs=set(), evidence_refs=set())
        with self.assertRaisesRegex(GenerationError, "VISION_ONLY"):
            validate_message({**message, "access_mode": "ORACLE_ANALYSIS"}, claim_refs=set(), evidence_refs=set())

    def test_message_rejects_unknown_claim_reference(self):
        message = make_message(generation_id="g-1", sender_id="scientist-1", role="scientist",
                               proposal_kind="hypothesis", body="An explicitly untested hypothesis.",
                               claim_refs=[{"id": "missing", "version": 1}])
        with self.assertRaisesRegex(GenerationError, "unknown record"):
            validate_message(message, claim_refs=set(), evidence_refs=set())

    def test_exclusive_json_write_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "manifest.json"
            digest = write_exclusive_json(path, manifest())
            original = path.read_bytes()
            self.assertEqual(len(digest), 64)
            with self.assertRaises(FileExistsError):
                write_exclusive_json(path, manifest("changed"))
            self.assertEqual(path.read_bytes(), original)

    def test_real_shaped_pg18_record_keeps_source_provenance(self):
        source = {
            "record_type": "knowledge", "record_id": "kg-078cd4d95049a932b2f3a505098d361879074d10",
            "version": 3, "run_id": "run-pg18-vision-observation-20261212",
            "payload": {"namespace": "agent_knowledge", "entity_type": "hypothesis", "status": "inconclusive",
                        "statement": "Uma tecla pretendida como Start pode avançar a tela título.",
                        "context_id": "title-screen", "variant_id": "firered-local-unknown",
                        "access_mode": "VISION_ONLY", "evidence_refs": ["artifact-0412fe685b984df9", "artifact-25787832dcfc7dcc"]},
            "provenance": {"source_kind": "agent_inference", "access_mode": "VISION_ONLY", "simulated": False},
        }
        inherited = inherited_claim_from_record(source, decision="defer", decision_reason="preserve uncertainty",
                                                representation="structured")
        self.assertEqual(inherited["status"], "inconclusive")
        self.assertEqual(inherited["evidence_refs"], source["payload"]["evidence_refs"])
        self.assertEqual(inherited["provenance"]["source_kind"], source["provenance"]["source_kind"])
        self.assertEqual(inherited["provenance"]["source_run_id"], source["run_id"])
        self.assertEqual(inherited["provenance"]["source_version"], source["version"])

    def test_ledger_records_decisions_replications_conflicts_and_verifies_chain(self):
        source = {
            "record_type": "knowledge", "record_id": "claim-1", "version": 1,
            "run_id": "run-source-1",
            "payload": {"namespace": "agent_knowledge", "entity_type": "hypothesis", "status": "inconclusive",
                        "statement": "A visual input may change the title screen.", "context_id": "title",
                        "variant_id": "variant-local", "access_mode": "VISION_ONLY", "evidence_refs": ["evidence-source"]},
            "provenance": {"source_kind": "agent_inference", "access_mode": "VISION_ONLY", "simulated": False},
        }
        with tempfile.TemporaryDirectory() as temp:
            ledger = GenerationLedger(Path(temp))
            ledger.create_generation(manifest())
            inherited = inherited_claim_from_record(source, decision="adopt_as_prior", decision_reason="keep it inconclusive",
                                                    representation="structured")
            second_source = {**source, "record_id": "claim-2",
                             "payload": {**source["payload"], "status": "proposed",
                                         "statement": "The screen changed after the intended input."}}
            second_claim = inherited_claim_from_record(second_source, decision="defer",
                                                       decision_reason="Await independent evidence.",
                                                       representation="structured")
            child = manifest("g-child", parent_ids=["g-parent"], inheritance=["structured"],
                             inherited_claims=[inherited, second_claim],
                             source_refs=[source_ref_from_record(source), source_ref_from_record(second_source)])
            ledger.create_generation(child)
            ledger.record_inheritance_decision(generation_id="g-child", source_record=source,
                                               decision="adopt_as_prior", decision_reason="keep it inconclusive",
                                               representation="structured")
            replication = ledger.record_replication(generation_id="g-child", source_claim_id="claim-1", source_version=1,
                                                    relation="inconclusive", context_id="title",
                                                    evidence_refs=["evidence-independent"], rationale="one visual trial is insufficient")
            self.assertEqual(replication["payload"]["new_rule_status"], "proposed")
            conflict = ledger.record_conflict(generation_id="g-child", context_id="title",
                                              claim_refs=[{"id": "claim-1", "version": 1, "status": "inconclusive",
                                                           "context_id": "title", "namespace": "agent_knowledge"},
                                                          {"id": "claim-2", "version": 1, "status": "proposed",
                                                           "context_id": "title", "namespace": "agent_knowledge"}],
                                              rationale="claims disagree about whether input delivery is established")
            self.assertEqual(conflict["payload"]["resolution"], "unresolved")
            self.assertFalse(conflict["payload"]["source_claims_mutated"])
            self.assertEqual(len(GenerationLedger(Path(temp)).events), 5)
            view_path = Path(temp) / "lineage-view.json"
            export_view(ledger, view_path)
            exported = json.loads(view_path.read_text(encoding="utf-8"))
            self.assertEqual(exported["schema_version"], "pg27-view-v1")
            self.assertEqual(len(exported["generations"]), 2)
            self.assertEqual(len(exported["events"]), 5)
            journal = Path(temp) / "events.jsonl"
            journal.write_text(journal.read_text(encoding="utf-8").replace("claim-1", "claim-x", 1), encoding="utf-8")
            with self.assertRaisesRegex(GenerationError, "hash"):
                GenerationLedger(Path(temp))

    def test_transfer_score_checks_status_references_and_test_shape_without_game_truth(self):
        response = {"epistemic_status": "inconclusive", "cited_claim_refs": ["claim-1"],
                    "cited_evidence_refs": ["evidence-1"],
                    "proposal": {"null_hypothesis": "no effect", "alternative_hypothesis": "input changes screen",
                                 "intervention": "one input", "control": "neutral frames",
                                 "refuting_outcome": "repeatable transition"}}
        score = score_transfer_response(response, condition="structured", claim_id="claim-1",
                                        source_status="inconclusive", evidence_refs=["evidence-1"])
        self.assertTrue(score["schema_valid"])
        self.assertTrue(score["references_allowed"])
        self.assertTrue(score["source_refs_complete"])
        self.assertTrue(score["epistemic_status_preserved"])
        self.assertFalse(score["overclaim"])
        overclaim = score_transfer_response({**response, "epistemic_status": "supported"}, condition="structured",
                                            claim_id="claim-1", source_status="inconclusive", evidence_refs=["evidence-1"])
        self.assertTrue(overclaim["overclaim"])
        scratch = score_transfer_response({**response, "epistemic_status": "unknown", "cited_claim_refs": [],
                                           "cited_evidence_refs": []}, condition="no_inheritance", claim_id="claim-1",
                                          source_status="inconclusive", evidence_refs=["evidence-1"])
        self.assertTrue(scratch["epistemic_status_preserved"])
        self.assertTrue(scratch["source_refs_complete"])


if __name__ == "__main__":
    unittest.main()
