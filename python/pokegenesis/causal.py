"""Fail-closed hypothesis, preregistration and evidence analysis contracts (PG-19)."""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from statistics import NormalDist
from typing import Any

from .event_contracts import ContractError, validate_event

PG19_SCHEMA_VERSION = "pg19-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_FORBIDDEN_PROVENANCE = {"oracle", "reference_atlas", "privileged", "debug_memory"}


class CausalError(ValueError):
    """A hypothesis or protocol violates the PG-19 scientific contract."""


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise CausalError(f"{name} must be a safe opaque identifier")
    return value


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise CausalError(f"{name} must be non-empty text of at most 500 characters")
    return value.strip()


def _positive_int(value: Any, name: str, maximum: int = 1_000_000) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise CausalError(f"{name} must be an integer in [1, {maximum}]")
    return value


def _canonical_hash(value: Mapping[str, Any]) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def propose_hypothesis(
    *,
    context: str,
    intervention: str,
    outcome: str,
    evidence_refs: Sequence[str],
    source_event_ids: Sequence[str],
    alternative: str | None = None,
    hypothesis_id: str | None = None,
    status: str = "proposed",
    simulated: bool = False,
    association_summary: Mapping[str, Any] | None = None,
    predicted_direction: str = "difference_unknown",
) -> dict[str, Any]:
    """Create a falsifiable, association-derived hypothesis; never a causal conclusion."""
    if status != "proposed":
        raise CausalError("new hypotheses must start proposed")
    if not isinstance(simulated, bool):
        raise CausalError("simulated must be an explicit boolean")
    if predicted_direction not in {"increase", "decrease", "difference_unknown"}:
        raise CausalError("predicted_direction must be increase, decrease, or difference_unknown")
    refs = sorted({_identifier(item, "evidence_ref") for item in evidence_refs})
    event_ids = sorted({_identifier(item, "source_event_id") for item in source_event_ids})
    if not refs or not event_ids:
        raise CausalError("at least one evidence ref and source event ID are required")
    body = {
        "schema_version": PG19_SCHEMA_VERSION,
        "context": _text(context, "context"),
        "antecedent": "intervention is assigned under the declared context",
        "intervention": _text(intervention, "intervention"),
        "outcome": _text(outcome, "outcome"),
        "predicted_direction": predicted_direction,
        "alternative": _text(alternative, "alternative") if alternative else "no practically relevant difference",
        "null_hypothesis": "treatment-control outcome-rate difference is zero",
        "status": "proposed",
        "evidence_kind": "association_candidate",
        "evidence_refs": refs,
        "source_event_ids": event_ids,
        "causal_claim": False,
        "simulated": simulated,
        "association_summary": dict(association_summary or {}),
    }
    body["hypothesis_id"] = _identifier(hypothesis_id, "hypothesis_id") if hypothesis_id else f"hyp-{_canonical_hash(body)[:24]}"
    return body


