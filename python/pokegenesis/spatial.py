"""PG-11 geometry and object tracking baselines; semantics remain unobserved."""

from __future__ import annotations

import hashlib
import math
import time
import uuid
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from .event_contracts import SCHEMA_VERSION, validate_event
from .ocr import ScreenClassification, ScreenState
from .vision import Detection, render_debug_images

SPATIAL_PIPELINE_VERSION = "pg11-spatial-v1"
MAX_SPATIAL_PIXELS = 16_777_216


def spatial_context_allowed(classification: ScreenClassification) -> tuple[bool, str]:
    """Do not track a map across dialogue, battle, fades, transitions, or unknown states."""
    if classification.state == ScreenState.OVERWORLD and classification.reason == "matched_validated_template":
        return True, "validated_overworld_context"
    return False, "screen_context_not_validated_overworld"


@dataclass(frozen=True, slots=True)
class TileGridEstimate:
    tile_size: int | None
    offset_x: int | None
    offset_y: int | None
    repeat_score: float | None
    runner_up_score: float | None
    status: str
    reason: str
    frame_ids: tuple[str, ...]
    method: str = "repeated_rgb8_patches"


def estimate_tile_grid(width: int, height: int, frames: Sequence[tuple[str, bytes]], *,
                       candidates: Sequence[int] = (4, 8, 12, 16, 24, 32),
                       minimum_repeat_score: float = 0.25,
                       minimum_margin: float = 0.05) -> TileGridEstimate:
    _validate_image(width, height, frames)
    if not 0 <= minimum_repeat_score <= 1 or not 0 <= minimum_margin <= 1:
        raise ValueError("tile score thresholds must be normalized to [0, 1]")
    valid_sizes = sorted({size for size in candidates if isinstance(size, int) and not isinstance(size, bool)
                          and 2 <= size <= min(width, height)})
    if not valid_sizes:
        return TileGridEstimate(None, None, None, None, None, "unknown", "no_valid_tile_size", tuple(row[0] for row in frames))
    scores: list[tuple[float, int, int, int]] = []
    for size in valid_sizes:
        for offset_y in range(size):
            for offset_x in range(size):
                patch_hashes: list[bytes] = []
                for _frame_id, pixels in frames:
                    patch_hashes.extend(_patch_hashes(width, height, pixels, size, offset_x, offset_y))
                if len(patch_hashes) < 2:
                    continue
                counts = Counter(patch_hashes)
                duplicate_count = sum(count - 1 for count in counts.values() if count > 1)
                scores.append((duplicate_count / len(patch_hashes), size, offset_x, offset_y))
    if not scores:
        return TileGridEstimate(None, None, None, None, None, "unknown", "insufficient_patches", tuple(row[0] for row in frames))
    scores.sort(key=lambda item: item[0], reverse=True)
    best = scores[0]
    runner = scores[1] if len(scores) > 1 else None
    runner_score = runner[0] if runner else 0.0
    margin = best[0] - runner_score
    if best[0] < minimum_repeat_score:
        return TileGridEstimate(None, None, None, best[0], runner_score, "unknown", "repeat_score_below_threshold",
                                tuple(row[0] for row in frames))
    if margin < minimum_margin:
        reason = "ambiguous_grid_alignment" if runner and runner[1] == best[1] else "ambiguous_tile_size"
        return TileGridEstimate(None, None, None, best[0], runner_score, "unknown", reason,
                                tuple(row[0] for row in frames))
    return TileGridEstimate(best[1], best[2], best[3], best[0], runner_score, "candidate",
                            "repetition_candidate_requires_context_validation", tuple(row[0] for row in frames))


def _patch_hashes(width: int, height: int, pixels: bytes, size: int, offset_x: int, offset_y: int) -> list[bytes]:
    hashes = []
    for y in range(offset_y, height - size + 1, size):
        for x in range(offset_x, width - size + 1, size):
            patch = bytearray()
            for row in range(size):
                start = ((y + row) * width + x) * 3
                patch.extend(pixels[start:start + size * 3])
            hashes.append(hashlib.sha256(patch).digest())
    return hashes


@dataclass(frozen=True, slots=True)
class CameraShift:
    dx: int | None
    dy: int | None
    mae: float | None
    margin: float | None
    status: str
    reason: str
    previous_frame_id: str
    current_frame_id: str
    method: str = "bounded_integer_rgb8_translation"


