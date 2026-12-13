"""Preregistered, budget-matched discovery campaign contracts (PG-21)."""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections.abc import Mapping, Sequence
from typing import Any

STRATEGIES = ("active", "passive", "random")
QUESTIONS = (
    ("q-traversal", "Can movement proceed under this context?"),
    ("q-interaction", "Does an interaction produce a visible change under this context?"),
    ("q-transition", "Does the scene transition under this context?"),
    ("q-encounter", "Is an encounter observed during this sampled context?"),
)


class CampaignError(ValueError):
    """Campaign specification is incomplete or leaks evaluation information."""


def _digest(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def build_campaign(*, campaign_id: str, context_ids: Sequence[str], replicates: int,
                   frames_per_branch: int, branches_per_strategy: int, seed: int) -> dict[str, Any]:
    """Create a balanced preregistration; contexts must be opaque, observed IDs, not names/labels."""
    if not isinstance(campaign_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", campaign_id):
        raise CampaignError("campaign_id must be a safe ID")
    if not context_ids or any(not isinstance(x, str) or not re.fullmatch(r"ctx-[A-Za-z0-9._-]{1,80}", x) for x in context_ids):
        raise CampaignError("context_ids must be opaque ctx- IDs, without terrain names")
    if len(set(context_ids)) != len(context_ids):
        raise CampaignError("context_ids must be unique")
    for name, value in (("replicates", replicates), ("frames_per_branch", frames_per_branch), ("branches_per_strategy", branches_per_strategy)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise CampaignError(f"{name} must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise CampaignError("seed must be explicit integer")
    rows = []
    rng = random.Random(seed)
    for context in sorted(context_ids):
        for replicate in range(1, replicates + 1):
            group = list(STRATEGIES)
            rng.shuffle(group)
            for order, strategy in enumerate(group):
                for branch_index in range(1, branches_per_strategy + 1):
                    assignment_id = f"{campaign_id}:{context}:{replicate}:{strategy}:{branch_index}"
                    rows.append({"assignment_id": assignment_id, "context_id": context,
                                 "replicate": replicate, "strategy": strategy,
                                 "branch_id": f"br-{hashlib.sha256(assignment_id.encode()).hexdigest()[:16]}",
                                 "frame_budget": frames_per_branch, "assignment_order": order + 1,
                                 "snapshot_independent_required": True})
    body = {
        "schema_version": "pg21-v1", "campaign_id": campaign_id, "status": "preregistered",
        "mode": "VISION_ONLY", "simulated": False,
        "agent_task": "Investigate visible surroundings using the assigned procedure and fixed frame budget. Record observations and uncertainty; do not consult evaluation data.",
        "strategies": list(STRATEGIES), "contexts": sorted(context_ids), "replicates": replicates,
        "branches_per_strategy": branches_per_strategy, "frames_per_branch": frames_per_branch,
        "total_branch_assignments": len(rows), "seed_sha256": hashlib.sha256(str(seed).encode()).hexdigest(),
        "questions_private": [{"question_id": key, "question": question} for key, question in QUESTIONS],
        "assignments": rows,
        "evaluation_blinding": {"answer_key_in_agent_manifest": False, "oracle_access_during_run": False,
                                 "evaluator_runs_after_agent_run_close": True},
        "analysis_minimum_independent_branches": 2,
        "claims": "No event at the sampled frame budget is not evidence of absence; report only observed event counts and uncertainty.",
    }
    body["protocol_sha256"] = _digest(body)
    return body


def agent_view(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Return the agent-facing subset with no private question bank or evaluation labels."""
    validate_campaign(plan)
    return {key: plan[key] for key in ("schema_version", "campaign_id", "status", "mode", "simulated", "agent_task", "strategies", "contexts", "assignments", "protocol_sha256")}


def validate_campaign(plan: Mapping[str, Any]) -> None:
    digest = plan.get("protocol_sha256")
    body = {key: value for key, value in plan.items() if key != "protocol_sha256"}
    if not isinstance(digest, str) or digest != _digest(body):
        raise CampaignError("campaign protocol hash does not match")
    if plan.get("mode") != "VISION_ONLY" or plan.get("simulated") is not False:
        raise CampaignError("campaign must declare real VISION_ONLY intent; synthetic data cannot be promoted")
    if plan.get("evaluation_blinding", {}).get("answer_key_in_agent_manifest") is not False:
        raise CampaignError("evaluation key must remain outside agent manifest")
    rows = plan.get("assignments")
    if not isinstance(rows, list) or not rows:
        raise CampaignError("campaign requires assignments")
    for row in rows:
        if row.get("strategy") not in STRATEGIES or row.get("frame_budget") != plan.get("frames_per_branch") or row.get("snapshot_independent_required") is not True:
            raise CampaignError("assignment is not budget matched or branch isolated")


def evaluate_campaign(plan: Mapping[str, Any], results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarize verified manifest completeness only; does not decide game-mechanic truth."""
    validate_campaign(plan)
    expected = {row["assignment_id"]: row for row in plan["assignments"]}
    seen: set[str] = set()
    accepted = []
    rejected = []
    for row in results:
        assignment_id = row.get("assignment_id")
        assignment = expected.get(assignment_id)
        if assignment is None or assignment_id in seen:
            rejected.append({"assignment_id": assignment_id, "reason": "unknown_or_duplicate_assignment"})
            continue
        seen.add(assignment_id)
        frame_count = row.get("frames_consumed")
        commands = row.get("commands_sent")
        steps = row.get("effective_steps")
        effective_steps_provenance = row.get("effective_steps_provenance")
        refs = row.get("evidence_refs")
        effective_steps_valid = (
            steps is None and effective_steps_provenance == "unknown"
        ) or (
            isinstance(steps, int) and not isinstance(steps, bool) and steps >= 0
            and effective_steps_provenance in {"agent_observation", "human_review"}
        )
        valid = (
            row.get("simulated") is False and row.get("mode") == "VISION_ONLY"
            and row.get("closed") is True and row.get("branch_id") == assignment["branch_id"]
            and row.get("protocol_sha256") == plan["protocol_sha256"]
            and isinstance(refs, list) and bool(refs) and all(isinstance(ref, str) and ref.strip() for ref in refs)
            and isinstance(frame_count, int) and not isinstance(frame_count, bool) and frame_count == assignment["frame_budget"]
            and isinstance(commands, int) and commands >= 0 and not isinstance(commands, bool)
            and effective_steps_valid
        )
        if valid:
            accepted.append({"assignment_id": assignment_id, "strategy": assignment["strategy"], "context_id": assignment["context_id"],
                             "frames_consumed": frame_count, "commands_sent": commands,
                             "effective_steps": steps,
                             "effective_steps_provenance": effective_steps_provenance,
                             "evidence_refs": refs})
        else:
            rejected.append({"assignment_id": assignment_id, "reason": "missing_or_inconsistent_real_evidence"})
    by_strategy = {strategy: sum(item["strategy"] == strategy for item in accepted) for strategy in STRATEGIES}
    return {"schema_version": "pg21-v1", "campaign_id": plan["campaign_id"], "protocol_sha256": plan["protocol_sha256"],
            "status": "blocked" if not accepted else "incomplete" if len(accepted) < len(expected) else "manifest_complete_review_required",
            "simulated": False, "accepted_assignments": len(accepted), "expected_assignments": len(expected),
            "accepted_by_strategy": by_strategy, "assignments": accepted, "rejected": rejected,
            "mechanic_conclusion": None, "limitations": ["manifest validation is not blinded oracle evaluation", "event absence is not evidence of mechanic absence", "accepted evidence refs still require independent review"]}