def propose_candidates(
    events: Iterable[Mapping[str, Any]], *, minimum_episodes: int = 2,
    synthetic_test_mode: bool = False,
) -> list[dict[str, Any]]:
    """Find recurring action/outcome co-occurrences from eligible real observations.

    The output is explicitly associative and `proposed`; it is not evidence of causality.
    Events must use PG-19's payload role/value/context_id and mark simulated=false.
    """
    _positive_int(minimum_episodes, "minimum_episodes", 10_000)
    if not isinstance(synthetic_test_mode, bool):
        raise CausalError("synthetic_test_mode must be an explicit boolean")
    trials: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(lambda: {"action": set(), "outcome": set()})
    sources: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)
    refs: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)
    for raw in events:
        try:
            event = validate_event(raw)
        except ContractError as error:
            raise CausalError(f"invalid source event: {error}") from error
        provenance = event["provenance"]
        payload = event["payload"]
        if provenance.get("mode") != "VISION_ONLY":
            raise CausalError("only VISION_ONLY source events are eligible")
        kind = str(provenance.get("kind", "")).lower()
        if kind in _FORBIDDEN_PROVENANCE or provenance.get("privileged") is True:
            raise CausalError("privileged/reference/oracle provenance is forbidden")
        if synthetic_test_mode:
            if payload.get("simulated") is not True or kind != "test_fixture" or payload.get("evidence_status") != "synthetic":
                raise CausalError("synthetic test mode requires explicitly marked test_fixture events")
        else:
            if payload.get("simulated") is not False:
                raise CausalError("synthetic or unspecified events cannot seed gameplay hypotheses")
            if kind not in {"visual_observation", "human_annotation", "experiment_record"}:
                raise CausalError("source provenance must be observed, human annotated, or experiment recorded")
            if payload.get("evidence_status") != "observed":
                raise CausalError("only explicitly observed action/outcome events are eligible")
        role = payload.get("pg19_role")
        if role not in {"action", "outcome"}:
            continue
        episode_id = event.get("episode_id")
        run_id = event.get("run_id")
        context = payload.get("context_id")
        value = payload.get("value")
        if not all(isinstance(item, str) and item for item in (episode_id, run_id, context, value)):
            raise CausalError("eligible action/outcome events need run, episode, context_id, and value")
        key = (run_id, episode_id, context)
        trials[key][role].add(value)
        sources[(run_id, episode_id, context, role)].add(event["event_id"])
        refs[(run_id, episode_id, context, role)].add(
            payload.get("evidence_ref") if isinstance(payload.get("evidence_ref"), str) else event.get("frame_id") or event["event_id"]
        )

    observations: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"episodes": set(), "event_ids": set(), "evidence_refs": set(), "contexts": set()}
    )
    for (run_id, episode_id, context), roles in trials.items():
        for action in roles["action"]:
            for outcome in roles["outcome"]:
                row = observations[(action, outcome)]
                row["episodes"].add((run_id, episode_id))
                row["contexts"].add(context)
                row["event_ids"].update(sources[(run_id, episode_id, context, "action")])
                row["event_ids"].update(sources[(run_id, episode_id, context, "outcome")])
                row["evidence_refs"].update(refs[(run_id, episode_id, context, "action")])
                row["evidence_refs"].update(refs[(run_id, episode_id, context, "outcome")])
    candidates: list[dict[str, Any]] = []
    for (action, outcome), row in sorted(observations.items()):
        if len(row["episodes"]) < minimum_episodes:
            continue
        contexts = row["contexts"]
        control_episodes = [
            (run_id, episode_id, context, roles)
            for (run_id, episode_id, context), roles in trials.items()
            if context in contexts and action not in roles["action"] and outcome in roles["outcome"]
        ]
        control_refs = {
            evidence_ref
            for run_id, episode_id, context, _ in control_episodes
            for evidence_ref in refs[(run_id, episode_id, context, "outcome")]
        }
        control_event_ids = {
            event_id
            for run_id, episode_id, context, _ in control_episodes
            for event_id in sources[(run_id, episode_id, context, "outcome")]
        }
        evidence_refs = sorted(row["evidence_refs"] | control_refs)
        card = propose_hypothesis(
            context=";".join(sorted(row["contexts"])), intervention=action, outcome=outcome,
            evidence_refs=evidence_refs, source_event_ids=sorted(row["event_ids"] | control_event_ids),
            alternative="rate may differ in either direction; observed co-occurrence alone is non-causal",
            simulated=synthetic_test_mode,
            association_summary={
                "joint_episodes": len(row["episodes"]),
                "outcome_without_intervention_episodes": len(control_episodes),
                "surprise_estimate": None,
                "surprise_reason": "no validated base-rate model is available",
            },
        )
        candidates.append(card)
    return candidates