def estimate_camera_shift(width: int, height: int, previous: bytes, current: bytes, *,
                          previous_frame_id: str, current_frame_id: str,
                          max_dx: int = 16, max_dy: int = 12,
                          max_normalized_mae: float = 0.08,
                          minimum_margin: float = 0.01) -> CameraShift:
    _validate_rgb(width, height, previous)
    _validate_rgb(width, height, current)
    if max_dx < 0 or max_dy < 0 or max_dx > width // 2 or max_dy > height // 2:
        raise ValueError("camera search bounds are outside safe frame limits")
    if not 0 <= max_normalized_mae <= 1 or not 0 <= minimum_margin <= 1:
        raise ValueError("camera matching thresholds must be normalized to [0, 1]")
    scores = []
    for dy in range(-max_dy, max_dy + 1):
        for dx in range(-max_dx, max_dx + 1):
            score = _overlap_mae(width, height, previous, current, dx, dy)
            scores.append((score, dx, dy))
    scores.sort(key=lambda item: item[0])
    best = scores[0]
    second = next((item for item in scores[1:] if (item[1], item[2]) != (best[1], best[2])), best)
    margin = second[0] - best[0]
    if best[0] > max_normalized_mae:
        return CameraShift(None, None, best[0], margin, "unknown", "match_error_above_threshold",
                           previous_frame_id, current_frame_id)
    if margin < minimum_margin:
        return CameraShift(None, None, best[0], margin, "unknown", "ambiguous_translation",
                           previous_frame_id, current_frame_id)
    return CameraShift(best[1], best[2], best[0], margin, "candidate",
                       "image_translation_candidate_not_avatar_motion", previous_frame_id, current_frame_id)


def _overlap_mae(width: int, height: int, previous: bytes, current: bytes, dx: int, dy: int) -> float:
    x_start, x_end = max(0, -dx), min(width, width - dx)
    y_start, y_end = max(0, -dy), min(height, height - dy)
    total = difference = 0
    for y in range(y_start, y_end):
        for x in range(x_start, x_end):
            first = (y * width + x) * 3
            second = ((y + dy) * width + x + dx) * 3
            for channel in range(3):
                difference += abs(previous[first + channel] - current[second + channel])
                total += 255
    return difference / total if total else 1.0


@dataclass(frozen=True, slots=True)
class SpatialDetection:
    frame_id: str
    frame_index: int
    bbox: tuple[int, int, int, int]
    appearance_id: str
    source: str
    confidence: float | None
    simulated: bool
    label: str = "unknown"

    def __post_init__(self) -> None:
        if (not self.frame_id or isinstance(self.frame_index, bool) or not isinstance(self.frame_index, int)
                or self.frame_index < 0 or not self.appearance_id or not isinstance(self.simulated, bool)):
            raise ValueError("detection provenance and appearance ID are required")
        if self.source not in {"manual", "visual", "synthetic_fixture"}:
            raise ValueError("spatial detection source is unsupported")
        if self.label != "unknown":
            raise ValueError("unreviewed spatial detections must remain unknown")
        x, y, width, height = self.bbox
        if min(x, y) < 0 or width <= 0 or height <= 0:
            raise ValueError("detection bbox must be positive and non-negative")
        if self.confidence is not None and (not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1):
            raise ValueError("detection confidence must be between 0 and 1")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "1.0.0", "pipeline_version": SPATIAL_PIPELINE_VERSION,
                "frame_id": self.frame_id, "frame_index": self.frame_index, "source": self.source,
                "simulated": self.simulated, "mode": "VISION_ONLY", "label": "unknown",
                "appearance_id": self.appearance_id, "bbox": list(self.bbox),
                "confidence": self.confidence, "evidence_refs": [self.frame_id],
                "semantic_label": "unknown", "obstacle_hypothesis_id": None}


def appearance_id(width: int, height: int, pixels: bytes, bbox: tuple[int, int, int, int]) -> str:
    _validate_rgb(width, height, pixels)
    x, y, box_width, box_height = bbox
    if x < 0 or y < 0 or box_width <= 0 or box_height <= 0 or x + box_width > width or y + box_height > height:
        raise ValueError("appearance bbox must fit within the frame")
    patch = bytearray()
    for row in range(y, y + box_height):
        start = (row * width + x) * 3
        patch.extend(pixels[start:start + box_width * 3])
    return "appearance-" + hashlib.sha256(patch).hexdigest()[:20]


