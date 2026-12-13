"""PG-25 discrete dynamics model with predicted-only output lineage."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")
_FORBIDDEN = {"oracle", "hidden_state", "exact_hp", "reference_answer", "privileged_state"}
_ALLOWED_TRANSITION_FIELDS = {"record_id", "episode_id", "variant_id", "action_id", "context_id", "state_id", "next_state_id", "mode", "split", "simulated", "provenance", "evidence_status", "evidence_refs"}


class WorldModelError(ValueError):
    """World-model data violates provenance, split, or prediction contracts."""


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def _validate_transition(row: Mapping[str, Any], *, split: str, synthetic_test_mode: bool) -> None:
    if not isinstance(row, Mapping):
        raise WorldModelError("each transition must be an object")
    if _FORBIDDEN.intersection(row):
        raise WorldModelError("privileged/oracle values are forbidden in agent transition records")
    if set(row) - _ALLOWED_TRANSITION_FIELDS:
        raise WorldModelError("unrecognized transition fields are rejected to prevent metadata leakage")
    for name in ("record_id", "episode_id", "variant_id", "action_id", "context_id", "state_id", "next_state_id"):
        if not isinstance(row.get(name), str) or not _ID.fullmatch(row[name]):
            raise WorldModelError(f"{name} must be a safe opaque ID")
    refs = row.get("evidence_refs")
    if not isinstance(refs, list) or not refs or any(not isinstance(ref, str) or not _ID.fullmatch(ref) for ref in refs):
        raise WorldModelError("transition evidence_refs must be non-empty opaque IDs")
    if row.get("mode") != "VISION_ONLY" or row.get("split") != split:
        raise WorldModelError(f"transition must be VISION_ONLY and belong to the {split} split")
    if synthetic_test_mode:
        if row.get("simulated") is not True or row.get("provenance") != "test_fixture" or row.get("evidence_status") != "synthetic":
            raise WorldModelError("synthetic test mode requires simulated test_fixture transitions")
    elif row.get("simulated") is not False or row.get("provenance") not in {"visual_observation", "human_annotation"} or row.get("evidence_status") != "observed":
        raise WorldModelError("only real, reviewed VISION_ONLY observed transitions are eligible")


def fit_transition_model(*, model_id: str, training_rows: Sequence[Mapping[str, Any]],
                         heldout_episode_ids: Sequence[str], heldout_variant_ids: Sequence[str],
                         synthetic_test_mode: bool = False, laplace_alpha: float = 0.5) -> dict[str, Any]:
    """Fit conditional next-state counts on train rows; no pixels, torch, or game execution."""
    if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
        raise WorldModelError("model_id must be a safe opaque ID")
    if not isinstance(synthetic_test_mode, bool):
        raise WorldModelError("synthetic_test_mode must be explicit")
    if isinstance(laplace_alpha, bool) or not isinstance(laplace_alpha, (int, float)) or not math.isfinite(laplace_alpha) or laplace_alpha <= 0:
        raise WorldModelError("laplace_alpha must be finite and positive")
    if not isinstance(training_rows, Sequence) or not training_rows:
        raise WorldModelError("training_rows must be a non-empty sequence")
    for group, name in ((heldout_episode_ids, "heldout_episode_ids"), (heldout_variant_ids, "heldout_variant_ids")):
        if not isinstance(group, Sequence) or isinstance(group, (str, bytes)) or not group or any(not isinstance(item, str) or not _ID.fullmatch(item) for item in group) or len(set(group)) != len(group):
            raise WorldModelError(f"{name} must be a non-empty list of unique safe IDs")
    heldout_episodes, heldout_variants = set(heldout_episode_ids), set(heldout_variant_ids)
    if not heldout_episodes or not heldout_variants:
        raise WorldModelError("episode and variant holdout IDs must both be explicit")
    seen_records = set()
    train_episodes, train_variants = set(), set()
    counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    neighbors = []
    for row in training_rows:
        _validate_transition(row, split="train", synthetic_test_mode=synthetic_test_mode)
        if row["record_id"] in seen_records:
            raise WorldModelError("duplicate training record_id")
        seen_records.add(row["record_id"])
        if row["episode_id"] in heldout_episodes or row["variant_id"] in heldout_variants:
            raise WorldModelError("train and holdout episodes/variants must be disjoint")
        train_episodes.add(row["episode_id"])
        train_variants.add(row["variant_id"])
        counts[(row["action_id"], row["context_id"])][row["next_state_id"]] += 1
        neighbors.append({key: row[key] for key in ("state_id", "action_id", "context_id", "next_state_id")})
    model = {"schema_version": "pg25-v1", "model_id": model_id, "status": "fit_contract",
             "mode": "VISION_ONLY", "simulated": synthetic_test_mode,
             "provenance": "synthetic_test_fixture" if synthetic_test_mode else "observed_transition_records",
             "method": "discrete action-context next-state counts with Laplace smoothing",
             "laplace_alpha": float(laplace_alpha), "counts": {f"{a}|{c}": dict(sorted(counts[(a, c)].items())) for a, c in sorted(counts)},
             "nearest_neighbor_rows": neighbors, "classes": sorted({r["next_state_id"] for r in training_rows}),
             "training_record_ids": sorted(seen_records), "training_episode_ids": sorted(train_episodes),
             "training_variant_ids": sorted(train_variants), "heldout_episode_ids": sorted(heldout_episodes),
             "heldout_variant_ids": sorted(heldout_variants), "training_evidence_refs": sorted({ref for row in training_rows for ref in row["evidence_refs"]}),
             "prediction_label": "predicted", "writes_observed_namespace": False}
    model["model_sha256"] = hashlib.sha256(_canonical(model)).hexdigest()
    return model


def predict_next(model: Mapping[str, Any], *, state_id: str, action_id: str, context_id: str,
                 method: str = "conditional") -> dict[str, Any]:
    """Return a prediction artifact, never an observation or evidence event."""
    if method not in {"conditional", "persistence", "nearest_neighbor"}:
        raise WorldModelError("method must be conditional, persistence, or nearest_neighbor")
    body = {key: value for key, value in model.items() if key != "model_sha256"}
    if hashlib.sha256(_canonical(body)).hexdigest() != model.get("model_sha256"):
        raise WorldModelError("model hash does not match")
    for value, name in ((state_id, "state_id"), (action_id, "action_id"), (context_id, "context_id")):
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise WorldModelError(f"{name} must be a safe opaque ID")
    distribution: dict[str, float] = {}
    selected_method = method
    if method == "persistence":
        distribution = {state_id: 1.0}
    elif method == "conditional":
        counts = model["counts"].get(f"{action_id}|{context_id}", {})
        classes = sorted(set(model["classes"]) | set(counts))
        total = sum(counts.values()) + model["laplace_alpha"] * len(classes)
        if counts and total:
            distribution = {key: (counts.get(key, 0) + model["laplace_alpha"]) / total for key in classes}
    else:
        rows = model.get("nearest_neighbor_rows", [])
        if rows:
            distances = [sum(row[key] != target for key, target in (("state_id", state_id), ("action_id", action_id), ("context_id", context_id))) for row in rows]
            minimum = min(distances)
            outcomes = Counter(row["next_state_id"] for row, distance in zip(rows, distances, strict=True) if distance == minimum)
            total = sum(outcomes.values())
            distribution = {key: value / total for key, value in sorted(outcomes.items())}
    predicted = min(distribution, key=lambda key: (-distribution[key], key)) if distribution else None
    return {"schema_version": "pg25-v1", "prediction_id": "pred-" + hashlib.sha256(_canonical({"model": model["model_sha256"], "state": state_id, "action": action_id, "context": context_id, "method": selected_method})).hexdigest()[:24],
            "model_id": model["model_id"], "model_sha256": model["model_sha256"], "input": {"state_id": state_id, "action_id": action_id, "context_id": context_id},
            "method": selected_method, "predicted_next_state_id": predicted, "distribution": distribution,
            "status": "predicted" if predicted else "unknown", "evidence_status": "predicted", "simulated": model["simulated"],
            "recorded_as_observation": False, "writes_observed_namespace": False}


def evaluate_holdout(model: Mapping[str, Any], test_rows: Sequence[Mapping[str, Any]], *, synthetic_test_mode: bool = False) -> dict[str, Any]:
    if not isinstance(test_rows, Sequence) or not test_rows:
        raise WorldModelError("test_rows must be a non-empty holdout sequence")
    if model.get("simulated") is not synthetic_test_mode:
        raise WorldModelError("train/evaluation simulation provenance must match")
    seen = set()
    predictions: dict[str, list[dict[str, Any]]] = {name: [] for name in ("conditional", "persistence", "nearest_neighbor")}
    for row in test_rows:
        _validate_transition(row, split="test", synthetic_test_mode=synthetic_test_mode)
        if row["record_id"] in seen:
            raise WorldModelError("duplicate holdout record_id")
        seen.add(row["record_id"])
        if row["episode_id"] in model["training_episode_ids"] or row["variant_id"] in model["training_variant_ids"]:
            raise WorldModelError("holdout episodes and variants must be disjoint from train")
        if row["episode_id"] not in model["heldout_episode_ids"] or row["variant_id"] not in model["heldout_variant_ids"]:
            raise WorldModelError("test row is outside preregistered episode/variant holdout")
        for method, method_pairs in predictions.items():
            method_pairs.append({"prediction": predict_next(model, state_id=row["state_id"], action_id=row["action_id"], context_id=row["context_id"], method=method), "actual": row["next_state_id"]})
    metrics = {}
    for method, pairs in predictions.items():
        known = [pair for pair in pairs if pair["prediction"]["predicted_next_state_id"] is not None]
        correct = sum(pair["prediction"]["predicted_next_state_id"] == pair["actual"] for pair in pairs)
        brier_values = []
        for pair in known:
            distribution = pair["prediction"]["distribution"]
            classes = set(model["classes"]) | set(distribution) | {pair["actual"]}
            brier_values.append(sum((distribution.get(label, 0.0) - (1.0 if label == pair["actual"] else 0.0)) ** 2 for label in classes))
        metrics[method] = {"top1_accuracy": correct / len(pairs), "brier_score": sum(brier_values) / len(brier_values) if brier_values else None,
                           "brier_n": len(brier_values), "unknown_rate": (len(pairs) - len(known)) / len(pairs), "n": len(pairs)}
    return {"schema_version": "pg25-v1", "model_id": model["model_id"], "model_sha256": model["model_sha256"],
            "split": "test", "status": "synthetic_contract_evaluation" if synthetic_test_mode else "holdout_scored_review_required",
            "simulated": synthetic_test_mode, "metrics": metrics, "n_test_records": len(test_rows),
            "predictions": {method: [{"record_id": pair["prediction"]["prediction_id"], "predicted": pair["prediction"]["predicted_next_state_id"], "actual": pair["actual"], "evidence_status": "predicted"} for pair in pairs] for method, pairs in predictions.items()},
            "causal_claim": False, "writes_observed_namespace": False,
            "limitations": ["categorical event transitions only; no pixel or latent neural model", "one-step evaluation only", "caller split/provenance claims require independent review", "predictive association is not an intervention effect"]}