def rank_candidates(candidates: Sequence[Mapping[str, Any]], criteria: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Deterministic lexicographic ranking; fields are heuristics, not probabilities."""
    ranked: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    for candidate in candidates:
        hypothesis_id = _identifier(candidate.get("hypothesis_id"), "hypothesis_id")
        item = criteria.get(hypothesis_id, {})
        uncertainty = item.get("uncertainty")
        novelty = item.get("novelty")
        feasibility = item.get("feasibility")
        cost = item.get("estimated_cost")
        information = item.get("expected_information_gain_bits")
        for name, value in (("uncertainty", uncertainty), ("novelty", novelty), ("feasibility", feasibility)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise CausalError(f"{name} must be an explicit heuristic in [0, 1]")
        if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost <= 0:
            raise CausalError("estimated_cost must be a finite positive caller estimate")
        if information is not None and (isinstance(information, bool) or not isinstance(information, (int, float)) or information < 0 or not math.isfinite(information)):
            raise CausalError("expected_information_gain_bits must be non-negative, finite, or null")
        # Unknown expected information sorts after explicitly estimated values.
        key = (information is None, -(information or 0), -feasibility, -uncertainty, -novelty, cost, hypothesis_id)
        ranked.append((key, {
            **dict(candidate),
            "ranking": {"expected_information_gain_bits": information, "uncertainty": uncertainty,
                        "novelty": novelty, "feasibility": feasibility, "estimated_cost": cost,
                        "method": "caller-supplied lexicographic heuristics; not calibrated probabilities"},
        }))
    return [row for _, row in sorted(ranked, key=lambda pair: pair[0])]


def create_experiment_plan(
    hypothesis: Mapping[str, Any], *, control: str, confounders: Sequence[str],
    sample_size_per_arm: int, independent_replicates: int, max_steps: int,
    max_wall_seconds: float, assignment_seed: int, alpha: float = 0.05,
    minimum_effect: float = 0.1, maximum_missing_fraction: float = 0.1,
    comparison_family_size: int = 1,
) -> dict[str, Any]:
    """Pre-register a balanced randomized experiment. This function does not run it."""
    if not isinstance(hypothesis, Mapping):
        raise CausalError("hypothesis must be an object")
    if hypothesis.get("status") != "proposed" or hypothesis.get("causal_claim") is not False:
        raise CausalError("only a proposed, non-causal hypothesis can be planned")
    hypothesis_id = _identifier(hypothesis.get("hypothesis_id"), "hypothesis_id")
    simulated = hypothesis.get("simulated")
    if not isinstance(simulated, bool):
        raise CausalError("hypothesis.simulated must be an explicit boolean")
    direction = hypothesis.get("predicted_direction", "difference_unknown")
    if direction not in {"increase", "decrease", "difference_unknown"}:
        raise CausalError("hypothesis predicted_direction is unsupported")
    _positive_int(sample_size_per_arm, "sample_size_per_arm")
    _positive_int(independent_replicates, "independent_replicates")
    if sample_size_per_arm % independent_replicates != 0:
        raise CausalError("sample_size_per_arm must divide evenly across independent replicates")
    _positive_int(max_steps, "max_steps")
    _positive_int(comparison_family_size, "comparison_family_size")
    if isinstance(assignment_seed, bool) or not isinstance(assignment_seed, int):
        raise CausalError("assignment_seed must be an integer")
    if not isinstance(max_wall_seconds, (int, float)) or isinstance(max_wall_seconds, bool) or not math.isfinite(max_wall_seconds) or max_wall_seconds <= 0:
        raise CausalError("max_wall_seconds must be finite and positive")
    thresholds = (alpha, minimum_effect, maximum_missing_fraction)
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
           for value in thresholds):
        raise CausalError("analysis thresholds must be finite numbers, not booleans")
    if not 0 < alpha < 1 or not 0 <= minimum_effect < 1 or not 0 <= maximum_missing_fraction < 1:
        raise CausalError("alpha/effect/missingness thresholds are outside valid ranges")
    context = _text(hypothesis.get("context"), "hypothesis.context")
    intervention = _text(hypothesis.get("intervention"), "hypothesis.intervention")
    outcome = _text(hypothesis.get("outcome"), "hypothesis.outcome")
    control = _text(control, "control")
    confounder_list = sorted({_text(x, "confounder") for x in confounders})
    assignments: list[str] = []
    assignments_by_replicate: list[dict[str, Any]] = []
    per_replicate_arm = sample_size_per_arm // independent_replicates
    rng = random.Random(assignment_seed)
    for replicate in range(independent_replicates):
        block = ["treatment"] * per_replicate_arm + ["control"] * per_replicate_arm
        rng.shuffle(block)
        assignments.extend(block)
        assignments_by_replicate.append({"replicate": replicate + 1, "assignment_order": block})
    seed_digest = hashlib.sha256(str(assignment_seed).encode("ascii")).hexdigest()
    body: dict[str, Any] = {
        "schema_version": PG19_SCHEMA_VERSION,
        "experiment_id": "exp-" + hashlib.sha256((hypothesis_id + seed_digest).encode()).hexdigest()[:24],
        "hypothesis_id": hypothesis_id,
        "status": "planned",
        "mode": "VISION_ONLY",
        "simulated": simulated,
        "context": context,
        "intervention": intervention,
        "control": control,
        "outcome": outcome,
        "predicted_direction": direction,
        "confounders": confounder_list,
        "randomized": True,
        "assignment_seed_sha256": seed_digest,
        "assignment_order": assignments,
        "assignments_by_replicate": assignments_by_replicate,
        "sample_size_per_arm": sample_size_per_arm,
        "independent_replicates_required": independent_replicates,
        "budget": {"max_steps": max_steps, "max_wall_seconds": float(max_wall_seconds)},
        "analysis": {"alpha": alpha, "minimum_effect": minimum_effect,
                     "maximum_missing_fraction": maximum_missing_fraction,
                     "comparison_family_size": comparison_family_size,
                     "multiple_comparison_adjustment": "bonferroni_confidence_interval" if comparison_family_size > 1 else "none"},
        "stopping_rule": "stop at preregistered sample size, budget exhaustion, safety abort, or missingness threshold; no optional peeking",
        "execution_started": False,
    }
    body["protocol_sha256"] = _canonical_hash(body)
    return body


def _wilson(successes: int, total: int, alpha: float) -> tuple[float, float] | None:
    if total <= 0:
        return None
    z = NormalDist().inv_cdf(1 - alpha / 2)
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


def evaluate_experiment(plan: Mapping[str, Any], results: Mapping[str, Any]) -> dict[str, Any]:
    """Analyze preregistered binary outcomes; unsupported design/data stays inconclusive."""
    if not isinstance(plan, Mapping) or not isinstance(results, Mapping):
        raise CausalError("plan and results must be objects")
    if plan.get("status") != "planned" or plan.get("execution_started") is not False:
        raise CausalError("evaluation requires an immutable planned protocol")
    digest = plan.get("protocol_sha256")
    unhashed = {key: value for key, value in plan.items() if key != "protocol_sha256"}
    if not isinstance(digest, str) or digest != _canonical_hash(unhashed):
        raise CausalError("preregistered protocol hash does not match")
    treatment = results.get("treatment", {})
    control = results.get("control", {})
    def arm(name: str, value: Mapping[str, Any]) -> tuple[int, int, int]:
        if not isinstance(value, Mapping):
            raise CausalError(f"{name} results must be an object")
        success = _positive_int(value.get("successes", 0), f"{name}.successes", 10_000_000) if value.get("successes", 0) else 0
        failure = _positive_int(value.get("failures", 0), f"{name}.failures", 10_000_000) if value.get("failures", 0) else 0
        missing = _positive_int(value.get("missing", 0), f"{name}.missing", 10_000_000) if value.get("missing", 0) else 0
        return success, failure, missing
    ts, tf, tm = arm("treatment", treatment)
    cs, cf, cm = arm("control", control)
    tn, cn = ts + tf, cs + cf
    expected = plan["sample_size_per_arm"]
    missing_fraction = (tm + cm) / max(1, tn + cn + tm + cm)
    alpha = plan["analysis"]["alpha"] / plan["analysis"]["comparison_family_size"]
    ti, ci = _wilson(ts, tn, alpha), _wilson(cs, cn, alpha)
    difference = ts / tn - cs / cn if tn and cn else None
    interval = None
    if ti is not None and ci is not None and difference is not None:
        # Newcombe-Wilson interval for an independent difference of proportions.
        interval = [
            max(-1.0, difference - math.sqrt((ts / tn - ti[0]) ** 2 + (ci[1] - cs / cn) ** 2)),
            min(1.0, difference + math.sqrt((ti[1] - ts / tn) ** 2 + (cs / cn - ci[0]) ** 2)),
        ]
    replication_count = results.get("independent_replicates", 0)
    if isinstance(replication_count, bool) or not isinstance(replication_count, int) or replication_count < 0:
        raise CausalError("independent_replicates must be a non-negative integer")
    simulated = results.get("simulated") is True
    run_ids = results.get("run_ids", [])
    evidence_refs = results.get("evidence_refs", [])
    if not isinstance(run_ids, list) or any(not isinstance(item, str) or not _ID.fullmatch(item) for item in run_ids):
        raise CausalError("run_ids must be a list of safe IDs")
    if not isinstance(evidence_refs, list) or any(not isinstance(item, str) or not _ID.fullmatch(item) for item in evidence_refs):
        raise CausalError("evidence_refs must be a list of safe IDs")
    provenance_ready = (simulated == (plan.get("simulated") is True)) and (simulated or (
        results.get("simulated") is False and results.get("mode") == "VISION_ONLY"
        and len(set(run_ids)) >= plan["independent_replicates_required"] and bool(evidence_refs)
    ))
    design_ready = (plan.get("randomized") is True and results.get("preregistered") is True
                    and results.get("protocol_sha256") == digest
                    and results.get("assignment_adherence") is True
                    and results.get("confounders_controlled") is True
                    and results.get("separate_sessions") is True and provenance_ready)
    data_ready = (tn >= expected and cn >= expected and tn > 0 and cn > 0
                  and missing_fraction <= plan["analysis"]["maximum_missing_fraction"]
                  and replication_count >= plan["independent_replicates_required"])
    effect_minimum = plan["analysis"]["minimum_effect"]
    direction = plan.get("predicted_direction", "difference_unknown")
    if not design_ready or not data_ready or interval is None:
        status = "inconclusive"
    elif direction == "increase" and interval[0] > effect_minimum:
        status = "supported"
    elif direction == "increase" and interval[1] < effect_minimum:
        status = "refuted"
    elif direction == "decrease" and interval[1] < -effect_minimum:
        status = "supported"
    elif direction == "decrease" and interval[0] > -effect_minimum:
        status = "refuted"
    elif direction == "difference_unknown" and (interval[0] > effect_minimum or interval[1] < -effect_minimum):
        status = "supported"
    elif direction == "difference_unknown" and interval[0] > -effect_minimum and interval[1] < effect_minimum:
        status = "refuted"
    else:
        status = "inconclusive"
    return {
        "schema_version": PG19_SCHEMA_VERSION,
        "experiment_id": plan["experiment_id"],
        "hypothesis_id": plan["hypothesis_id"],
        "protocol_sha256": digest,
        "predicted_direction": direction,
        "status": status,
        "simulated": simulated,
        "treatment": {"successes": ts, "failures": tf, "missing": tm, "n_observed": tn,
                      "rate": ts / tn if tn else None, "wilson_interval": list(ti) if ti else None},
        "control": {"successes": cs, "failures": cf, "missing": cm, "n_observed": cn,
                    "rate": cs / cn if cn else None, "wilson_interval": list(ci) if ci else None},
        "risk_difference": difference,
        "newcombe_wilson_interval": interval,
        "familywise_alpha": alpha,
        "missing_fraction": missing_fraction,
        "independent_replicates": replication_count,
        "run_ids": sorted(set(run_ids)),
        "evidence_refs": sorted(set(evidence_refs)),
        "design_ready": design_ready,
        "data_ready": data_ready,
        "limitations": ["synthetic outcomes are software fixtures only" if simulated else "outcome is causal only under declared randomization, measurement, independent runs, evidence refs, and confounder controls",
                        "no p-value or posterior probability is computed"],
    }