@dataclass(frozen=True, slots=True)
class TrackMatch:
    previous_frame_id: str
    current_frame_id: str
    previous_detection_index: int
    current_detection_index: int
    track_id: str | None
    status: str
    screen_delta: tuple[int, int] | None
    camera_corrected_delta: tuple[int, int] | None
    score: float | None
    reason: str


def associate_tracks(previous: Sequence[SpatialDetection], current: Sequence[SpatialDetection], *,
                     camera: CameraShift | None = None, max_center_distance: float = 24,
                     ambiguity_margin: float = 0.12) -> list[TrackMatch]:
    if not previous or not current:
        return []
    if max_center_distance <= 0 or not 0 <= ambiguity_margin <= 1:
        raise ValueError("tracking thresholds are invalid")
    camera_dx = camera.dx if camera and camera.status == "candidate" else 0
    camera_dy = camera.dy if camera and camera.status == "candidate" else 0
    all_scores: list[tuple[float, int, int, tuple[int, int]]] = []
    for old_index, old in enumerate(previous):
        old_center = _center(old.bbox)
        for new_index, new in enumerate(current):
            if old.appearance_id != new.appearance_id:
                continue
            new_center = _center(new.bbox)
            screen_delta = (round(new_center[0] - old_center[0]), round(new_center[1] - old_center[1]))
            residual = (screen_delta[0] - camera_dx, screen_delta[1] - camera_dy)
            distance = math.hypot(*residual)
            if distance <= max_center_distance:
                all_scores.append((distance / max_center_distance, old_index, new_index, screen_delta))
    by_old: dict[int, list[tuple[float, int, int, tuple[int, int]]]] = {}
    by_new: dict[int, list[tuple[float, int, int, tuple[int, int]]]] = {}
    for pair in all_scores:
        by_old.setdefault(pair[1], []).append(pair)
        by_new.setdefault(pair[2], []).append(pair)
    matches = []
    for score, old_index, new_index, screen_delta in sorted(all_scores):
        old_rank = sorted(by_old[old_index], key=lambda item: item[0])
        new_rank = sorted(by_new[new_index], key=lambda item: item[0])
        old_margin = old_rank[1][0] - score if len(old_rank) > 1 else 1.0
        new_margin = new_rank[1][0] - score if len(new_rank) > 1 else 1.0
        if old_rank[0][2] != new_index or new_rank[0][1] != old_index:
            continue
        if min(old_margin, new_margin) < ambiguity_margin:
            matches.append(TrackMatch(previous[old_index].frame_id, current[new_index].frame_id,
                                      old_index, new_index, None, "unknown", screen_delta, None, score,
                                      "competing_appearance_matches"))
            continue
        track_id = f"track-{previous[old_index].frame_index}-{old_index}"
        corrected = (screen_delta[0] - camera_dx, screen_delta[1] - camera_dy) if camera and camera.status == "candidate" else None
        matches.append(TrackMatch(previous[old_index].frame_id, current[new_index].frame_id,
                                  old_index, new_index, track_id, "candidate", screen_delta, corrected, score,
                                  "heuristic_match_requires_temporal_review"))
    return matches


def _center(bbox: tuple[int, int, int, int]) -> tuple[float, float]:
    x, y, width, height = bbox
    return x + width / 2, y + height / 2


@dataclass(frozen=True, slots=True)
class OccupancyCell:
    row: int
    column: int
    appearance_id: str
    observations: int
    confidence_sum: float
    latest_frame_id: str
    simulated: bool
    semantic_label: str = "unknown"
    obstacle_hypothesis_id: str | None = None

    @property
    def mean_confidence(self) -> float:
        return self.confidence_sum / self.observations if self.observations else 0.0


