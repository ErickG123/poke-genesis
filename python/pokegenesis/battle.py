"""Evidence-first PG-13 battle trace and observed encyclopedia contracts."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .event_contracts import SCHEMA_VERSION, validate_event
from .ocr import OCRResult, ScreenClassification, ScreenState

BATTLE_PIPELINE_VERSION = "pg13-observed-battle-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_EVENT_TYPES = {
    "battle_started", "battle_ended", "battle_text_observed", "battle_actor_observed",
    "battle_move_observed", "battle_hp_bar_observed", "battle_status_observed",
    "battle_pp_observed", "battle_result_observed", "battle_entity_observed",
    "battle_entity_reviewed", "battle_observation_unknown",
}
_ENTITY_TYPES = {"creature", "move", "item", "status_effect", "interaction"}
_SOURCES = {"ocr", "visual", "manual", "synthetic_fixture", "validated_visual_template",
            "calibrated_visual_segmenter", "human_review"}


@dataclass(frozen=True, slots=True)
class BarEstimate:
    status: str
    fill_ratio: float | None
    confidence: float | None
    method: str
    reason: str


def estimate_bar_fill(pixels: bytes, *, filled_rgb: tuple[int, int, int] | None,
                      empty_rgb: tuple[int, int, int] | None,
                      calibration_refs: tuple[str, str] = (),
                      tolerance: float = 35.0, min_margin: float = 12.0) -> BarEstimate:
    """Estimate horizontal fill from explicit RGB samples; never maps it to HP units.

    This is a generic segmentation primitive, not a FireRed color profile. Pixels
    are RGB8 samples along the bar's interior, ordered left to right.
    """
    if not pixels or len(pixels) % 3:
        raise ValueError("bar pixels must contain one or more RGB8 samples")
    if not 0 < tolerance <= 441.7 or not 0 <= min_margin <= 441.7:
        raise ValueError("bar color thresholds are invalid")
    if (filled_rgb is None or empty_rgb is None or len(calibration_refs) != 2
            or not all(_ID.fullmatch(item) for item in calibration_refs)):
        return BarEstimate("unknown", None, None, "rgb_reference_segmentation", "calibration_missing")
    if any(len(color) != 3 or any(isinstance(c, bool) or not isinstance(c, int) or not 0 <= c <= 255
                                  for c in color) for color in (filled_rgb, empty_rgb)):
        raise ValueError("calibration colors must be RGB8 triples")
    if filled_rgb == empty_rgb:
        return BarEstimate("unknown", None, None, "rgb_reference_segmentation", "calibration_colors_equal")
    samples = [tuple(pixels[index:index + 3]) for index in range(0, len(pixels), 3)]
    labels: list[str] = []
    margins: list[float] = []
    for sample in samples:
        filled_distance = math.dist(sample, filled_rgb)
        empty_distance = math.dist(sample, empty_rgb)
        nearest = "filled" if filled_distance < empty_distance else "empty"
        distance = min(filled_distance, empty_distance)
        margin = abs(filled_distance - empty_distance)
        if distance > tolerance or margin < min_margin:
            return BarEstimate("unknown", None, None, "rgb_reference_segmentation", "ambiguous_or_unmatched_pixel")
        labels.append(nearest)
        margins.append(margin)
    first_empty = next((index for index, label in enumerate(labels) if label == "empty"), len(labels))
    if any(label != "empty" for label in labels[first_empty:]):
        return BarEstimate("unknown", None, None, "rgb_reference_segmentation", "non_contiguous_fill")
    ratio = first_empty / len(labels)
    confidence = min(1.0, sum(margins) / len(margins) / 255.0)
    return BarEstimate("candidate", ratio, confidence, "rgb_reference_segmentation", "calibrated_visual_ratio")


class ObservedEncyclopedia:
    """Append-only observed entities; labels are never resolved from reference data."""

    def __init__(self, run_id: str, variant_id: str, *, mode: str = "VISION_ONLY") -> None:
        _require_id(run_id, "run_id")
        _require_id(variant_id, "variant_id")
        if mode != "VISION_ONLY":
            raise ValueError("observed encyclopedia only accepts VISION_ONLY")
        self.run_id = run_id
        self.variant_id = variant_id
        self.mode = mode
        self.entities: dict[str, dict[str, Any]] = {}
        self.events: list[dict[str, Any]] = []
        self._simulated: bool | None = None

    def observe(self, entity_id: str, entity_type: str, *, observed_text: str | None,
                frame_id: str, evidence_refs: tuple[str, ...], confidence: float | None,
                source: str, simulated: bool) -> dict[str, Any]:
        _require_id(entity_id, "entity_id")
        _require_id(frame_id, "frame_id")
        _validate_refs(evidence_refs)
        if frame_id not in evidence_refs:
            raise ValueError("entity evidence refs must include the observation frame")
        if entity_type not in _ENTITY_TYPES:
            raise ValueError("unsupported observed entity type")
        if observed_text is not None and not isinstance(observed_text, str):
            raise TypeError("observed_text must be literal text or null")
        if source not in {"ocr", "visual", "manual", "synthetic_fixture"}:
            raise ValueError("unsupported observation source")
        if source == "synthetic_fixture" and simulated is not True:
            raise ValueError("synthetic fixtures must be marked simulated")
        if not isinstance(simulated, bool):
            raise TypeError("simulated must be explicit")
        if self._simulated is not None and self._simulated != simulated:
            raise ValueError("real and synthetic entities cannot share an encyclopedia run")
        self._simulated = simulated
        if confidence is not None and (not math.isfinite(confidence) or not 0 <= confidence <= 1):
            raise ValueError("confidence must be null or normalized to [0, 1]")
        entity = self.entities.setdefault(entity_id, {
            "entity_id": entity_id, "entity_type": entity_type, "namespace": "observed",
            "identity_status": "unknown", "label": None, "history": [],
        })
        if entity["entity_type"] != entity_type:
            raise ValueError("entity type cannot change across revisions")
        observation = {"version": len(entity["history"]) + 1, "observed_text": observed_text,
                       "frame_id": frame_id, "evidence_refs": list(evidence_refs),
                       "confidence": confidence, "source": source, "simulated": simulated,
                       "created_at_utc": _utc_now()}
        entity["history"].append(observation)
        if observed_text is not None and confidence is not None and entity["identity_status"] == "unknown":
            entity["identity_status"] = "candidate"
        self.events.append(self._emit("battle_entity_observed", frame_id, evidence_refs,
                                      {"entity_id": entity_id, "entity_type": entity_type,
                                       "identity_status": entity["identity_status"],
                                       "observation_version": observation["version"]},
                                      source, simulated))
        return entity

    def review(self, entity_id: str, *, label: str, reviewer: str,
               evidence_refs: tuple[str, ...], simulated: bool) -> dict[str, Any]:
        entity = self.entities.get(entity_id)
        _require_id(reviewer, "reviewer")
        _validate_refs(evidence_refs)
        if entity is None or not isinstance(label, str) or not label.strip():
            raise ValueError("review requires an observed entity and non-empty human label")
        if not isinstance(simulated, bool) or simulated != self._simulated:
            raise ValueError("review provenance must match its encyclopedia run")
        prior_refs = {ref for row in entity["history"] for ref in row["evidence_refs"]}
        if prior_refs.intersection(evidence_refs):
            raise ValueError("review evidence must be independent from observation evidence")
        entity["history"].append({"version": len(entity["history"]) + 1, "reviewed_label": label,
                                  "reviewer": reviewer, "evidence_refs": list(evidence_refs),
                                  "source": "human_review", "simulated": simulated,
                                  "created_at_utc": _utc_now()})
        entity["label"] = label
        entity["identity_status"] = "reviewed"
        self.events.append(self._emit("battle_entity_reviewed", evidence_refs[-1], evidence_refs,
                                      {"entity_id": entity_id, "reviewer": reviewer,
                                       "reviewed_label": label,
                                       "observation_version": len(entity["history"])},
                                      "human_review", simulated))
        return entity

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "1.0.0", "pipeline_version": BATTLE_PIPELINE_VERSION,
                "run_id": self.run_id, "variant_id": self.variant_id, "mode": self.mode,
                "namespace": "observed", "reference_query_enabled": False,
                "entities": [self.entities[key] for key in sorted(self.entities)],
                "events": self.events}

    def save_private(self, private_root: str | Path) -> Path:
        return _save_private(private_root, self.run_id, self.variant_id, "encyclopedia", self.to_dict())

    def _emit(self, event_type: str, frame_id: str, evidence_refs: tuple[str, ...],
              payload: dict[str, Any], source: str, simulated: bool) -> dict[str, Any]:
        return validate_event({
            "event_id": f"event-{uuid.uuid4().hex}", "event_type": event_type,
            "schema_version": SCHEMA_VERSION, "timestamp_utc": _utc_now(),
            "monotonic_ns": time.perf_counter_ns(), "run_id": self.run_id,
            "episode_id": None, "step_id": None, "frame_id": frame_id,
            "branch_id": None, "correlation_id": None, "source": "pg13_observed_encyclopedia",
            "severity": "info", "provenance": {"mode": self.mode, "simulated": simulated,
                           "variant_id": self.variant_id, "namespace": "observed",
                           "evidence_refs": list(evidence_refs), "observation_source": source},
            "payload": payload,
        })


class BattleTrace:
    """Frame-indexed observation trace; textual order does not imply event causality."""

    def __init__(self, run_id: str, episode_id: str, variant_id: str, *, mode: str = "VISION_ONLY") -> None:
        for value, name in ((run_id, "run_id"), (episode_id, "episode_id"), (variant_id, "variant_id")):
            _require_id(value, name)
        if mode != "VISION_ONLY":
            raise ValueError("battle traces only accept VISION_ONLY")
        self.run_id = run_id
        self.episode_id = episode_id
        self.variant_id = variant_id
        self.mode = mode
        self.active = False
        self.events: list[dict[str, Any]] = []
        self._simulated: bool | None = None
        self._last_frame_index = -1

    def observe_screen(self, classification: ScreenClassification, *, frame_id: str,
                       frame_index: int, simulated: bool) -> list[dict[str, Any]]:
        _require_id(frame_id, "frame_id")
        if frame_index < 0 or not isinstance(simulated, bool):
            raise ValueError("frame index/provenance is invalid")
        if self._simulated is not None and self._simulated != simulated:
            raise ValueError("real and synthetic observations cannot share a battle trace")
        self._simulated = simulated
        if (classification.state != ScreenState.BATTLE
                or classification.reason != "matched_validated_template"
                or classification.template_id is None):
            if classification.state == ScreenState.UNKNOWN:
                return [self._record_event("battle_observation_unknown", frame_id=frame_id,
                                           frame_index=frame_index, evidence_refs=(frame_id,),
                                           observed_value={"reason": classification.reason,
                                                           "screen_state": classification.state.value},
                                           confidence=None, source="visual", simulated=simulated)]
            return []
        if self.active:
            return []
        self.active = True
        return [self._record_event("battle_started", frame_id=frame_id, frame_index=frame_index,
                                   evidence_refs=(frame_id,),
                                   observed_value={"screen_state": "battle", "template_id": classification.template_id,
                                                   "classification_method": classification.method},
                                   confidence=None, source="validated_visual_template", simulated=simulated)]

    def record(self, event_type: str, *, frame_id: str, frame_index: int,
               evidence_refs: tuple[str, ...], observed_value: dict[str, Any],
               confidence: float | None, source: str, simulated: bool) -> dict[str, Any]:
        if event_type in {"battle_started", "battle_ended"}:
            raise ValueError("use observe_screen or end for battle lifecycle events")
        return self._record_event(event_type, frame_id=frame_id, frame_index=frame_index,
                                  evidence_refs=evidence_refs, observed_value=observed_value,
                                  confidence=confidence, source=source, simulated=simulated)

    def _record_event(self, event_type: str, *, frame_id: str, frame_index: int,
                      evidence_refs: tuple[str, ...], observed_value: dict[str, Any],
                      confidence: float | None, source: str, simulated: bool) -> dict[str, Any]:
        if event_type not in _EVENT_TYPES:
            raise ValueError("unsupported battle observation event type")
        if frame_index < 0 or not isinstance(simulated, bool):
            raise ValueError("frame index/provenance is invalid")
        if frame_index < self._last_frame_index:
            raise ValueError("battle trace frame indexes must be nondecreasing")
        _require_id(frame_id, "frame_id")
        _validate_refs(evidence_refs)
        if frame_id not in evidence_refs:
            raise ValueError("event evidence refs must include its frame")
        if confidence is not None and (not math.isfinite(confidence) or not 0 <= confidence <= 1):
            raise ValueError("confidence must be null or normalized to [0, 1]")
        if not isinstance(observed_value, dict) or source not in _SOURCES:
            raise ValueError("observed value and allowed source are required")
        if self._simulated is not None and self._simulated != simulated:
            raise ValueError("real and synthetic observations cannot share a battle trace")
        self._simulated = simulated
        event = validate_event({
            "event_id": f"event-{uuid.uuid4().hex}", "event_type": event_type,
            "schema_version": SCHEMA_VERSION, "timestamp_utc": _utc_now(),
            "monotonic_ns": time.perf_counter_ns(), "run_id": self.run_id,
            "episode_id": self.episode_id, "step_id": None, "frame_id": frame_id,
            "branch_id": None, "correlation_id": None, "source": "pg13_battle_observation",
            "severity": "info", "provenance": {"mode": self.mode, "simulated": simulated,
                           "variant_id": self.variant_id, "namespace": "observed",
                           "evidence_refs": list(evidence_refs), "observation_source": source},
            "payload": {"observation_status": "unknown" if confidence is None else "candidate",
                        "confidence": confidence, "observed_value": observed_value,
                        "causal_relation": None},
        })
        self.events.append(event)
        self._last_frame_index = frame_index
        return event

    def record_ocr(self, result: OCRResult) -> list[dict[str, Any]]:
        if not self.active:
            raise ValueError("OCR can only enter an active, visually observed battle trace")
        if result.simulated != self._simulated:
            raise ValueError("OCR provenance must match the battle trace")
        events: list[dict[str, Any]] = []
        lines: dict[tuple[int, int, int, int], list[Any]] = {}
        for word in result.words:
            lines.setdefault(word.line, []).append(word)
        for words in lines.values():
            words.sort(key=lambda word: word.bbox[0])
            text = " ".join(word.text for word in words)
            confidences = [word.confidence for word in words if word.confidence is not None]
            confidence = sum(confidences) / len(confidences) / 100 if confidences else None
            events.append(self._record_event("battle_text_observed", frame_id=result.frame_id,
                                              frame_index=result.frame_index,
                                              evidence_refs=(result.frame_id,),
                                              observed_value={"text_raw": text,
                                                              "word_boxes": [list(word.bbox) for word in words],
                                                              "word_confidences": [word.confidence for word in words],
                                                              "language": result.language,
                                                              "character_confidence": None},
                                              confidence=confidence,
                                              source="ocr", simulated=result.simulated))
        if not result.words:
            events.append(self._record_event("battle_observation_unknown", frame_id=result.frame_id,
                                              frame_index=result.frame_index,
                                              evidence_refs=(result.frame_id,),
                                              observed_value={"reason": "ocr_returned_no_words"}, confidence=None,
                                              source="ocr", simulated=result.simulated))
        return events

    def observe_hp_bar(self, *, frame_id: str, frame_index: int, side: str,
                       estimate: BarEstimate, evidence_refs: tuple[str, ...],
                       simulated: bool) -> dict[str, Any]:
        if side not in {"player", "opponent", "unknown"}:
            raise ValueError("bar side must be player, opponent, or unknown")
        return self.record("battle_hp_bar_observed", frame_id=frame_id, frame_index=frame_index,
                           evidence_refs=evidence_refs,
                           observed_value={"side": side, "fill_ratio": estimate.fill_ratio,
                                           "quantity_unit": "visual_ratio_only",
                                           "hp_exact": None, "status": estimate.status,
                                           "confidence": estimate.confidence, "method": estimate.method,
                                           "reason": estimate.reason},
                           confidence=estimate.confidence, source="calibrated_visual_segmenter",
                           simulated=simulated)

    def end(self, *, frame_id: str, frame_index: int, result: str,
            evidence_refs: tuple[str, ...], source: str, simulated: bool,
            confidence: float | None = None) -> dict[str, Any]:
        if result not in {"victory", "defeat", "capture", "escape", "unknown"}:
            raise ValueError("battle result must be an observed result category")
        if not self.active:
            raise ValueError("battle must have an observed start before it can end")
        event = self._record_event("battle_ended", frame_id=frame_id, frame_index=frame_index,
                                   evidence_refs=evidence_refs,
                                   observed_value={"result": result, "result_source": source},
                                   confidence=confidence, source=source, simulated=simulated)
        self.active = False
        return event

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "1.0.0", "pipeline_version": BATTLE_PIPELINE_VERSION,
                "run_id": self.run_id, "episode_id": self.episode_id,
                "variant_id": self.variant_id, "mode": self.mode,
                "namespace": "observed", "events": self.events}

    def save_private(self, private_root: str | Path) -> Path:
        return _save_private(private_root, self.run_id, self.variant_id,
                             f"battle-trace-{self.episode_id}", self.to_dict())


def evaluate_battle_events(references: list[dict[str, str]], predictions: list[dict[str, str]], *,
                           split: str, training_ids: set[str] | None = None) -> dict[str, Any]:
    """Post-run event-label metrics; caller supplies aligned, human-labeled examples."""
    if split not in {"validation", "test"}:
        raise ValueError("battle evaluation split must be validation or test")
    ref_ids = {row.get("example_id") for row in references}
    pred_ids = {row.get("example_id") for row in predictions}
    if None in ref_ids or ref_ids != pred_ids:
        raise ValueError("reference and prediction example IDs must match exactly")
    if any(row.get("split") != split or row.get("label_source") != "human_post_run"
           for row in references):
        raise ValueError("reference labels must be human post-run labels in the requested split")
    if any(not isinstance(row.get("event_type"), str) or not row["event_type"]
           for row in references + predictions):
        raise ValueError("each reference and prediction must include an event_type")
    if training_ids and ref_ids.intersection(training_ids):
        raise ValueError("battle evaluation examples overlap training IDs")
    if not references:
        return {"status": "NO_LABELS", "n": 0, "split": split, "metrics": {}}
    truth = {row["example_id"]: row["event_type"] for row in references}
    predicted = {row["example_id"]: row["event_type"] for row in predictions}
    labels = sorted(set(truth.values()) | set(predicted.values()))
    by_label = {}
    tp_total = fp_total = fn_total = 0
    for label in labels:
        tp = sum(truth[key] == label and predicted[key] == label for key in truth)
        fp = sum(truth[key] != label and predicted[key] == label for key in truth)
        fn = sum(truth[key] == label and predicted[key] != label for key in truth)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        by_label[label] = {"support": sum(value == label for value in truth.values()),
                           "precision": precision, "recall": recall,
                           "f1": 2 * precision * recall / (precision + recall)
                           if precision + recall else 0.0}
        tp_total += tp
        fp_total += fp
        fn_total += fn
    precision = tp_total / (tp_total + fp_total) if tp_total + fp_total else 0.0
    recall = tp_total / (tp_total + fn_total) if tp_total + fn_total else 0.0
    return {"status": "EVALUATED", "n": len(truth), "split": split,
            "macro_f1": sum(item["f1"] for item in by_label.values()) / len(by_label),
            "micro_precision": precision, "micro_recall": recall,
            "micro_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
            "unknown_count": sum(value == "unknown" for value in predicted.values()),
            "by_event_type": by_label, "source": "post_run_human_labeled_examples"}


def _validate_refs(refs: tuple[str, ...]) -> None:
    if not isinstance(refs, tuple) or not refs or len(set(refs)) != len(refs):
        raise ValueError("evidence refs must be a non-empty tuple of distinct IDs")
    for ref in refs:
        _require_id(ref, "evidence_ref")


def _require_id(value: str, name: str) -> None:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError(f"{name} must be an opaque safe ID")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _save_private(private_root: str | Path, run_id: str, variant_id: str,
                  name: str, payload: dict[str, Any]) -> Path:
    root = Path(private_root).resolve()
    folder = root / run_id / variant_id
    folder.mkdir(parents=True, exist_ok=True)
    content = (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    digest = hashlib.sha256(content).hexdigest()
    target = folder / f"{name}-{digest[:12]}.json"
    if target.exists():
        raise FileExistsError("refusing to overwrite an existing private battle artifact")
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
