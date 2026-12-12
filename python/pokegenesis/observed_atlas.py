"""PG-12 private observed atlas, evidence-linked route suggestions and recovery state."""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import os
import re
import time
import uuid
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .event_contracts import SCHEMA_VERSION, validate_event

ATLAS_PIPELINE_VERSION = "pg12-observed-atlas-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


@dataclass(frozen=True, slots=True)
class CellObservation:
    x: int
    y: int
    frame_id: str
    action_id: str | None
    appearance_id: str
    confidence: float
    source: str
    simulated: bool


@dataclass(frozen=True, slots=True)
class ObservedEdge:
    edge_id: str
    submap_id: str
    start: tuple[int, int]
    end: tuple[int, int]
    action_id: str
    evidence_refs: tuple[str, ...]
    confidence: float
    risk_cost: float
    simulated: bool
    status: str = "observed"


@dataclass(frozen=True, slots=True)
class Frontier:
    submap_id: str
    from_known: tuple[int, int]
    adjacent_unknown: tuple[int, int]
    known_path_cost: float
    risk_cost: float
    status: str = "candidate"


@dataclass(frozen=True, slots=True)
class LoopClosureProposal:
    proposal_id: str
    submap_id: str
    landmark_a: str
    landmark_b: str
    evidence_refs: tuple[str, ...]
    status: str
    reviewer: str | None = None
    review_refs: tuple[str, ...] = ()
    accepted: bool | None = None


@dataclass(frozen=True, slots=True)
class WarpLink:
    warp_id: str
    from_submap: str
    to_submap: str
    outbound_evidence: tuple[str, ...]
    return_evidence: tuple[str, ...]
    status: str


