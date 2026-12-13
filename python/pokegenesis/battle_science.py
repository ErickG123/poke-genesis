"""Fail-closed PG-22 battle intervention plans and descriptive evidence reports."""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")
_OBSERVATIONS = {"damage_change_observed", "no_visual_change", "miss_text_observed", "status_text_observed", "critical_text_observed", "unknown"}


class BattleScienceError(ValueError):
    """Battle study input is invalid, privileged, or not auditable."""


def _hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _validate_plan(plan: Mapping[str, Any]) -> None:
    if not isinstance(plan, Mapping):
        raise BattleScienceError("battle plan must be an object")
    digest = plan.get("protocol_sha256")
    body = {key: value for key, value in plan.items() if key != "protocol_sha256"}
    if not isinstance(digest, str) or digest != _hash(body):
        raise BattleScienceError("battle protocol hash does not match")
    if plan.get("mode") != "VISION_ONLY" or plan.get("simulated") is not False:
        raise BattleScienceError("real battle intent must explicitly use VISION_ONLY and simulated=false")
    if not isinstance(plan.get("trials"), list) or not plan["trials"]:
        raise BattleScienceError("battle plan must contain preregistered trials")


def build_battle_plan(*, plan_id: str, contexts: Sequence[str], visible_options: Mapping[str, Sequence[str]],
                      trials_per_option: int, frame_budget: int, seed: int) -> dict[str, Any]:
    """Preregister opaque, already-visible options; this does not identify moves or type relations."""
    if not isinstance(plan_id, str) or not _ID.fullmatch(plan_id):
        raise BattleScienceError("plan_id must be a safe identifier")
    if not contexts or any(not isinstance(x, str) or not _ID.fullmatch(x) for x in contexts) or len(set(contexts)) != len(contexts):
        raise BattleScienceError("contexts must be unique opaque IDs")
    if set(visible_options) != set(contexts):
        raise BattleScienceError("visible_options must match declared contexts")
    for name, value in (("trials_per_option", trials_per_option), ("frame_budget", frame_budget)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise BattleScienceError(f"{name} must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise BattleScienceError("seed must be explicit integer")
    normalized: dict[str, list[str]] = {}
    for context in contexts:
        options = visible_options[context]
        if not isinstance(options, Sequence) or len(options) < 2 or any(not isinstance(x, str) or not re.fullmatch(r"opt-[A-Za-z0-9._-]{1,80}", x) for x in options):
            raise BattleScienceError("each context requires at least two opaque opt- IDs already visible to the agent")
        if len(set(options)) != len(options):
            raise BattleScienceError("option IDs must be unique within context")
        normalized[context] = sorted(options)
    rng = random.Random(seed)
    trials = []
    for context in sorted(contexts):
        for replicate in range(1, trials_per_option + 1):
            order = normalized[context].copy()
            rng.shuffle(order)
            for order_index, option in enumerate(order, 1):
                trial_id = f"{plan_id}:{context}:{replicate}:{option}"
                trials.append({"trial_id": trial_id, "context_id": context, "replicate": replicate,
                               "visible_option_id": option, "journey_required": True,
                               "rewind_allowed": False, "frame_budget": frame_budget,
                               "assignment_order": order_index,
                               "independent_run_required": True})
    body = {"schema_version": "pg22-v1", "plan_id": plan_id, "status": "preregistered",
            "mode": "VISION_ONLY", "simulated": False, "contexts": sorted(contexts),
            "visible_options": normalized, "trials_per_option": trials_per_option,
            "frame_budget": frame_budget, "trials": trials,
            "seed_sha256": hashlib.sha256(str(seed).encode()).hexdigest(),
            "outcome_contract": sorted(_OBSERVATIONS), "oracle_used_during_run": False,
            "holdout_required": True, "holdout_contexts": [],
            "claim_policy": "descriptive associations only; no type, species, exact HP, or causal claim from visual co-occurrence"}
    body["protocol_sha256"] = _hash(body)
    return body


def validate_trial(plan: Mapping[str, Any], record: Mapping[str, Any], *, synthetic_test_mode: bool = False) -> dict[str, Any]:
    _validate_plan(plan)
    if not isinstance(synthetic_test_mode, bool):
        raise BattleScienceError("synthetic_test_mode must be an explicit boolean")
    forbidden = {"oracle", "oracle_hp", "exact_hp", "type_effectiveness", "hidden_state"}
    if forbidden.intersection(record):
        raise BattleScienceError("privileged or exact battle fields are forbidden in agent-visible records")
    trial = next((item for item in plan["trials"] if item["trial_id"] == record.get("trial_id")), None)
    if trial is None:
        raise BattleScienceError("record trial_id is not preregistered")
    ratio = record.get("hp_bar_ratio")
    if ratio is not None and (isinstance(ratio, bool) or not isinstance(ratio, (int, float)) or not 0 <= ratio <= 1):
        raise BattleScienceError("hp_bar_ratio is a visual ratio only in [0, 1] or null")
    initial_ratio = record.get("initial_hp_bar_ratio")
    if initial_ratio is not None and (isinstance(initial_ratio, bool) or not isinstance(initial_ratio, (int, float)) or not 0 <= initial_ratio <= 1):
        raise BattleScienceError("initial_hp_bar_ratio is a visual ratio only in [0, 1] or null")
    level = record.get("visible_level")
    if level is not None and (isinstance(level, bool) or not isinstance(level, int) or level < 1 or level > 100):
        raise BattleScienceError("visible_level must be a visible integer in [1, 100] or null")
    turn = record.get("turn_index")
    observed_text = record.get("observed_text")
    visible_status = record.get("visible_status")
    if isinstance(turn, bool) or not isinstance(turn, int) or turn < 1:
        raise BattleScienceError("turn_index must be an integer >= 1")
    if observed_text is not None and (not isinstance(observed_text, str) or len(observed_text) > 500):
        raise BattleScienceError("observed_text must be literal text up to 500 characters or null")
    if visible_status is not None and (not isinstance(visible_status, str) or len(visible_status) > 100):
        raise BattleScienceError("visible_status must be literal text up to 100 characters or null")
    adversary = record.get("adversary_observed_id")
    if not isinstance(adversary, str) or not _ID.fullmatch(adversary):
        raise BattleScienceError("adversary_observed_id must be an opaque ID or unknown")
    refs = record.get("evidence_refs")
    provenance = record.get("provenance")
    provenance_ok = ((record.get("simulated") is True and provenance == "test_fixture") if synthetic_test_mode
                    else (record.get("simulated") is False and provenance in {"visual_observation", "human_review"}))
    valid = (provenance_ok and record.get("mode") == "VISION_ONLY"
             and record.get("closed") is True and record.get("run_id") and _ID.fullmatch(str(record.get("run_id")))
             and record.get("visible_option_id") == trial["visible_option_id"]
             and record.get("context_id") == trial["context_id"]
             and record.get("frames_consumed") == trial["frame_budget"]
             and isinstance(refs, list) and bool(refs) and all(isinstance(x, str) and x.strip() for x in refs)
             and record.get("observation") in _OBSERVATIONS)
    if not valid:
        raise BattleScienceError("trial record lacks matched budget, closure, visual outcome, or evidence refs")
    if record.get("visible_option_id") not in plan["visible_options"][record["context_id"]]:
        raise BattleScienceError("option was not declared visible in this context")
    return {"trial_id": trial["trial_id"], "run_id": record["run_id"], "context_id": trial["context_id"],
            "visible_option_id": trial["visible_option_id"], "observation": record["observation"],
            "initial_hp_bar_ratio": initial_ratio, "hp_bar_ratio": ratio, "visible_level": level,
            "turn_index": turn, "adversary_observed_id": adversary,
            "visible_status": visible_status, "observed_text": observed_text,
            "evidence_refs": refs, "frames_consumed": record["frames_consumed"],
            "simulated": synthetic_test_mode, "mode": "VISION_ONLY"}


def agent_battle_view(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Emit only task and assigned visible option; omit outcome categories and review policy."""
    _validate_plan(plan)
    digest = plan["protocol_sha256"]
    return {"schema_version": "pg22-v1", "plan_id": plan["plan_id"], "status": plan["status"],
            "mode": plan["mode"], "simulated": plan["simulated"],
            "task": "In this JOURNEY battle, choose the assigned visible option, record what is visibly observed, uncertainty, and frame evidence. Do not rewind or consult external battle data.",
            "trials": [{key: row[key] for key in ("trial_id", "context_id", "visible_option_id", "frame_budget", "journey_required", "rewind_allowed")} for row in plan["trials"]],
            "protocol_sha256": digest}


def summarize_battle_trials(plan: Mapping[str, Any], records: Sequence[Mapping[str, Any]], *, synthetic_test_mode: bool = False) -> dict[str, Any]:
    """Return descriptive counts; never promotes an effectiveness rule or HP units."""
    _validate_plan(plan)
    if not isinstance(synthetic_test_mode, bool):
        raise BattleScienceError("synthetic_test_mode must be an explicit boolean")
    accepted = []
    rejected = []
    seen: set[str] = set()
    for record in records:
        trial_id = record.get("trial_id")
        if trial_id in seen:
            rejected.append({"trial_id": trial_id, "reason": "duplicate_trial"})
            continue
        seen.add(trial_id)
        try:
            accepted.append(validate_trial(plan, record, synthetic_test_mode=synthetic_test_mode))
        except (BattleScienceError, TypeError, KeyError) as error:
            rejected.append({"trial_id": trial_id, "reason": str(error)})
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    run_sets: dict[str, set[str]] = defaultdict(set)
    for item in accepted:
        counts[item["visible_option_id"]][item["observation"]] += 1
        run_sets[item["visible_option_id"]].add(item["run_id"])
    options = sorted({option for group in plan.get("visible_options", {}).values() for option in group})
    by_option = {option: {"observations": dict(sorted(counts[option].items())),
                          "independent_runs": len(run_sets[option]),
                          "replication_ready": len(run_sets[option]) >= 2} for option in options}
    complete = len(accepted) == len(plan.get("trials", [])) and not rejected
    return {"schema_version": "pg22-v1", "plan_id": plan.get("plan_id"), "protocol_sha256": plan.get("protocol_sha256"),
            "status": "blocked" if not accepted else "incomplete" if not complete else "descriptive_review_required",
            "simulated": synthetic_test_mode, "accepted_trials": len(accepted), "expected_trials": len(plan.get("trials", [])),
            "by_visible_option": by_option, "accepted": accepted, "rejected": rejected,
            "effectiveness_relation": None, "causal_claim": False, "exact_hp": None,
            "limitations": ["counts describe only reviewed event labels supplied by the caller", "visual HP is a ratio and may be unknown", "no oracle evaluator or type table was queried", "independent post-run review is required"]}
