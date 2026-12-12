"""PG-10 local screen recognition, OCR, evaluation, and review contracts."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import time
import unicodedata
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from pathlib import Path
from typing import Any

from .emulator import RGBFrame
from .event_contracts import SCHEMA_VERSION, validate_event
from .png import encode_rgb8_png
from .vision import ROI, crop_rgb8, zoom_nearest_rgb8

OCR_PIPELINE_VERSION = "pg10-ocr-v1"
MAX_OCR_PIXELS = 4_194_304
MAX_OCR_PNG_BYTES = 16 * 1024 * 1024
MAX_OCR_OUTPUT_BYTES = 8 * 1024 * 1024
ALLOWED_PSMS = frozenset(range(14))
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class ScreenState(StrEnum):
    BOOT_TITLE = "boot_title"
    OVERWORLD = "overworld"
    DIALOGUE = "dialogue"
    MENU = "menu"
    PARTY = "party"
    BAG = "bag"
    POKEDEX = "pokedex"
    BATTLE = "battle"
    MOVE_SELECTION = "move_selection"
    TRANSITION = "transition"
    FADE = "fade"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ScreenTemplate:
    template_id: str
    state: ScreenState
    width: int
    height: int
    pixels: bytes
    max_normalized_mae: float
    threshold_validated: bool
    label_origin: str
    evidence_refs: tuple[str, ...]
    calibration_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.template_id or self.state == ScreenState.UNKNOWN:
            raise ValueError("template requires an ID and a known screen class")
        if self.width <= 0 or self.height <= 0 or len(self.pixels) != self.width * self.height * 3:
            raise ValueError("template must contain tightly packed RGB8 pixels")
        if not math.isfinite(self.max_normalized_mae) or not 0 <= self.max_normalized_mae <= 1:
            raise ValueError("template threshold must be normalized to [0, 1]")
        if self.label_origin not in {"manual", "visual_review"}:
            raise ValueError("screen template requires human label provenance")
        if not self.evidence_refs:
            raise ValueError("screen template label requires evidence references")
        if not isinstance(self.threshold_validated, bool):
            raise TypeError("threshold_validated must be explicit")
        if self.threshold_validated and not self.calibration_refs:
            raise ValueError("validated screen threshold requires separate calibration references")


@dataclass(frozen=True, slots=True)
class ScreenClassification:
    state: ScreenState
    score: float | None
    template_id: str | None
    method: str
    reason: str
    ambiguous: bool = False


def classify_screen(width: int, height: int, pixels: bytes,
                    templates: Sequence[ScreenTemplate], *, ambiguity_margin: float = 0.01) -> ScreenClassification:
    """Template/color baseline using normalized RGB mean absolute error; never guesses without a validated profile."""
    _validate_rgb(width, height, pixels)
    if not 0 <= ambiguity_margin <= 1:
        raise ValueError("ambiguity_margin must be normalized to [0, 1]")
    eligible = [item for item in templates if item.threshold_validated
                and item.width == width and item.height == height]
    if not eligible:
        return ScreenClassification(ScreenState.UNKNOWN, None, None, "rgb_template_mae", "no_calibrated_template")
    ranked = sorted(((_normalized_mae(pixels, item.pixels), item) for item in eligible), key=lambda pair: pair[0])
    best_score, best = ranked[0]
    if best_score > best.max_normalized_mae:
        return ScreenClassification(ScreenState.UNKNOWN, best_score, best.template_id,
                                    "rgb_template_mae", "above_validated_threshold")
    if len(ranked) > 1 and ranked[1][0] - best_score <= ambiguity_margin:
        return ScreenClassification(ScreenState.UNKNOWN, best_score, best.template_id,
                                    "rgb_template_mae", "ambiguous_templates", ambiguous=True)
    return ScreenClassification(best.state, best_score, best.template_id, "rgb_template_mae", "matched_validated_template")


@dataclass(frozen=True, slots=True)
class OCRWord:
    text: str
    confidence: float | None
    bbox: tuple[int, int, int, int]
    line: tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class OCRResult:
    schema_version: str
    frame_id: str
    frame_index: int
    frame_sha256: str
    simulated: bool
    source: str
    engine: str
    engine_version: str
    language: str
    psm: int
    words: tuple[OCRWord, ...]
    raw_text: str
    normalized_text: str
    character_confidences: None
    language_detection: str
    elapsed_ms: float
    pipeline_version: str = OCR_PIPELINE_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "words": [asdict(word) for word in self.words],
                "limitations": ["Tesseract TSV reports word confidence; character-level confidence unavailable",
                                "language_detection is not inferred; requested language is recorded"]}


def parse_tesseract_tsv(tsv: str, *, scale: int = 1, offset_x: int = 0, offset_y: int = 0) -> tuple[OCRWord, ...]:
    if not 1 <= scale <= 8 or offset_x < 0 or offset_y < 0:
        raise ValueError("invalid OCR scale or ROI offset")
    words: list[OCRWord] = []
    reader = csv.DictReader(io.StringIO(tsv), delimiter="\t")
    required = {"level", "page_num", "block_num", "par_num", "line_num", "left", "top", "width", "height", "conf", "text"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("Tesseract TSV header is incomplete")
    for row in reader:
        if row.get("level") != "5" or not (row.get("text") or "").strip():
            continue
        try:
            left, top, width, height = (int(row[name]) for name in ("left", "top", "width", "height"))
            confidence_raw = float(row["conf"])
            line = tuple(int(row[name]) for name in ("page_num", "block_num", "par_num", "line_num"))
        except (ValueError, TypeError) as error:
            raise ValueError("Tesseract TSV contains invalid numeric word fields") from error
        confidence = confidence_raw / 100 if 0 <= confidence_raw <= 100 else None
        if left < 0 or top < 0 or width < 0 or height < 0:
            raise ValueError("Tesseract TSV contains negative geometry")
        words.append(OCRWord(row["text"], confidence,
                             (offset_x + left // scale, offset_y + top // scale,
                              math.ceil(width / scale), math.ceil(height / scale)), line))
    return tuple(words)


def run_tesseract_rgb8(width: int, height: int, pixels: bytes, *, frame_id: str,
                       frame_index: int, source: str, simulated: bool, language: str,
                       psm: int = 6, upscale: int = 3, executable: str | Path | None = None,
                       timeout_seconds: float = 15, roi: ROI | None = None) -> OCRResult:
    _validate_rgb(width, height, pixels)
    if width * height > MAX_OCR_PIXELS:
        raise ValueError("OCR source exceeds the 4-megapixel limit")
    if (not isinstance(frame_id, str) or not _SAFE_ID.fullmatch(frame_id)
            or isinstance(frame_index, bool) or not isinstance(frame_index, int) or frame_index < 0):
        raise ValueError("frame provenance is required")
    if source not in {"manual_emulator", "agent_emulator", "imported_image", "synthetic_fixture", "emulator_frame"}:
        raise ValueError("OCR source is not in the provenance allowlist")
    if not isinstance(simulated, bool):
        raise TypeError("simulated must be explicit")
    if not isinstance(language, str) or not language or any(not (part.isascii() and part.replace("_", "").isalnum())
                                                               for part in language.split("+")):
        raise ValueError("language must be an explicit Tesseract language identifier")
    if isinstance(psm, bool) or not isinstance(psm, int) or psm not in ALLOWED_PSMS:
        raise ValueError("psm must be a Tesseract page segmentation mode from 0 to 13")
    if isinstance(upscale, bool) or not 1 <= upscale <= 8:
        raise ValueError("upscale must be an integer from 1 to 8")
    if not math.isfinite(timeout_seconds) or not 0.1 <= timeout_seconds <= 120:
        raise ValueError("timeout_seconds must be between 0.1 and 120")
    offset_x = offset_y = 0
    if roi:
        width, height, pixels = crop_rgb8(width, height, pixels, roi)
        offset_x, offset_y = roi.x, roi.y
    if width * height > MAX_OCR_PIXELS:
        raise ValueError("OCR region exceeds the 4-megapixel limit")
    image_width, image_height, image_pixels = zoom_nearest_rgb8(width, height, pixels, upscale)
    png = encode_rgb8_png(image_width, image_height, image_pixels)
    if len(png) > MAX_OCR_PNG_BYTES:
        raise ValueError("encoded OCR image exceeds the 16-megabyte limit")
    command = str(executable) if executable is not None else shutil.which("tesseract")
    if not command:
        raise FileNotFoundError("Tesseract executable not found; configure its local path")
    start_ns = time.perf_counter_ns()
    try:
        version_result = subprocess.run([command, "--version"], capture_output=True, timeout=timeout_seconds,
                                        check=False, shell=False)
        if version_result.returncode != 0:
            raise RuntimeError("Tesseract version probe failed")
        version = version_result.stdout.decode("utf-8", "replace").splitlines()[0].strip()
        result = subprocess.run([command, "stdin", "stdout", "-l", language, "--psm", str(psm), "tsv"],
                                input=png, capture_output=True, timeout=timeout_seconds,
                                check=False, shell=False)
    except subprocess.TimeoutExpired as error:
        raise TimeoutError("Tesseract exceeded its local execution timeout") from error
    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000
    if len(result.stdout) > MAX_OCR_OUTPUT_BYTES or len(result.stderr) > MAX_OCR_OUTPUT_BYTES:
        raise RuntimeError("Tesseract output exceeded the 8-megabyte limit")
    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", "replace")[-2000:]
        raise RuntimeError(f"Tesseract failed ({result.returncode}): {stderr}")
    tsv = result.stdout.decode("utf-8-sig", "strict")
    words = parse_tesseract_tsv(tsv, scale=upscale, offset_x=offset_x, offset_y=offset_y)
    raw_text = _words_to_text(words)
    normalized = unicodedata.normalize("NFC", raw_text)
    return OCRResult("1.0.0", frame_id, frame_index, hashlib.sha256(pixels).hexdigest(), simulated,
                     source, "tesseract-cli", version, language, psm, words, raw_text, normalized,
                     None, "not_detected", elapsed_ms)


def ocr_rgb_frame(frame: RGBFrame, *, language: str, psm: int = 6, upscale: int = 3,
                  executable: str | Path | None = None, timeout_seconds: float = 15,
                  roi: ROI | None = None) -> OCRResult:
    if not isinstance(frame, RGBFrame):
        raise TypeError("frame must be an RGBFrame")
    return run_tesseract_rgb8(frame.width, frame.height, frame.pixels, frame_id=f"frame-{frame.frame_index}",
                              frame_index=frame.frame_index, source="emulator_frame",
                              simulated=frame.simulated, language=language, psm=psm, upscale=upscale,
                              executable=executable, timeout_seconds=timeout_seconds, roi=roi)


def _words_to_text(words: Sequence[OCRWord]) -> str:
    lines: dict[tuple[int, int, int, int], list[str]] = {}
    for word in words:
        lines.setdefault(word.line, []).append(word.text)
    return "\n".join(" ".join(parts) for parts in lines.values())


@dataclass(frozen=True, slots=True)
class CursorObservation:
    index: int
    source: str
    evidence_ref: str


def vision_events(*, run_id: str, episode_id: str | None, frame_id: str, frame_index: int,
                  current: ScreenClassification, previous: ScreenClassification | None = None,
                  ocr: OCRResult | None = None, cursor_before: CursorObservation | None = None,
                  cursor_after: CursorObservation | None = None, confidence_threshold: float = 0.6,
                  timestamp_utc: str | None = None) -> list[dict[str, Any]]:
    """Build validated events; cursor events require explicit, evidence-linked observations."""
    if not 0 <= confidence_threshold <= 1:
        raise ValueError("confidence_threshold must be between 0 and 1")
    stamp = timestamp_utc or datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    events: list[dict[str, Any]] = []

    def emit(event_type: str, payload: dict[str, Any], *, severity: str = "info") -> None:
        events.append(validate_event({
            "event_id": f"event-{uuid.uuid4().hex}", "event_type": event_type,
            "schema_version": SCHEMA_VERSION, "timestamp_utc": stamp,
            "monotonic_ns": time.perf_counter_ns(), "run_id": run_id, "episode_id": episode_id,
            "step_id": None, "frame_id": frame_id, "branch_id": None, "correlation_id": None,
            "source": "pg10_visual_perception", "severity": severity,
            "provenance": {"mode": "VISION_ONLY", "simulated": ocr.simulated if ocr else None,
                           "frame_index": frame_index, "classifier_method": current.method},
            "payload": payload,
        }))

    if previous is None or previous.state != current.state:
        emit("screen_changed", {"from_state": previous.state.value if previous else None,
                                "to_state": current.state.value, "score": current.score,
                                "template_id": current.template_id, "reason": current.reason})
    accepted_words = [word for word in ocr.words if word.confidence is not None] if ocr else []
    mean_conf = sum(word.confidence for word in accepted_words) / len(accepted_words) if accepted_words else None
    if current.state == ScreenState.DIALOGUE and ocr and ocr.normalized_text and mean_conf is not None and mean_conf >= confidence_threshold:
        emit("dialogue_observed", {"text_raw": ocr.raw_text, "text_normalized": ocr.normalized_text,
                                    "word_confidence_mean": mean_conf,
                                    "word_boxes": [asdict(word) for word in ocr.words],
                                    "character_confidences": None, "language": ocr.language})
    elif current.state in {ScreenState.DIALOGUE, ScreenState.MENU, ScreenState.MOVE_SELECTION} and (
            not ocr or not ocr.normalized_text or mean_conf is None or mean_conf < confidence_threshold):
        emit("text_uncertain", {"state": current.state.value, "reason": "empty_or_low_word_confidence",
                                 "word_confidence_mean": mean_conf}, severity="warning")
    if cursor_before and cursor_after:
        if current.state not in {ScreenState.MENU, ScreenState.MOVE_SELECTION}:
            raise ValueError("cursor movement is only valid for a menu or move-selection screen")
        if cursor_before.source not in {"manual", "visual_tracker"} or cursor_after.source not in {"manual", "visual_tracker"}:
            raise ValueError("cursor source must be manual or visual_tracker")
        if not cursor_before.evidence_ref or not cursor_after.evidence_ref:
            raise ValueError("cursor movement requires evidence references")
        if cursor_before.index != cursor_after.index:
            emit("menu_cursor_moved", {"from_index": cursor_before.index, "to_index": cursor_after.index,
                                        "source": cursor_after.source,
                                        "evidence_refs": [cursor_before.evidence_ref, cursor_after.evidence_ref]})
    return events


def edit_distance(first: str, second: str) -> int:
    return _sequence_edit_distance(list(first), list(second))


def _sequence_edit_distance(first: Sequence[str], second: Sequence[str]) -> int:
    if len(first) < len(second):
        first, second = second, first
    previous = list(range(len(second) + 1))
    for row, char_a in enumerate(first, start=1):
        current = [row]
        for col, char_b in enumerate(second, start=1):
            current.append(min(current[-1] + 1, previous[col] + 1,
                               previous[col - 1] + (char_a != char_b)))
        previous = current
    return previous[-1]


def evaluate_ocr(references: Sequence[dict[str, str]], predictions: Sequence[dict[str, str]], *,
                 annotations_source: str, split_name: str,
                 template_training_ids: Sequence[str] = ()) -> dict[str, Any]:
    """Score aligned frame IDs; labels must come from a separate human annotation source."""
    if annotations_source not in {"human", "synthetic_fixture"}:
        raise ValueError("annotations_source must identify human or synthetic_fixture references")
    if split_name not in {"validation", "test"}:
        raise ValueError("OCR evaluation requires a validation or test split")
    reference_map = {row["frame_id"]: row for row in references}
    prediction_map = {row["frame_id"]: row for row in predictions}
    if not reference_map or reference_map.keys() != prediction_map.keys():
        raise ValueError("reference and prediction frame IDs must be non-empty and exactly aligned")
    if set(reference_map).intersection(template_training_ids):
        raise ValueError("evaluation frames overlap with template training/calibration IDs")
    classes = sorted({row["state"] for row in reference_map.values()} | {row["state"] for row in prediction_map.values()})
    matrix = {actual: {predicted: 0 for predicted in classes} for actual in classes}
    for frame_id, reference in reference_map.items():
        actual, predicted = reference["state"], prediction_map[frame_id]["state"]
        if actual not in matrix or predicted not in matrix[actual]:
            raise ValueError("screen state missing from annotation/evaluation")
        matrix[actual][predicted] += 1
    screen_metrics = {}
    for label in classes:
        tp = matrix[label][label]
        fp = sum(matrix[actual][label] for actual in classes if actual != label)
        fn = sum(matrix[label][predicted] for predicted in classes if predicted != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        screen_metrics[label] = {"precision": precision, "recall": recall,
                                 "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
                                 "support": sum(matrix[label].values())}
    total_chars = total_words = char_errors = word_errors = 0
    for frame_id, reference in reference_map.items():
        target = unicodedata.normalize("NFC", reference.get("text", ""))
        predicted = unicodedata.normalize("NFC", prediction_map[frame_id].get("text", ""))
        char_errors += edit_distance(target, predicted)
        total_chars += len(target)
        target_words, predicted_words = target.split(), predicted.split()
        word_errors += _sequence_edit_distance(target_words, predicted_words)
        total_words += len(target_words)
    unknown_count = sum(1 for item in prediction_map.values() if item["state"] == ScreenState.UNKNOWN.value)
    count = len(reference_map)
    return {"schema_version": "1.0.0", "annotations_source": annotations_source, "split_name": split_name,
            "sample_count": count,
            "confusion_matrix": matrix, "screen_metrics": screen_metrics,
            "screen_accuracy": sum(matrix[label][label] for label in classes) / count,
            "unknown_count": unknown_count, "unknown_rate": unknown_count / count,
            "cer": char_errors / total_chars if total_chars else None,
            "wer": word_errors / total_words if total_words else None,
            "text_char_errors": char_errors, "text_chars": total_chars,
            "text_word_errors": word_errors, "text_words": total_words,
            "caveat": "Synthetic fixtures validate evaluator code only; human labels must be held out from template calibration."}


def export_review_queue(items: Iterable[dict[str, Any]], destination: str | Path, *, private_root: str | Path) -> dict[str, Any]:
    """Write uncertain OCR rows only below the caller-selected private root; no overwrite."""
    root = Path(private_root).resolve()
    target = Path(destination).resolve()
    if not target.is_relative_to(root) or target.exists():
        raise ValueError("review queue must be written to a new file under the private root")
    safe_items = []
    for item in items:
        if item.get("review_state") not in {None, "unreviewed", "rejected"}:
            raise ValueError("review queue accepts only unreviewed OCR candidates")
        safe_items.append({"intervention_id": f"review-{uuid.uuid4().hex}", "review_state": "unreviewed",
                           "origin": "ocr_candidate", "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                           "candidate": item})
    target.parent.mkdir(parents=True, exist_ok=True)
    content = (json.dumps({"schema_version": "1.0.0", "items": safe_items}, ensure_ascii=False,
                          sort_keys=True, indent=2) + "\n").encode("utf-8")
    target.write_bytes(content)
    return {"path": str(target), "item_count": len(safe_items), "sha256": hashlib.sha256(content).hexdigest(),
            "origin": "ocr_candidate", "human_intervention_required": True}


def append_human_review(path: str | Path, *, intervention_id: str, frame_id: str, reviewer: str,
                        corrected_text: str | None = None, corrected_state: str | None = None,
                        evidence_refs: Sequence[str]) -> dict[str, Any]:
    """Append a versioned human correction; the OCR output remains unchanged."""
    target = Path(path).resolve(strict=True)
    if not target.is_file() or not intervention_id or not frame_id or not reviewer or not evidence_refs:
        raise ValueError("existing review queue, intervention IDs, reviewer, and evidence are required")
    if corrected_text is None and corrected_state is None:
        raise ValueError("a text or screen correction is required")
    if corrected_state is not None and corrected_state not in {state.value for state in ScreenState}:
        raise ValueError("corrected_state is not a supported screen state")
    try:
        queue = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError("review queue is not valid JSON") from error
    candidates = {item["intervention_id"] for item in queue.get("items", [])}
    if intervention_id not in candidates:
        raise ValueError("intervention_id does not exist in this review queue")
    matching = next(item for item in queue["items"] if item["intervention_id"] == intervention_id)
    candidate = matching.get("candidate")
    if not isinstance(candidate, dict) or candidate.get("frame_id") != frame_id:
        raise ValueError("review frame does not match the candidate evidence")
    history_path = target.with_suffix(target.suffix + ".reviews.jsonl")
    prior = history_path.read_text(encoding="utf-8").splitlines() if history_path.exists() else []
    prior_versions = [json.loads(line) for line in prior if line.strip()]
    version = 1 + sum(1 for item in prior_versions if item.get("intervention_id") == intervention_id)
    record = {"schema_version": "1.0.0", "review_id": f"reviewed-{uuid.uuid4().hex}",
              "intervention_id": intervention_id, "version": version, "created_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
              "origin": "human_intervention", "frame_id": frame_id, "reviewer": reviewer,
              "corrected_text": corrected_text, "corrected_state": corrected_state,
              "evidence_refs": list(evidence_refs)}
    with history_path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return record


def import_human_review_export(queue_path: str | Path, reviews_path: str | Path) -> list[dict[str, Any]]:
    """Append an exported desktop review to the private JSONL intervention history."""
    export = json.loads(Path(reviews_path).read_text(encoding="utf-8"))
    if not isinstance(export, dict) or export.get("origin") != "human_intervention" or not isinstance(export.get("reviews"), list):
        raise ValueError("review export does not satisfy the human_intervention contract")
    reviewer = export.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("review export must identify its human reviewer")
    records = []
    for item in export["reviews"]:
        if not isinstance(item, dict) or not isinstance(item.get("evidence_refs"), list):
            raise TypeError("review export contains an invalid intervention")
        records.append(append_human_review(
            queue_path, intervention_id=item.get("intervention_id", ""), frame_id=item.get("frame_id", ""),
            reviewer=reviewer, corrected_text=item.get("corrected_text"),
            corrected_state=item.get("corrected_state"), evidence_refs=item["evidence_refs"],
        ))
    return records


def _validate_rgb(width: int, height: int, pixels: bytes) -> None:
    if (isinstance(width, bool) or not isinstance(width, int) or width <= 0
            or isinstance(height, bool) or not isinstance(height, int) or height <= 0
            or not isinstance(pixels, bytes) or len(pixels) != width * height * 3):
        raise ValueError("data must be tightly packed RGB8 and match positive dimensions")


def _normalized_mae(first: bytes, second: bytes) -> float:
    return sum(abs(a - b) for a, b in zip(first, second, strict=True)) / (255 * len(first))