class ObservedAtlas:
    """Append-only in-memory atlas; `save_private` writes only to the caller's private root."""

    def __init__(self, run_id: str, variant_id: str, *, episode_id: str | None = None,
                 mode: str = "VISION_ONLY") -> None:
        for value, name in ((run_id, "run_id"), (variant_id, "variant_id")):
            if not isinstance(value, str) or not _ID.fullmatch(value):
                raise ValueError(f"{name} must be an opaque safe ID")
        if episode_id is not None and not _ID.fullmatch(episode_id):
            raise ValueError("episode_id must be an opaque safe ID")
        if mode != "VISION_ONLY":
            raise ValueError("observed atlas accepts only VISION_ONLY runs")
        self.run_id = run_id
        self.variant_id = variant_id
        self.episode_id = episode_id
        self.mode = mode
        self.submaps: dict[str, dict[str, Any]] = {}
        self.cells: dict[tuple[str, int, int], CellObservation] = {}
        self.cell_history: list[dict[str, Any]] = []
        self.landmarks: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, ObservedEdge] = {}
        self.loop_closures: dict[str, LoopClosureProposal] = {}
        self.warps: dict[str, WarpLink] = {}
        self.events: list[dict[str, Any]] = []
        self.snapshots: list[dict[str, Any]] = []
        self._no_progress: dict[str, int] = {}
        self._stuck_emitted: set[str] = set()

    def add_submap(self, submap_id: str, *, parent_submap_id: str | None = None,
                   entrance_frame_id: str | None = None, simulated: bool) -> dict[str, Any]:
        self._require_id(submap_id, "submap_id")
        if submap_id in self.submaps:
            raise ValueError("submap already exists")
        if parent_submap_id is not None and parent_submap_id not in self.submaps:
            raise ValueError("parent submap does not exist in this run/variant")
        if parent_submap_id and not entrance_frame_id:
            raise ValueError("submap transition requires an entrance frame reference")
        if not isinstance(simulated, bool):
            raise TypeError("submap provenance must be explicit")
        if self.submaps and next(iter(self.submaps.values()))["simulated"] != simulated:
            raise ValueError("real and synthetic submaps cannot share an atlas run")
        self.submaps[submap_id] = {"submap_id": submap_id, "parent_submap_id": parent_submap_id,
                                   "entrance_frame_id": entrance_frame_id, "pose": None,
                                   "pose_status": "unknown", "pose_history": [], "simulated": simulated}
        if entrance_frame_id:
            self._emit("submap_observed", entrance_frame_id, 0,
                       {"submap_id": submap_id, "parent_submap_id": parent_submap_id,
                        "pose_status": "unknown"}, simulated)
        return self.submaps[submap_id]

    def observe_cell(self, submap_id: str, x: int, y: int, *, frame_id: str,
                     appearance_id: str, confidence: float, source: str,
                     simulated: bool, action_id: str | None = None) -> CellObservation:
        if submap_id not in self.submaps:
            raise ValueError("cell observation refers to an unknown submap")
        self._require_id(frame_id, "frame_id")
        if action_id is not None:
            self._require_id(action_id, "action_id")
        if isinstance(x, bool) or not isinstance(x, int) or isinstance(y, bool) or not isinstance(y, int):
            raise TypeError("relative cell coordinates must be integers")
        self._require_id(appearance_id, "appearance_id")
        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError("confidence must be normalized to [0, 1]")
        if (source not in {"visual", "manual", "synthetic_fixture"}
                or not isinstance(simulated, bool)
                or (source == "synthetic_fixture" and not simulated)):
            raise TypeError("observation source/provenance is invalid")
        submap_simulated = self.submaps[submap_id]["simulated"]
        if submap_simulated != simulated:
            raise ValueError("real and synthetic observations cannot share a submap")
        cell = CellObservation(x, y, frame_id, action_id, appearance_id, confidence, source, simulated)
        self.cells[(submap_id, x, y)] = cell
        self.cell_history.append({"submap_id": submap_id, **asdict(cell)})
        self._emit("map_cell_observed", frame_id, 0, {"submap_id": submap_id, "x": x, "y": y,
                   "appearance_id": appearance_id, "confidence": confidence, "label": "unknown",
                   "action_id": action_id}, simulated)
        return cell

    def observe_landmark(self, submap_id: str, landmark_id: str, *, cell: tuple[int, int],
                         frame_id: str, appearance_id: str, confidence: float,
                         simulated: bool) -> dict[str, Any]:
        if submap_id not in self.submaps or (submap_id, *cell) not in self.cells:
            raise ValueError("landmark must be anchored to an observed cell in this submap")
        for value, name in ((landmark_id, "landmark_id"), (frame_id, "frame_id"), (appearance_id, "appearance_id")):
            self._require_id(value, name)
        if self.submaps[submap_id]["simulated"] != simulated:
            raise ValueError("landmark provenance does not match its submap")
        if not 0 <= confidence <= 1:
            raise ValueError("landmark confidence must be between zero and one")
        if not any(row["submap_id"] == submap_id and row["x"] == cell[0]
                   and row["y"] == cell[1] and row["frame_id"] == frame_id
                   for row in self.cell_history):
            raise ValueError("landmark evidence frame must contain an observed cell at its anchor")
        landmark = self.landmarks.setdefault(landmark_id, {"landmark_id": landmark_id,
                                      "submap_id": submap_id, "label": "unknown", "aliases": [],
                                      "sightings": []})
        if landmark["submap_id"] != submap_id:
            raise ValueError("landmark ID cannot silently cross submaps; use a reviewed loop-closure proposal")
        landmark["sightings"].append({"cell": list(cell), "frame_id": frame_id,
                                      "appearance_id": appearance_id, "confidence": confidence,
                                      "simulated": simulated})
        self._emit("landmark_candidate_observed", frame_id, 0,
                   {"landmark_id": landmark_id, "submap_id": submap_id, "cell": list(cell),
                    "appearance_id": appearance_id, "label": "unknown", "confidence": confidence}, simulated)
        return landmark

    def set_pose(self, submap_id: str, *, x: int, y: int, confidence: float,
                 frame_id: str, source: str, simulated: bool) -> None:
        if submap_id not in self.submaps or (submap_id, x, y) not in self.cells:
            raise ValueError("pose must refer to an observed cell in a known submap")
        if self.submaps[submap_id]["simulated"] != simulated:
            raise ValueError("pose provenance does not match the submap")
        self._require_id(frame_id, "frame_id")
        if not any(row["submap_id"] == submap_id and row["x"] == x and row["y"] == y
                   and row["frame_id"] == frame_id for row in self.cell_history):
            raise ValueError("pose frame must contain its observed cell")
        if (not math.isfinite(confidence) or not 0 <= confidence <= 1
                or source not in {"visual", "manual", "synthetic_fixture"}
                or not isinstance(simulated, bool)):
            raise ValueError("pose confidence/source is invalid")
        self.submaps[submap_id]["pose"] = {"x": x, "y": y, "confidence": confidence,
                                             "frame_id": frame_id, "source": source}
        self.submaps[submap_id]["pose_status"] = "uncertain" if confidence < 0.9 else "candidate"
        self.submaps[submap_id]["pose_history"].append(self.submaps[submap_id]["pose"].copy())

    def record_edge(self, submap_id: str, start: tuple[int, int], end: tuple[int, int], *,
                    action_id: str, evidence_refs: Sequence[str], confidence: float,
                    risk_cost: float = 0.0, movement_verified: bool, simulated: bool) -> ObservedEdge:
        if submap_id not in self.submaps:
            raise ValueError("edge submap does not exist")
        if (submap_id, *start) not in self.cells or (submap_id, *end) not in self.cells:
            raise ValueError("an observed edge requires observed start and end cells")
        if movement_verified is not True or len(set(evidence_refs)) < 2:
            raise ValueError("edge requires verified movement and two distinct evidence references")
        if not 0 <= confidence <= 1 or not math.isfinite(risk_cost) or risk_cost < 0:
            raise ValueError("edge confidence/risk is invalid")
        if self.submaps[submap_id]["simulated"] != simulated:
            raise ValueError("edge provenance does not match its submap")
        self._require_id(action_id, "action_id")
        for evidence in evidence_refs:
            self._require_id(evidence, "evidence_ref")
        for point in (start, end):
            if not any(row["submap_id"] == submap_id and row["x"] == point[0]
                       and row["y"] == point[1] and row["frame_id"] in evidence_refs
                       for row in self.cell_history):
                raise ValueError("edge evidence must include an observed frame for both endpoints")
        edge_id = f"edge-{uuid.uuid4().hex}"
        edge = ObservedEdge(edge_id, submap_id, start, end, action_id, tuple(evidence_refs),
                            confidence, risk_cost, simulated)
        self.edges[edge_id] = edge
        self._emit("observed_edge_added", evidence_refs[-1], 0, {"edge_id": edge_id,
                   "submap_id": submap_id, "start": list(start), "end": list(end),
                   "action_id": action_id, "confidence": confidence, "risk_cost": risk_cost}, simulated)
        return edge

    def plan_route(self, submap_id: str, start: tuple[int, int], goal: tuple[int, int], *,
                   risk_weight: float = 1.0) -> dict[str, Any]:
        if submap_id not in self.submaps or not 0 <= risk_weight <= 100:
            raise ValueError("route submap or risk weight is invalid")
        if (submap_id, *start) not in self.cells or (submap_id, *goal) not in self.cells:
            return {"status": "NO_KNOWN_PATH", "reason": "start_or_goal_not_observed", "path": [], "cost": None}
        adjacency: dict[tuple[int, int], list[tuple[tuple[int, int], float, str]]] = {}
        for edge in self.edges.values():
            if edge.submap_id != submap_id or edge.status != "observed":
                continue
            weight = 1.0 + edge.risk_cost * risk_weight + (1.0 - edge.confidence)
            adjacency.setdefault(edge.start, []).append((edge.end, weight, edge.edge_id))
        queue: list[tuple[float, float, tuple[int, int]]] = [(0.0, 0.0, start)]
        costs = {start: 0.0}
        parent: dict[tuple[int, int], tuple[tuple[int, int], str]] = {}
        while queue:
            _estimate, cost, node = heapq.heappop(queue)
            if cost != costs.get(node):
                continue
            if node == goal:
                break
            for neighbor, weight, edge_id in adjacency.get(node, []):
                candidate = cost + weight
                if candidate < costs.get(neighbor, math.inf):
                    costs[neighbor] = candidate
                    parent[neighbor] = (node, edge_id)
                    heapq.heappush(queue, (candidate, candidate, neighbor))
        if goal not in costs:
            return {"status": "NO_KNOWN_PATH", "reason": "no_observed_edges_connect_goal",
                    "path": [], "cost": None, "unknown_cells_traversed": 0}
        path = [goal]
        edge_ids = []
        cursor = goal
        while cursor != start:
            cursor, edge_id = parent[cursor]
            path.append(cursor)
            edge_ids.append(edge_id)
        path.reverse()
        edge_ids.reverse()
        return {"status": "ROUTE_CANDIDATE", "reason": "observed_edges_only",
                "path": [list(cell) for cell in path], "edge_ids": edge_ids, "cost": costs[goal],
                "unknown_cells_traversed": 0, "risk_weight": risk_weight}

    def frontiers(self, submap_id: str, start: tuple[int, int], *, risk_weight: float = 1.0) -> list[Frontier]:
        known = {(x, y) for (map_id, x, y) in self.cells if map_id == submap_id}
        candidates = set()
        for x, y in known:
            for neighbor in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if neighbor not in known:
                    candidates.add(((x, y), neighbor))
        frontiers = []
        for known_cell, unknown in candidates:
            path = self.plan_route(submap_id, start, known_cell, risk_weight=risk_weight)
            if path["status"] != "ROUTE_CANDIDATE":
                continue
            risk = sum(self.edges[edge_id].risk_cost for edge_id in path["edge_ids"])
            frontiers.append(Frontier(submap_id, known_cell, unknown, path["cost"], risk))
        return sorted(frontiers, key=lambda item: (item.known_path_cost + risk_weight * item.risk_cost,
                                                    item.adjacent_unknown[1], item.adjacent_unknown[0]))

    def suggest_frontier(self, submap_id: str, start: tuple[int, int], *,
                         frame_id: str, simulated: bool, risk_weight: float = 1.0) -> dict[str, Any]:
        choices = self.frontiers(submap_id, start, risk_weight=risk_weight)
        if not choices:
            return {"status": "NO_REACHABLE_FRONTIER", "frontier": None, "route": None}
        selected = choices[0]
        route = self.plan_route(submap_id, start, selected.from_known, risk_weight=risk_weight)
        self._emit("frontier_selected", frame_id, 0,
                   {"submap_id": submap_id, "known_endpoint": list(selected.from_known),
                    "adjacent_unknown": list(selected.adjacent_unknown), "score": selected.known_path_cost,
                    "action_required_before_entry": "observe_and_verify"}, simulated)
        self._emit("route_planned", frame_id, 0,
                   {"submap_id": submap_id, "status": route["status"], "path": route["path"],
                    "edge_ids": route.get("edge_ids", []), "unknown_cells_traversed": 0,
                    "controller": "manual_or_future_verified_controller"}, simulated)
        return {"status": "FRONTIER_CANDIDATE", "frontier": asdict(selected), "route": route,
                "alternatives": [asdict(item) for item in choices[1:]]}

    def propose_loop_closure(self, submap_id: str, landmark_a: str, landmark_b: str, *,
                             evidence_refs: Sequence[str]) -> LoopClosureProposal:
        if submap_id not in self.submaps or landmark_a == landmark_b:
            raise ValueError("loop closure requires a known submap and two distinct landmark IDs")
        if any(self.landmarks.get(landmark, {}).get("submap_id") != submap_id
               for landmark in (landmark_a, landmark_b)):
            raise ValueError("loop closure landmarks must have been observed in this submap")
        if len(set(evidence_refs)) < 2:
            raise ValueError("loop closure proposal requires at least two evidence refs")
        for evidence in evidence_refs:
            self._require_id(evidence, "evidence_ref")
        sightings = [sighting for landmark_id in (landmark_a, landmark_b)
                     for sighting in self.landmarks[landmark_id]["sightings"]]
        sighting_frames = {sighting["frame_id"] for sighting in sightings}
        if not set(evidence_refs).issubset(sighting_frames):
            raise ValueError("loop closure proposal refs must be frames containing the observed landmarks")
        proposal = LoopClosureProposal(f"loop-{uuid.uuid4().hex}", submap_id, landmark_a, landmark_b,
                                       tuple(evidence_refs), "pending_review")
        self.loop_closures[proposal.proposal_id] = proposal
        self._emit("loop_closure_proposed", evidence_refs[-1], 0, asdict(proposal),
                   self.submaps[submap_id]["simulated"])
        return proposal

    def review_loop_closure(self, proposal_id: str, *, reviewer: str,
                             review_refs: Sequence[str], accepted: bool) -> LoopClosureProposal:
        proposal = self.loop_closures.get(proposal_id)
        if proposal is None or proposal.status != "pending_review":
            raise ValueError("loop closure proposal is missing or already reviewed")
        if not isinstance(reviewer, str) or not _ID.fullmatch(reviewer) or len(set(review_refs)) < 2:
            raise ValueError("human review requires a reviewer and two independent evidence refs")
        for evidence in review_refs:
            self._require_id(evidence, "review_ref")
        if set(review_refs).intersection(proposal.evidence_refs):
            raise ValueError("loop closure review evidence must be independent from proposal evidence")
        reviewed = LoopClosureProposal(proposal.proposal_id, proposal.submap_id, proposal.landmark_a,
                                       proposal.landmark_b, proposal.evidence_refs, "reviewed",
                                       reviewer, tuple(review_refs), accepted)
        self.loop_closures[proposal_id] = reviewed
        self._emit("loop_closure_reviewed", review_refs[-1], 0,
                   {**asdict(reviewed), "reviewed_by_human": True},
                   self.submaps[proposal.submap_id]["simulated"])
        return reviewed

    def add_warp_evidence(self, warp_id: str, from_submap: str, to_submap: str, *,
                          direction: str, evidence_refs: Sequence[str], simulated: bool) -> WarpLink:
        self._require_id(warp_id, "warp_id")
        if from_submap not in self.submaps or to_submap not in self.submaps or from_submap == to_submap:
            raise ValueError("warp requires two distinct observed submaps")
        if direction not in {"outbound", "return"} or not evidence_refs:
            raise ValueError("warp direction and evidence are required")
        for evidence in evidence_refs:
            self._require_id(evidence, "evidence_ref")
        if self.submaps[from_submap]["simulated"] != simulated or self.submaps[to_submap]["simulated"] != simulated:
            raise ValueError("warp evidence provenance does not match both submaps")
        prior = self.warps.get(warp_id, WarpLink(warp_id, from_submap, to_submap, (), (), "candidate"))
        if direction == "outbound":
            if prior.outbound_evidence and (prior.from_submap, prior.to_submap) != (from_submap, to_submap):
                raise ValueError("warp ID cannot be reused for different outbound submaps")
            warp_from, warp_to = from_submap, to_submap
        else:
            if prior.outbound_evidence and (prior.from_submap, prior.to_submap) != (to_submap, from_submap):
                raise ValueError("return evidence must traverse the same warp in reverse")
            warp_from, warp_to = ((to_submap, from_submap) if prior.outbound_evidence
                                  else (from_submap, to_submap))
        refs = tuple(evidence_refs)
        updated = WarpLink(warp_id, warp_from, warp_to,
                           refs if direction == "outbound" else prior.outbound_evidence,
                           refs if direction == "return" else prior.return_evidence,
                           "observed_round_trip" if (refs if direction == "outbound" else prior.outbound_evidence)
                           and (refs if direction == "return" else prior.return_evidence) else "candidate")
        self.warps[warp_id] = updated
        self._emit("warp_evidence_added", refs[-1], 0, asdict(updated), simulated)
        return updated

    def record_action_outcome(self, episode_id: str, *, action_id: str, pose_before: tuple[int, int],
                              pose_after: tuple[int, int], frame_id: str, simulated: bool,
                              threshold: int = 3) -> dict[str, Any] | None:
        if not _ID.fullmatch(episode_id) or not _ID.fullmatch(action_id) or threshold < 2:
            raise ValueError("action/recovery parameters are invalid")
        if pose_before == pose_after:
            self._no_progress[episode_id] = self._no_progress.get(episode_id, 0) + 1
        else:
            self._no_progress[episode_id] = 0
            self._stuck_emitted.discard(episode_id)
        self._emit("movement_attempt_observed", frame_id, 0,
                   {"episode_id": episode_id, "action_id": action_id,
                    "pose_before": list(pose_before), "pose_after": list(pose_after),
                    "no_progress_count": self._no_progress[episode_id]}, simulated,
                   episode_id=episode_id)
        if self._no_progress[episode_id] < threshold or episode_id in self._stuck_emitted:
            return None
        self._stuck_emitted.add(episode_id)
        event = self._emit("stuck_detected", frame_id, 0,
                           {"episode_id": episode_id, "recovery": "manual_required",
                            "no_progress_count": self._no_progress[episode_id]}, simulated,
                           severity="warning", episode_id=episode_id)
        return event

    def append_snapshot(self) -> dict[str, Any]:
        state = self.to_dict(include_snapshots=False)
        payload = json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sha = hashlib.sha256(payload).hexdigest()
        previous = self.snapshots[-1]["sha256"] if self.snapshots else None
        diff = self._snapshot_diff(self.snapshots[-1]["state"], state) if self.snapshots else {
            "added_cells": len(state["cells"]), "updated_cells": 0, "added_edges": len(state["edges"]),
            "added_landmarks": len(state["landmarks"]), "base": None}
        snapshot = {"version": len(self.snapshots) + 1,
                    "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    "parent_sha256": previous, "sha256": sha, "diff": diff, "state": state}
        self.snapshots.append(snapshot)
        self._emit("atlas_snapshot_created", None, 0,
                   {"version": snapshot["version"], "sha256": sha,
                    "parent_sha256": previous, "diff": diff},
                   not self.submaps or all(submap["simulated"] for submap in self.submaps.values()))
        return snapshot

    @staticmethod
    def _snapshot_diff(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
        def keyed(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
            return {str(row[key]): row for row in rows}
        old_cells = {f"{row['submap_id']}:{row['x']}:{row['y']}": row for row in previous["cells"]}
        new_cells = {f"{row['submap_id']}:{row['x']}:{row['y']}": row for row in current["cells"]}
        old_edges = keyed(previous["edges"], "edge_id")
        new_edges = keyed(current["edges"], "edge_id")
        old_landmarks = keyed(previous["landmarks"], "landmark_id")
        new_landmarks = keyed(current["landmarks"], "landmark_id")
        return {"base": "previous_snapshot", "added_cells": len(new_cells.keys() - old_cells.keys()),
                "updated_cells": sum(1 for key in new_cells.keys() & old_cells.keys() if new_cells[key] != old_cells[key]),
                "added_edges": len(new_edges.keys() - old_edges.keys()),
                "added_landmarks": len(new_landmarks.keys() - old_landmarks.keys())}

    def save_private(self, private_root: str | Path) -> Path:
        root = Path(private_root).resolve()
        snapshot = self.append_snapshot()
        folder = root / self.run_id / self.variant_id
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"atlas-v{snapshot['version']}-{snapshot['sha256'][:12]}.json"
        if target.exists():
            raise FileExistsError("refusing to overwrite an existing observed-atlas snapshot")
        content = (json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.rename(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()
        return target

    def coverage(self, *, expected_cells: int | None = None) -> dict[str, Any]:
        if expected_cells is not None and (isinstance(expected_cells, bool) or expected_cells <= 0):
            raise ValueError("expected_cells must be a positive caller-supplied denominator")
        return {"observed_cell_count": len(self.cells), "expected_cell_count": expected_cells,
                "coverage": len(self.cells) / expected_cells if expected_cells else None,
                "denominator_source": "caller_supplied" if expected_cells else "unknown",
                "submap_count": len(self.submaps), "edge_count": len(self.edges),
                "mode": self.mode, "namespace": "observed"}

    def to_dict(self, *, include_snapshots: bool = True) -> dict[str, Any]:
        cells = [{"submap_id": key[0], **asdict(self.cells[key])} for key in sorted(self.cells)]
        edges = [asdict(self.edges[key]) for key in sorted(self.edges)]
        return {"schema_version": "1.0.0", "pipeline_version": ATLAS_PIPELINE_VERSION,
                "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "run_id": self.run_id, "episode_id": self.episode_id, "variant_id": self.variant_id,
                "mode": self.mode, "namespace": "observed", "reference_query_enabled": False,
                "submaps": [self.submaps[key] for key in sorted(self.submaps)], "cells": cells, "edges": edges,
                "cell_history": self.cell_history,
                "landmarks": [self.landmarks[key] for key in sorted(self.landmarks)],
                "loop_closures": [asdict(self.loop_closures[key]) for key in sorted(self.loop_closures)],
                "warps": [asdict(self.warps[key]) for key in sorted(self.warps)],
                "events": self.events, "snapshots": self.snapshots if include_snapshots else []}

    def _emit(self, event_type: str, frame_id: str | None, frame_index: int,
              payload: dict[str, Any], simulated: bool, *, severity: str = "info",
              episode_id: str | None = None) -> dict[str, Any]:
        event = validate_event({"event_id": f"event-{uuid.uuid4().hex}", "event_type": event_type,
                                "schema_version": SCHEMA_VERSION,
                                "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                                "monotonic_ns": time.perf_counter_ns(), "run_id": self.run_id,
                                "episode_id": episode_id or self.episode_id, "step_id": None, "frame_id": frame_id,
                                "branch_id": None, "correlation_id": None, "source": "pg12_observed_atlas",
                                "severity": severity,
                                "provenance": {"mode": self.mode, "simulated": simulated,
                                               "variant_id": self.variant_id, "namespace": "observed"},
                                "payload": payload})
        self.events.append(event)
        return event

    @staticmethod
    def _require_id(value: str, name: str) -> None:
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ValueError(f"{name} must be an opaque safe ID")

