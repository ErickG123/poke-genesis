from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.event_contracts import SCHEMA_VERSION
from pokegenesis.isolation import AccessDenied, AccessRole, Namespace, open_namespace
from pokegenesis.knowledge import KnowledgeError, KnowledgeGraph, knowledge_id


class Pg18KnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.graph = self._graph()

    def _graph(self):
        read = open_namespace(self.root / "private", AccessRole.AGENT,
                              Namespace.AGENT_KNOWLEDGE, "read")
        write = open_namespace(self.root / "private", AccessRole.AGENT,
                               Namespace.AGENT_KNOWLEDGE, "write")
        graph = KnowledgeGraph(read, write, export_root=self.root / "exports")
        self.addCleanup(graph.close)
        return graph

    @staticmethod
    def _run(run_id="run-pg18-fixture", *, simulated=True):
        return {"record_type": "run", "record_id": run_id, "version": 1,
                "schema_version": SCHEMA_VERSION, "created_at_utc": "2026-12-12T22:00:00Z",
                "source": "pg18_test_fixture", "run_id": None, "parent_id": None,
                "provenance": {"simulated": simulated},
                "payload": {"kind": "science", "status": "COMPLETED", "mode": "VISION_ONLY",
                            "simulated": simulated}}

    def _create_run(self, run_id="run-pg18-fixture"):
        self.graph.write_handle.store_record(self._run(run_id))

    def _create_claim(self, key, *, variant="variant-fixture", context="map-fixture",
                      statement="The visual pattern is repeatable.", mode="VISION_ONLY"):
        return self.graph.create("claim", key, variant_id=variant, context_id=context,
                                 statement=statement, status="proposed",
                                 source_kind="agent_inference", simulated=True, access_mode=mode,
                                 attributes={"memory_topic": "fixture"})

    def test_stable_identity_is_scoped_to_variant_and_context(self):
        first = knowledge_id("claim", "collision", "variant-a", "map-1")
        self.assertEqual(first, knowledge_id("claim", "collision", "variant-a", "map-1"))
        self.assertNotEqual(first, knowledge_id("claim", "collision", "variant-b", "map-1"))
        self.assertNotEqual(first, knowledge_id("claim", "collision", "variant-a", "map-2"))

    def test_versions_are_append_only_and_stale_revision_is_rejected(self):
        created = self._create_claim("claim-revision")
        revised = self.graph.revise(created["node_id"], expected_version=1,
                                    statement="A later review narrows the pattern.",
                                    status="rejected", reason="new evidence is ambiguous")
        self.assertEqual(revised["version"], 2)
        self.assertEqual(self.graph.read_handle.get_record(created["node_id"], 1)["payload"]["status"], "proposed")
        self.assertEqual(self.graph.read_handle.get_record(created["node_id"])["payload"]["status"], "rejected")
        revisions = [row for row in self.graph.timeline() if row["record_id"] == created["node_id"]]
        self.assertEqual([row["version"] for row in revisions], [1, 2])
        with self.assertRaisesRegex(KnowledgeError, "stale"):
            self.graph.revise(created["node_id"], expected_version=1, status="rejected",
                              reason="stale write")

    def test_normalized_evidence_edges_support_refute_and_inconclusive(self):
        claim = self._create_claim("claim-links")
        for relation in ("supports", "refutes", "inconclusive"):
            self.graph.link_evidence(f"link-{relation}", claim_id=claim["node_id"],
                                     evidence_ref=f"event-{relation}", relation=relation,
                                     rationale=f"fixture {relation}", source_kind="agent_inference",
                                     variant_id="variant-fixture", context_id="map-fixture", simulated=True)
        edges = self.graph.read_handle.query_knowledge_edges(source_id=claim["node_id"])
        self.assertEqual({edge["relation"] for edge in edges}, {"supports", "refutes", "inconclusive"})
        self.assertTrue(all(edge["target_node_id"] is None for edge in edges))
        self.assertEqual(self.graph.integrity_report()["status"], "PASS")

    def test_observation_requires_run_evidence_and_explicit_simulation(self):
        with self.assertRaisesRegex(KnowledgeError, "run_id"):
            self.graph.create("observation", "observation-no-run", variant_id="variant-fixture",
                              context_id="map-fixture", statement="Seen in synthetic pixels.",
                              status="observed", source_kind="visual_observation", simulated=True,
                              evidence_refs=["frame-fixture"])
        self._create_run()
        observation = self.graph.create("observation", "observation-fixture", variant_id="variant-fixture",
                                        context_id="map-fixture", statement="A synthetic marker was observed.",
                                        status="observed", source_kind="visual_observation", simulated=True,
                                        run_id="run-pg18-fixture", evidence_refs=["frame-fixture"],
                                        attributes={"observed_status": "observed", "method_id": "fixture-review"},
                                        memory_type="episodic")
        record = self.graph.read_handle.get_record(observation["node_id"])
        self.assertTrue(record["provenance"]["simulated"])
        self.assertEqual(record["payload"]["memory_type"], "episodic")

    def test_access_mode_privileged_sources_and_reference_namespace_fail_closed(self):
        with self.assertRaises(AccessDenied):
            self._create_claim("oracle-mode", mode="VISION_ORACLE_REWARD")
        with self.assertRaises(KnowledgeError):
            self.graph.create("claim", "reference-source", variant_id="variant-fixture",
                              context_id="map-fixture", statement="Reference claim.", status="proposed",
                              source_kind="reference_atlas", simulated=False)
        with self.assertRaises(AccessDenied):
            open_namespace(self.root / "private", AccessRole.AGENT,
                           Namespace.REFERENCE_ATLAS, "read")
        reference = open_namespace(self.root / "private", AccessRole.RESEARCHER,
                                   Namespace.REFERENCE_ATLAS, "read")
        self.addCleanup(reference.close)
        with self.assertRaisesRegex(AccessDenied, "agent_knowledge"):
            KnowledgeGraph(reference, self.graph.write_handle, export_root=self.root / "wrong-export")

    def test_cross_variant_rule_needs_evidence_for_each_variant(self):
        attrs = {"scope_variant_ids": ["variant-a", "variant-b"]}
        with self.assertRaisesRegex(KnowledgeError, "every variant"):
            self.graph.create("rule_revision", "rule-cross-missing", variant_id="variant-a",
                              context_id="mechanic-fixture", statement="A tentative rule.",
                              status="proposed", source_kind="rule_review", simulated=True,
                              attributes=attrs)
        valid = {**attrs, "validated_variant_evidence": {
            "variant-a": "event-variant-a", "variant-b": "event-variant-b"}}
        rule = self.graph.create("rule_revision", "rule-cross-valid", variant_id="variant-a",
                                 context_id="mechanic-fixture", statement="A scoped test rule.",
                                 status="proposed", source_kind="rule_review", simulated=True,
                                 evidence_refs=["event-variant-a", "event-variant-b"], attributes=valid)
        edges = self.graph.read_handle.query_knowledge_edges(source_id=rule["node_id"], relation="supports")
        self.assertEqual({edge["target_ref"] for edge in edges}, {"event-variant-a", "event-variant-b"})

    def test_experiment_belief_skill_and_contradiction_are_distinct_records(self):
        first = self._create_claim("claim-contradiction-a")
        second = self._create_claim("claim-contradiction-b", statement="The visual pattern is not repeatable.")
        experiment = self.graph.create("experiment", "experiment-planned", variant_id="variant-fixture",
                                       context_id="map-fixture", statement="Compare two visual traces.",
                                       status="planned", source_kind="experiment_record", simulated=True,
                                       attributes={"stopping_rule": "budget_exhaustion",
                                                   "result": None, "randomization_seed": 17})
        belief = self.graph.create("belief", "belief-current", variant_id="variant-fixture",
                                   context_id="map-fixture", statement="Current belief remains uncertain.",
                                   status="active", source_kind="agent_inference", simulated=True,
                                   attributes={"confidence_basis": "not_calibrated"})
        skill = self.graph.create("skill", "skill-visual-inspection", variant_id="variant-fixture",
                                  context_id="map-fixture", statement="Inspect marker before acting.",
                                  status="candidate", source_kind="human_annotation", simulated=True,
                                  attributes={"origin": "human", "preconditions": ["screen_observed"],
                                              "failure_modes": ["ambiguous_frame"]},
                                  memory_type="procedural")
        contradiction = self.graph.record_contradiction(
            "contradiction-a-b", claim_ids=[first["node_id"], second["node_id"]],
            evidence_refs=["event-ambiguous-fixture"], variant_id="variant-fixture",
            context_id="map-fixture", statement="The two candidate claims conflict.",
            simulated=True)
        self.assertEqual(experiment["entity_type"], "experiment")
        self.assertEqual(belief["entity_type"], "belief")
        self.assertEqual(skill["entity_type"], "skill")
        conflict_edges = self.graph.read_handle.query_knowledge_edges(
            relation="contradicts", target_ref=first["node_id"])
        self.assertEqual(len(conflict_edges), 1)
        self.assertEqual(contradiction["entity_type"], "contradiction")

    def test_concepts_predictions_and_forbidden_model_payload(self):
        concept = self.graph.create("concept", "concept-pixel-cluster", variant_id="variant-fixture",
                                   context_id="map-fixture", statement="Unreviewed blue tile cluster.",
                                   status="provisional", source_kind="concept_cluster", simulated=True,
                                   attributes={"provisional_label": "blue-cluster", "aliases": ["blue patch"]},
                                   memory_type="spatial")
        alias = self.graph.relate_concept(concept["node_id"], "alias-local-id", relation="alias_of",
                                          local_key="concept-alias", variant_id="variant-fixture",
                                          context_id="map-fixture", statement="Alias candidate.", simulated=True)
        self.assertEqual(alias["entity_type"], "evidence_link")
        prediction = self.graph.create("prediction", "prediction-imagined", variant_id="variant-fixture",
                                       context_id="map-fixture", statement="The marker may change next frame.",
                                       status="pending", source_kind="agent_inference", simulated=True,
                                       attributes={"imagined": True})
        self.assertEqual(prediction["entity_type"], "prediction")
        with self.assertRaisesRegex(KnowledgeError, "outside explicit scientific knowledge"):
            self.graph.create("skill", "skill-model-weights", variant_id="variant-fixture",
                              context_id="map-fixture", statement="Model bytes.", status="candidate",
                              source_kind="agent_inference", simulated=True,
                              attributes={"origin": "learned", "model_weights": "not-allowed"})
        with self.assertRaisesRegex(KnowledgeError, "outside explicit scientific knowledge"):
            self.graph.create("claim", "claim-numeric-confidence", variant_id="variant-fixture",
                              context_id="map-fixture", statement="Unsupported confidence number.",
                              status="proposed", source_kind="agent_inference", simulated=True,
                              attributes={"confidence": 0.99})
        with self.assertRaisesRegex(KnowledgeError, "file paths"):
            self.graph.create("claim", "claim-private-path", variant_id="variant-fixture",
                              context_id="map-fixture", statement="Private path leak.",
                              status="proposed", source_kind="agent_inference", simulated=True,
                              attributes={"evidence_note": r"C:\Users\someone\secret.png"})

    def test_allowlisted_search_timeline_and_atomic_non_overwriting_export(self):
        self._create_claim("claim-export", statement="Repeatable visual doorway candidate.")
        self.graph.create("hypothesis", "hypothesis-export", variant_id="variant-fixture",
                          context_id="map-fixture", statement="The candidate is a doorway.",
                          status="testing", source_kind="agent_inference", simulated=True)
        hits = self.graph.search("doorway", entity_types=["hypothesis"])
        self.assertEqual(len(hits), 1)
        self.assertEqual(self.graph.open_questions()[0]["payload"]["entity_type"], "hypothesis")
        self.assertEqual(len(self.graph.timeline()), 2)
        first = self.graph.export_markdown(filename="knowledge.md")
        content = Path(first["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(), first["sha256"])
        self.assertIn("Sem registros.", content.decode("utf-8"))
        with self.assertRaisesRegex(KnowledgeError, "overwrite"):
            self.graph.export_markdown(filename="knowledge.md")

    def test_read_only_user_cannot_mutate_graph_and_sql_indexes_are_append_only(self):
        read_only = open_namespace(self.root / "private", AccessRole.AGENT,
                                   Namespace.AGENT_KNOWLEDGE, "read")
        self.addCleanup(read_only.close)
        with self.assertRaisesRegex(AccessDenied, "not open for write"):
            read_only.store_knowledge_record({}, entity_type="claim", variant_id="variant-fixture",
                                             context_id="map-fixture")
        with self.assertRaisesRegex(AccessDenied, "normalized KnowledgeGraph"):
            self.graph.write_handle.store_record({"record_type": "knowledge"})
        self._create_claim("claim-immutable")
        connection = self.graph.read_handle._store._connection
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("UPDATE knowledge_nodes SET context_id='tampered'")
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("DELETE FROM knowledge_nodes")

    def test_existing_v1_database_migrates_without_discarding_records(self):
        namespace_root = self.root / "legacy-v1"
        old_root = namespace_root / "knowledge"
        old_root.mkdir(parents=True)
        connection = sqlite3.connect(old_root / "events.sqlite3")
        sql = (ROOT / "packages/contracts/migrations/001_initial.sql").read_text(encoding="utf-8")
        connection.executescript(sql)
        connection.execute("INSERT INTO record_ids(record_id,record_type,created_at_utc) VALUES(?,?,?)",
                           ("run-legacy-v1", "run", "2026-12-12T20:00:00Z"))
        legacy_record = {"record_type": "run", "record_id": "run-legacy-v1", "version": 1,
                         "schema_version": SCHEMA_VERSION, "created_at_utc": "2026-12-12T20:00:00Z",
                         "source": "legacy_fixture", "run_id": None, "parent_id": None,
                         "provenance": {}, "payload": {"kind": "science", "status": "COMPLETED",
                                                         "mode": "VISION_ONLY"}}
        payload = json.dumps(legacy_record["payload"], separators=(",", ":"), sort_keys=True)
        provenance = "{}"
        record_hash = hashlib.sha256(json.dumps(legacy_record, separators=(",", ":"),
                                      sort_keys=True).encode()).hexdigest()
        connection.execute(
            "INSERT INTO record_versions(record_id,version,schema_version,created_at_utc,source,run_id,parent_id,"
            "provenance_json,payload_json,payload_sha256,record_sha256) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            ("run-legacy-v1", 1, SCHEMA_VERSION, "2026-12-12T20:00:00Z", "legacy_fixture", None, None,
             provenance, payload, hashlib.sha256(payload.encode()).hexdigest(), record_hash))
        connection.execute("PRAGMA user_version=1")
        connection.commit()
        connection.close()

        migrated = open_namespace(namespace_root, AccessRole.RESEARCHER,
                                  Namespace.AGENT_KNOWLEDGE, "read")
        self.addCleanup(migrated.close)
        self.assertEqual(migrated.get_record("run-legacy-v1")["payload"]["status"], "COMPLETED")
        self.assertEqual(migrated._store._connection.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(migrated.verify_integrity()["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