class OccupancyGrid:
    """Local visual occupancy only; no tile is declared traversable or blocked."""

    def __init__(self, rows: int, columns: int, *, tile_size: int, offset_x: int = 0, offset_y: int = 0) -> None:
        if min(rows, columns, tile_size) <= 0 or min(offset_x, offset_y) < 0:
            raise ValueError("grid dimensions and tile size must be positive")
        self.rows = rows
        self.columns = columns
        self.tile_size = tile_size
        self.offset_x = offset_x
        self.offset_y = offset_y
        self._cells: dict[tuple[int, int], OccupancyCell] = {}
        self._obstacle_hypotheses: dict[str, dict[str, Any]] = {}

    def observe(self, row: int, column: int, visual_id: str, *, frame_id: str,
                confidence: float, simulated: bool) -> OccupancyCell:
        if not (0 <= row < self.rows and 0 <= column < self.columns):
            raise ValueError("occupancy observation is outside the local grid")
        if not visual_id or not frame_id or not 0 <= confidence <= 1 or not isinstance(simulated, bool):
            raise ValueError("visual signature, frame ID, and confidence are required")
        key = (row, column)
        prior = self._cells.get(key)
        if prior and prior.simulated != simulated:
            raise ValueError("real and synthetic frame evidence cannot be merged into one occupancy cell")
        if prior and prior.appearance_id == visual_id:
            cell = OccupancyCell(row, column, visual_id, prior.observations + 1,
                                 prior.confidence_sum + confidence, frame_id, simulated,
                                 obstacle_hypothesis_id=prior.obstacle_hypothesis_id)
        else:
            cell = OccupancyCell(row, column, visual_id, 1, confidence, frame_id, simulated)
        self._cells[key] = cell
        return cell

    def add_obstacle_hypothesis(self, row: int, column: int, *, hypothesis_id: str,
                                experiment_id: str, evidence_refs: Sequence[str]) -> OccupancyCell:
        prior = self._cells.get((row, column))
        if prior is None or not hypothesis_id or not experiment_id or not evidence_refs:
            raise ValueError("obstacle hypothesis requires a prior visual cell, experiment, and evidence refs")
        cell = OccupancyCell(row, column, prior.appearance_id, prior.observations,
                             prior.confidence_sum, prior.latest_frame_id, prior.simulated,
                             "unknown", hypothesis_id)
        self._cells[(row, column)] = cell
        self._obstacle_hypotheses[hypothesis_id] = {"hypothesis_id": hypothesis_id,
                                                   "experiment_id": experiment_id,
                                                   "cell": [row, column],
                                                   "evidence_refs": list(evidence_refs),
                                                   "status": "hypothesis_not_confirmed"}
        return cell

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "1.0.0", "pipeline_version": SPATIAL_PIPELINE_VERSION,
                "rows": self.rows, "columns": self.columns, "tile_size_candidate": self.tile_size,
                "offset": [self.offset_x, self.offset_y], "semantic_policy": "unknown_until_independently_verified",
                "cells": [asdict(self._cells[key]) | {"mean_confidence": self._cells[key].mean_confidence}
                          for key in sorted(self._cells)],
                "obstacle_hypotheses": [self._obstacle_hypotheses[key]
                                         for key in sorted(self._obstacle_hypotheses)]}


def spatial_event(*, event_type: str, run_id: str, frame_id: str, frame_index: int,
                  payload: dict[str, Any], simulated: bool, episode_id: str | None = None,
                  timestamp_utc: str | None = None) -> dict[str, Any]:
    stamp = timestamp_utc or datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return validate_event({"event_id": f"event-{uuid.uuid4().hex}", "event_type": event_type,
                           "schema_version": SCHEMA_VERSION, "timestamp_utc": stamp,
                           "monotonic_ns": time.perf_counter_ns(), "run_id": run_id,
                           "episode_id": episode_id, "step_id": None, "frame_id": frame_id,
                           "branch_id": None, "correlation_id": None, "source": "pg11_spatial_perception",
                           "severity": "info", "provenance": {"mode": "VISION_ONLY", "simulated": simulated,
                                                                    "frame_index": frame_index}, "payload": payload})


