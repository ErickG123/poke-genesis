"""PG-12 tests construct explicit synthetic graph/cell observations only."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.observed_atlas import ObservedAtlas


class PG12ObservedAtlasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.atlas = ObservedAtlas("run-synthetic-1", "variant-synthetic-1", episode_id="episode-synthetic-1")
        self.atlas.add_submap("submap-a", simulated=True)
        for x in range(3):
            self.atlas.observe_cell("submap-a", x, 0, frame_id=f"frame-{x}",
                                    appearance_id=f"appearance-{x}", confidence=0.8,
                                    source="synthetic_fixture", simulated=True)

    def edge(self, start: int, end: int) -> None:
        self.atlas.record_edge("submap-a", (start, 0), (end, 0), action_id=f"action-{start}-{end}",
                               evidence_refs=[f"frame-{start}", f"frame-{end}"], confidence=0.9,
                               risk_cost=0.1, movement_verified=True, simulated=True)

    def test_atlas_is_vision_only_and_variants_cannot_share_cells(self) -> None:
        with self.assertRaises(ValueError):
            ObservedAtlas("run-1", "variant-1", mode="HYBRID")
        other = ObservedAtlas("run-synthetic-1", "variant-synthetic-2")
        self.assertEqual(other.coverage()["observed_cell_count"], 0)
        self.assertFalse(other.to_dict()["reference_query_enabled"])
        self.assertEqual(other.to_dict()["namespace"], "observed")
        with self.assertRaisesRegex(ValueError, "cannot share an atlas run"):
            self.atlas.add_submap("submap-real", simulated=False)

    def test_only_verified_observed_edges_are_traversed(self) -> None:
        blocked = self.atlas.plan_route("submap-a", (0, 0), (2, 0))
        self.assertEqual(blocked["status"], "NO_KNOWN_PATH")
        with self.assertRaises(ValueError):
            self.atlas.record_edge("submap-a", (0, 0), (1, 0), action_id="action-not-verified",
                                   evidence_refs=["frame-0", "frame-1"], confidence=1,
                                   movement_verified=False, simulated=True)
        self.edge(0, 1)
        reverse = self.atlas.plan_route("submap-a", (1, 0), (0, 0))
        self.assertEqual(reverse["status"], "NO_KNOWN_PATH")
        frontier = self.atlas.suggest_frontier("submap-a", (0, 0), frame_id="frame-2", simulated=True)
        self.assertEqual(frontier["status"], "FRONTIER_CANDIDATE")
        self.assertEqual(frontier["route"]["path"], [[0, 0]])
        self.assertEqual(frontier["frontier"]["adjacent_unknown"], (0, -1))
        self.assertEqual(frontier["route"]["unknown_cells_traversed"], 0)
        self.edge(1, 2)
        path = self.atlas.plan_route("submap-a", (0, 0), (2, 0))
        self.assertEqual(path["path"], [[0, 0], [1, 0], [2, 0]])
        self.assertEqual(path["unknown_cells_traversed"], 0)
        with self.assertRaisesRegex(ValueError, "both endpoints"):
            self.atlas.record_edge("submap-a", (0, 0), (1, 0), action_id="action-bad-evidence",
                                   evidence_refs=["frame-0", "unrelated-frame"], confidence=1,
                                   movement_verified=True, simulated=True)
        self.edge(1, 0)
        self.assertEqual(self.atlas.plan_route("submap-a", (1, 0), (0, 0))["status"], "ROUTE_CANDIDATE")

    def test_loop_closure_requires_observed_landmarks_and_separate_human_review(self) -> None:
        self.atlas.observe_landmark("submap-a", "landmark-a", cell=(0, 0), frame_id="frame-0",
                                    appearance_id="appearance-a", confidence=0.8, simulated=True)
        self.atlas.observe_landmark("submap-a", "landmark-b", cell=(2, 0), frame_id="frame-2",
                                    appearance_id="appearance-b", confidence=0.8, simulated=True)
        proposal = self.atlas.propose_loop_closure("submap-a", "landmark-a", "landmark-b",
                                                   evidence_refs=["frame-0", "frame-2"])
        self.assertEqual(proposal.status, "pending_review")
        with self.assertRaises(ValueError):
            self.atlas.review_loop_closure(proposal.proposal_id, reviewer="reviewer-1",
                                           review_refs=["frame-0", "review-frame-b"], accepted=True)
        reviewed = self.atlas.review_loop_closure(proposal.proposal_id, reviewer="reviewer-1",
                                                  review_refs=["review-frame-a", "review-frame-b"], accepted=False)
        self.assertEqual(reviewed.status, "reviewed")
        self.assertFalse(reviewed.accepted)
        self.assertEqual(self.atlas.to_dict()["landmarks"][0]["label"], "unknown")

    def test_warp_requires_round_trip_and_preserves_directional_evidence(self) -> None:
        self.atlas.add_submap("submap-b", parent_submap_id="submap-a", entrance_frame_id="frame-door", simulated=True)
        outbound = self.atlas.add_warp_evidence("warp-1", "submap-a", "submap-b", direction="outbound",
                                                evidence_refs=["frame-out"], simulated=True)
        self.assertEqual(outbound.status, "candidate")
        returned = self.atlas.add_warp_evidence("warp-1", "submap-b", "submap-a", direction="return",
                                                evidence_refs=["frame-return"], simulated=True)
        self.assertEqual(returned.status, "observed_round_trip")
        self.assertEqual((returned.from_submap, returned.to_submap), ("submap-a", "submap-b"))

    def test_stuck_detection_requests_manual_recovery_and_resets_on_progress(self) -> None:
        for index in range(2):
            result = self.atlas.record_action_outcome("episode-synthetic-1", action_id=f"action-stuck-{index}",
                                                      pose_before=(0, 0), pose_after=(0, 0),
                                                      frame_id=f"frame-stuck-{index}", simulated=True)
            self.assertIsNone(result)
        stuck = self.atlas.record_action_outcome("episode-synthetic-1", action_id="action-stuck-final",
                                                 pose_before=(0, 0), pose_after=(0, 0),
                                                 frame_id="frame-stuck-final", simulated=True)
        self.assertEqual(stuck["payload"]["recovery"], "manual_required")
        resumed = self.atlas.record_action_outcome("episode-synthetic-1", action_id="action-progress",
                                                   pose_before=(0, 0), pose_after=(1, 0),
                                                   frame_id="frame-progress", simulated=True)
        self.assertIsNone(resumed)
        self.assertEqual(self.atlas.events[-1]["event_type"], "movement_attempt_observed")

    def test_private_snapshots_are_hash_linked_and_include_diffs(self) -> None:
        self.edge(0, 1)
        first = self.atlas.append_snapshot()
        self.atlas.observe_cell("submap-a", 1, 0, frame_id="frame-refresh", appearance_id="appearance-refresh",
                                confidence=0.7, source="synthetic_fixture", simulated=True)
        second = self.atlas.append_snapshot()
        self.assertEqual(second["parent_sha256"], first["sha256"])
        self.assertEqual(second["diff"]["updated_cells"], 1)
        self.assertEqual(self.atlas.events[-1]["event_type"], "atlas_snapshot_created")
        self.assertEqual(self.atlas.events[-1]["payload"]["sha256"], second["sha256"])
        with tempfile.TemporaryDirectory() as directory:
            path = self.atlas.save_private(directory)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["state"]["namespace"], "observed")
            self.assertEqual(saved["state"]["reference_query_enabled"], False)
            self.assertTrue(path.is_relative_to(Path(directory).resolve()))

    def test_coverage_denominator_stays_unknown_until_supplied(self) -> None:
        self.assertIsNone(self.atlas.coverage()["coverage"])
        self.assertEqual(self.atlas.coverage(expected_cells=10)["coverage"], 0.3)
        with self.assertRaises(ValueError):
            self.atlas.coverage(expected_cells=0)


if __name__ == "__main__":
    unittest.main()
