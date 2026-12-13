"""PG-23 budgeted campaign planning and observed-coverage accounting."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

TASK_KINDS = {"explore", "interact", "capture", "inventory", "heal", "train", "navigate", "gym", "progress", "flag_inference"}
PRECONDITION_STATES = {"satisfied", "unsatisfied", "unknown"}
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")


class ProgressionError(ValueError):
    """Campaign data is invalid or attempts to infer inaccessible world state."""


def _hash(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def build_progression_plan(*, campaign_id: str, targets: Sequence[Mapping[str, Any]], max_tasks: int,
                           max_frames: int, max_branches: int, max_wall_seconds: float) -> dict[str, Any]:
    """Schedule caller-supplied opaque observed targets; unknown prerequisites are blocked."""
    if not isinstance(campaign_id, str) or not _ID.fullmatch(campaign_id):
        raise ProgressionError("campaign_id must be a safe opaque ID")
    for name, value in (("max_tasks", max_tasks), ("max_frames", max_frames), ("max_branches", max_branches)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ProgressionError(f"{name} must be a positive integer")
    if isinstance(max_wall_seconds, bool) or not isinstance(max_wall_seconds, (int, float)) or not math.isfinite(max_wall_seconds) or max_wall_seconds <= 0:
        raise ProgressionError("max_wall_seconds must be positive")
    if not isinstance(targets, Sequence) or isinstance(targets, (str, bytes)):
        raise ProgressionError("targets must be a JSON array of objects")
    normalized = []
    seen = set()
    for raw in targets:
        if not isinstance(raw, Mapping):
            raise ProgressionError("each target must be an object")
        target_id, kind = raw.get("target_id"), raw.get("kind")
        if not isinstance(target_id, str) or not _ID.fullmatch(target_id) or target_id in seen:
            raise ProgressionError("target_id must be unique and opaque")
        seen.add(target_id)
        if kind not in TASK_KINDS:
            raise ProgressionError("unsupported progression task kind")
        preconditions = raw.get("preconditions")
        reviewed = raw.get("preconditions_reviewed")
        if not isinstance(preconditions, list) or not isinstance(reviewed, bool):
            raise ProgressionError("preconditions and explicit preconditions_reviewed are required")
        invalid = [item for item in preconditions if not isinstance(item, Mapping) or item.get("status") not in PRECONDITION_STATES]
        if invalid:
            raise ProgressionError("each precondition requires satisfied, unsatisfied, or unknown")
        priority, frames, seconds = raw.get("priority"), raw.get("estimated_frames"), raw.get("estimated_wall_seconds")
        if isinstance(priority, bool) or not isinstance(priority, (int, float)) or not 0 <= priority <= 1:
            raise ProgressionError("priority is a caller-supplied operational heuristic in [0, 1]")
        if isinstance(frames, bool) or not isinstance(frames, int) or frames < 1:
            raise ProgressionError("estimated_frames must be a positive integer")
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds <= 0:
            raise ProgressionError("estimated_wall_seconds must be positive")
        state = raw.get("observed_status", "unknown")
        if state not in {"unknown", "observed", "complete", "blocked"}:
            raise ProgressionError("observed_status must not claim unsupported world state")
        refs = raw.get("evidence_refs")
        if state in {"observed", "complete"} and (raw.get("review_status") != "reviewed" or raw.get("simulated") is not False
                or not isinstance(refs, list) or not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs)):
            raise ProgressionError("observed/complete status requires real reviewed evidence refs")
        prerequisite_state = "eligible" if reviewed and state != "blocked" and all(x["status"] == "satisfied" for x in preconditions) else "blocked"
        normalized.append({"target_id": target_id, "kind": kind, "priority": float(priority), "estimated_frames": frames,
                           "estimated_wall_seconds": float(seconds), "observed_status": state,
                           "preconditions_reviewed": reviewed, "preconditions": [dict(x) for x in preconditions],
                           "eligibility": prerequisite_state})
    ready = sorted((x for x in normalized if x["eligibility"] == "eligible" and x["observed_status"] != "complete"),
                   key=lambda x: (-x["priority"], x["estimated_frames"], x["target_id"]))
    selected = []
    deferred = [dict(x, schedule_status="blocked_unknown_or_unsatisfied_precondition") for x in normalized if x["eligibility"] != "eligible"]
    usage = {"tasks": 0, "frames": 0, "branches": 0, "wall_seconds": 0.0}
    for task in ready:
        if len(selected) >= max_tasks:
            deferred.append(dict(task, schedule_status="budget_task_limit")); continue
        if usage["frames"] + task["estimated_frames"] > max_frames or usage["wall_seconds"] + task["estimated_wall_seconds"] > max_wall_seconds or usage["branches"] + 1 > max_branches:
            deferred.append(dict(task, schedule_status="budget_exhausted")); continue
        selected.append({**task, "task_prompt": f"Investigate the assigned {task['kind']} objective using only visible evidence; record unknowns and stop if blocked."})
        usage["tasks"] += 1
        usage["frames"] += task["estimated_frames"]
        usage["branches"] += 1
        usage["wall_seconds"] += task["estimated_wall_seconds"]
    body = {"schema_version": "pg23-v1", "campaign_id": campaign_id, "status": "planned_not_executed",
            "mode": "VISION_ONLY", "simulated": False, "budget": {"tasks": max_tasks, "frames": max_frames,
            "branches": max_branches, "wall_seconds": float(max_wall_seconds)}, "planned_usage": usage,
            "tasks": selected, "deferred": deferred, "coverage_denominator": None,
            "denominator_status": "unknown_unless_caller_supplies_verified_scope",
            "reference_atlas_query_enabled": False}
    body["plan_sha256"] = _hash(body)
    return body


def observed_coverage(records: Sequence[Mapping[str, Any]], expected_target_ids: Sequence[str] | None = None) -> dict[str, Any]:
    """Count only reviewed real observed entries; preserve unknown denominator by default."""
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)):
        raise ProgressionError("observed records must be a list")
    verified = set()
    for record in records:
        if not isinstance(record, Mapping):
            raise ProgressionError("each observed record must be an object")
        if (record.get("simulated") is False and record.get("namespace") == "observed"
                and record.get("review_status") == "reviewed" and isinstance(record.get("evidence_refs"), list)
                and bool(record["evidence_refs"]) and all(isinstance(ref, str) and ref.strip() for ref in record["evidence_refs"])
                and isinstance(record.get("target_id"), str) and _ID.fullmatch(record["target_id"])):
            verified.add(record["target_id"])
    if expected_target_ids is None:
        return {"numerator": len(verified), "denominator": None, "fraction": None, "denominator_status": "unknown",
                "verified_target_ids": sorted(verified)}
    if not isinstance(expected_target_ids, Sequence) or isinstance(expected_target_ids, (str, bytes)):
        raise ProgressionError("expected target denominator must be a list of IDs")
    expected = set(expected_target_ids)
    if not expected or len(expected) != len(expected_target_ids) or any(not isinstance(item, str) or not _ID.fullmatch(item) for item in expected):
        raise ProgressionError("expected target denominator must be a non-empty verified ID set")
    coverage = verified.intersection(expected)
    return {"numerator": len(coverage), "denominator": len(expected), "fraction": len(coverage) / len(expected),
            "denominator_status": "caller_supplied_verified_scope", "verified_target_ids": sorted(coverage)}


def compare_observed_runs(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, Any]:
    """Compare versioned observed IDs only; this returns a diff and never merges reference data."""
    for snapshot in (before, after):
        if snapshot.get("namespace") != "observed" or snapshot.get("simulated") is not False:
            raise ProgressionError("run comparison accepts only real observed snapshots")
        if not isinstance(snapshot.get("version"), str) or not snapshot["version"]:
            raise ProgressionError("snapshot version is required")
        if not isinstance(snapshot.get("records"), list):
            raise ProgressionError("snapshot records must be a list")
        if any(not isinstance(row, Mapping) or not isinstance(row.get("target_id"), str) for row in snapshot["records"]):
            raise ProgressionError("snapshot rows require opaque target IDs")
    left_rows = [x for x in before["records"] if isinstance(x, Mapping) and isinstance(x.get("target_id"), str)]
    right_rows = [x for x in after["records"] if isinstance(x, Mapping) and isinstance(x.get("target_id"), str)]
    left = {x["target_id"]: x for x in left_rows}
    right = {x["target_id"]: x for x in right_rows}
    if len(left) != len(left_rows) or len(right) != len(right_rows):
        raise ProgressionError("snapshot target IDs must be unique")
    return {"from_version": before["version"], "to_version": after["version"],
            "added_ids": sorted(right.keys() - left.keys()), "removed_ids": sorted(left.keys() - right.keys()),
            "changed_ids": sorted(key for key in left.keys() & right.keys() if left[key] != right[key]),
            "merged": False, "namespace": "observed"}