def evaluate_spatial(references: Sequence[dict[str, Any]], predictions: Sequence[dict[str, Any]], *,
                     split_name: str, annotations_source: str, training_frame_ids: Sequence[str] = (),
                     expected_cell_count: int | None = None,
                     observed_cell_count: int | None = None) -> dict[str, Any]:
    if split_name not in {"validation", "test"}:
        raise ValueError("spatial evaluation requires a validation or test split")
    if annotations_source not in {"human", "synthetic_fixture"}:
        raise ValueError("annotations_source must be declared human or synthetic_fixture")
    if expected_cell_count is not None and (isinstance(expected_cell_count, bool)
                                            or not isinstance(expected_cell_count, int) or expected_cell_count <= 0):
        raise ValueError("expected_cell_count must be a positive integer or null")
    if observed_cell_count is not None and (isinstance(observed_cell_count, bool)
                                            or not isinstance(observed_cell_count, int) or observed_cell_count < 0):
        raise ValueError("observed_cell_count must be a non-negative integer or null")
    if observed_cell_count is not None and expected_cell_count is None:
        raise ValueError("expected_cell_count is required when observed_cell_count is supplied")
    if observed_cell_count is not None and observed_cell_count > expected_cell_count:
        raise ValueError("observed_cell_count cannot exceed its declared denominator")
    ref_ids = {item.get("frame_id") for item in references}
    pred_ids = {item.get("frame_id") for item in predictions}
    if not ref_ids or ref_ids != pred_ids:
        raise ValueError("spatial reference/prediction frame IDs must be non-empty and aligned")
    if ref_ids.intersection(training_frame_ids):
        raise ValueError("spatial evaluation frames overlap with training frame IDs")
    predictions_by_id = {item["frame_id"]: item for item in predictions}
    total = matched = position_error_sum = position_count = 0
    for reference in references:
        prediction = predictions_by_id[reference["frame_id"]]
        total += 1
        target = reference.get("track_id")
        predicted = prediction.get("track_id")
        if target is not None and target == predicted:
            matched += 1
        if all(isinstance(reference.get(key), (int, float)) and not isinstance(reference.get(key), bool)
               for key in ("x", "y")) and all(
                isinstance(prediction.get(key), (int, float)) and not isinstance(prediction.get(key), bool)
                for key in ("x", "y")):
            position_error_sum += math.hypot(prediction["x"] - reference["x"], prediction["y"] - reference["y"])
            position_count += 1
    unknown = sum(1 for item in predictions if item.get("label", "unknown") == "unknown")
    return {"schema_version": "1.0.0", "split_name": split_name, "sample_count": total,
            "track_accuracy": matched / total if total else None,
            "position_error_mean_px": position_error_sum / position_count if position_count else None,
            "position_scored_count": position_count, "unknown_count": unknown,
            "unknown_rate": unknown / total if total else None,
            "annotations_source": annotations_source,
            "observed_cell_coverage": (observed_cell_count / expected_cell_count
                                        if observed_cell_count is not None and expected_cell_count else None),
            "expected_cell_count": expected_cell_count,
            "simulated": all(bool(item.get("simulated")) for item in predictions),
            "caveat": "This evaluator does not prove labels are independent; split/group provenance is caller supplied."}


def render_spatial_overlay(width: int, height: int, pixels: bytes, detections: Sequence[SpatialDetection]) -> bytes:
    _validate_rgb(width, height, pixels)
    items = [Detection(*item.bbox, class_name="unknown", confidence=item.confidence, source="unreviewed")
             for item in detections]
    return render_debug_images(width, height, pixels, detections=items)["overlay"]


def _validate_image(width: int, height: int, frames: Sequence[tuple[str, bytes]]) -> None:
    if (isinstance(width, bool) or not isinstance(width, int) or width <= 0
            or isinstance(height, bool) or not isinstance(height, int) or height <= 0
            or width * height > MAX_SPATIAL_PIXELS):
        raise ValueError("image dimensions are invalid or exceed the 16-megapixel safety limit")
    if not frames or any(not isinstance(frame_id, str) or not frame_id or not isinstance(pixels, bytes)
                         or len(pixels) != width * height * 3 for frame_id, pixels in frames):
        raise ValueError("frames must contain non-empty IDs and matching RGB8 pixel buffers")


def _validate_rgb(width: int, height: int, pixels: bytes) -> None:
    if (isinstance(width, bool) or not isinstance(width, int) or width <= 0
            or isinstance(height, bool) or not isinstance(height, int) or height <= 0
            or width * height > MAX_SPATIAL_PIXELS
            or not isinstance(pixels, bytes) or len(pixels) != width * height * 3):
        raise ValueError("data must be tightly packed RGB8 and match positive dimensions")
