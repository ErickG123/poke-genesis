"""Private, provenance-first image dataset registry for PG-09."""

from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import uuid
import zlib
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .isolation import ClosedEpisode
from .png import decode_rgb8_png, encode_rgb8_png
from .vision import (
    ROI,
    FrameObservation,
    difference_hash,
    hamming_distance,
    observe_rgb8,
    write_debug_bundle,
)

SCHEMA_VERSION = "1.0.0"
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")
_SAFE_CLASS = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,79}$")


class DatasetContractError(ValueError):
    """A dataset or annotation violates the closed local contract."""


class DatasetLeakageError(DatasetContractError):
    """A new group would join existing train/validation/test splits."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


class DatasetRegistry:
    """Local dataset registry. The default root is the ignored `.local/datasets`."""

    def __init__(self, dataset_id: str, *, root: str | Path | None = None) -> None:
        if not isinstance(dataset_id, str) or not _SAFE_ID.fullmatch(dataset_id):
            raise DatasetContractError("dataset_id is invalid")
        repo = Path(__file__).resolve().parents[2]
        self.private_root = (Path(root).resolve() if root is not None else repo / ".local" / "datasets").resolve()
        self.path = (self.private_root / dataset_id).resolve()
        if not self.path.is_relative_to(self.private_root):
            raise DatasetContractError("dataset path escapes its configured private root")
        self.dataset_id = dataset_id
        self.manifest_path = self.path / "manifest.json"

    def create(self, *, license_status: str = "unknown", access: str = "private",
               split_seed: str = "pg09-v1", dedup_hamming_threshold: int = 0) -> dict[str, Any]:
        if self.path.exists():
            raise DatasetContractError("dataset already exists; existing artifacts are preserved")
        if license_status not in {"unknown", "user_owned", "permitted", "restricted"}:
            raise DatasetContractError("license_status is unsupported")
        if access != "private":
            raise DatasetContractError("PG-09 permits local private datasets only")
        if not isinstance(split_seed, str) or not split_seed or len(split_seed) > 100:
            raise DatasetContractError("split_seed must be an explicit bounded token")
        if (isinstance(dedup_hamming_threshold, bool) or not isinstance(dedup_hamming_threshold, int)
                or not 0 <= dedup_hamming_threshold <= 64):
            raise DatasetContractError("dedup threshold must be 0..64")
        self.path.mkdir(parents=True, exist_ok=False)
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "dataset_id": self.dataset_id,
            "version": 1,
            "created_at_utc": _utc_now(),
            "license_status": license_status,
            "access": access,
            "storage": "local_private",
            "image_format": "PNG RGB8 plus lossless raw RGB8 bytes",
            "pipeline_version": "pg09-vision-v1",
            "split_policy": {
                "method": "stable-hash-group",
                "seed": split_seed,
                "groups": ["session_id", "checkpoint_id", "variant_id"],
                "fractions": {"train": 0.8, "validation": 0.1, "test": 0.1},
            },
            "dedup": {"exact_sha256": True, "algorithm": "dhash64", "hamming_threshold": dedup_hamming_threshold},
            "frames": [],
            "group_splits": {},
            "lineage": [],
        }
        _atomic_json(self.manifest_path, manifest)
        self._write_card(manifest)
        return manifest

    def _load(self) -> dict[str, Any]:
        if not self.manifest_path.is_file():
            raise DatasetContractError("dataset manifest does not exist")
        try:
            document = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise DatasetContractError("dataset manifest is unreadable") from error
        if (not isinstance(document, dict) or document.get("schema_version") != SCHEMA_VERSION
                or document.get("dataset_id") != self.dataset_id or not isinstance(document.get("frames"), list)
                or not isinstance(document.get("group_splits"), dict)):
            raise DatasetContractError("dataset manifest violates the v1 contract")
        return document

    def register_frame(self, observation: FrameObservation, pixels: bytes, *,
                       group_ids: Mapping[str, str], label: Mapping[str, Any] | None = None,
                       closed_episode: ClosedEpisode | None = None) -> dict[str, Any]:
        manifest = self._load()
        if not isinstance(observation, FrameObservation) or len(pixels) != observation.width * observation.height * 3:
            raise DatasetContractError("observation and RGB bytes do not agree")
        if hashlib.sha256(pixels).hexdigest() != observation.frame_sha256:
            raise DatasetContractError("frame bytes do not match observation SHA-256")
        normalized_groups = _normalize_group_ids(group_ids)
        split = _assign_split(manifest, normalized_groups)
        exact = next((item for item in manifest["frames"] if item["frame_sha256"] == observation.frame_sha256), None)
        if exact is not None:
            if label is not None:
                self.annotate_frame(exact["frame_id"], label, width=observation.width, height=observation.height,
                                    closed_episode=closed_episode)
            return {"status": "DUPLICATE_EXACT", "duplicate_of": exact["frame_id"], "split": exact["split"]}
        dhash = difference_hash(observation.width, observation.height, pixels)
        threshold = manifest["dedup"]["hamming_threshold"]
        if threshold:
            near = next((item for item in manifest["frames"]
                         if hamming_distance(int(item["dhash64"], 16), dhash) <= threshold), None)
            if near is not None:
                return {"status": "DUPLICATE_PERCEPTUAL_CANDIDATE", "duplicate_of": near["frame_id"],
                        "hamming_distance": hamming_distance(int(near["dhash64"], 16), dhash), "split": near["split"]}
        normalized_label = None
        if label is not None:
            prepared = _prepare_label(label, observation.frame_sha256)
            normalized_label = validate_label(prepared, observation.width, observation.height,
                                               closed_episode=closed_episode)
        raw_sha = observation.frame_sha256
        png_bytes = encode_rgb8_png(observation.width, observation.height, pixels)
        png_sha = hashlib.sha256(png_bytes).hexdigest()
        blobs = self.path / "blobs"
        blobs.mkdir(exist_ok=True)
        raw_path = blobs / f"{raw_sha}.rgb"
        png_path = blobs / f"{png_sha}.png"
        if not raw_path.exists():
            with raw_path.open("xb") as stream:
                stream.write(pixels)
        if not png_path.exists():
            with png_path.open("xb") as stream:
                stream.write(png_bytes)
        frame = {
            "frame_id": observation.frame_id,
            "frame_index": observation.frame_index,
            "frame_sha256": raw_sha,
            "png_sha256": png_sha,
            "shape": list(observation.shape),
            "pixel_format": observation.pixel_format,
            "source": observation.source,
            "simulated": observation.simulated,
            "pipeline_version": observation.pipeline_version,
            "transforms": list(observation.transforms),
            "rois": [vars_roi(item) for item in observation.rois],
            "group_ids": normalized_groups,
            "split": split,
            "dhash64": f"{dhash:016x}",
            "label": normalized_label,
            "label_history": ([{"version": 1, "created_at_utc": _utc_now(), "label": normalized_label}]
                              if normalized_label is not None else []),
            "created_at_utc": _utc_now(),
        }
        manifest["frames"].append(frame)
        manifest["group_splits"] = dict(sorted(manifest["group_splits"].items()))
        manifest["lineage"].append({"operation": "frame_registered", "frame_id": frame["frame_id"],
                                    "source": frame["source"], "pipeline_version": frame["pipeline_version"],
                                    "created_at_utc": frame["created_at_utc"]})
        _atomic_json(self.manifest_path, manifest)
        self._write_card(manifest)
        return {"status": "REGISTERED", "frame_id": frame["frame_id"], "split": split,
                "frame_sha256": raw_sha, "png_sha256": png_sha}

    def annotate_frame(self, frame_id: str, label: Mapping[str, Any], *, width: int | None = None,
                       height: int | None = None, closed_episode: ClosedEpisode | None = None) -> dict[str, Any]:
        manifest = self._load()
        frame = next((item for item in manifest["frames"] if item["frame_id"] == frame_id), None)
        if frame is None:
            raise DatasetContractError("frame_id does not exist in this dataset")
        frame_height, frame_width, _channels = frame["shape"]
        if width is not None and width != frame_width or height is not None and height != frame_height:
            raise DatasetContractError("annotation dimensions do not match the original frame")
        prepared = _prepare_label(label, frame["frame_sha256"])
        normalized = validate_label(prepared, frame_width, frame_height, closed_episode=closed_episode)
        history = frame.setdefault("label_history", [])
        version = len(history) + 1
        history.append({"version": version, "created_at_utc": _utc_now(), "label": normalized})
        frame["label"] = normalized
        manifest["lineage"].append({"operation": "label_added", "frame_id": frame_id,
                                    "label_version": version, "origin": normalized["origin"],
                                    "review_state": normalized["review_state"], "created_at_utc": _utc_now()})
        _atomic_json(self.manifest_path, manifest)
        self._write_card(manifest)
        return {"status": "LABEL_APPENDED", "frame_id": frame_id, "label_version": version,
                "review_state": normalized["review_state"]}

    def audit_splits(self) -> dict[str, Any]:
        manifest = self._load()
        violations = []
        observed: dict[str, set[str]] = {}
        for frame in manifest["frames"]:
            for key in frame.get("group_ids", {}):
                observed.setdefault(key, set()).add(frame["split"])
        for key, splits in observed.items():
            if len(splits) != 1 or manifest["group_splits"].get(key) not in splits:
                violations.append({"group_key": key, "splits": sorted(splits)})
        counts = {name: sum(item["split"] == name for item in manifest["frames"])
                  for name in ("train", "validation", "test")}
        return {"status": "PASS" if not violations else "FAIL", "violations": violations,
                "frame_counts": counts, "group_count": len(observed), "dataset_id": self.dataset_id}

    def verify_integrity(self) -> dict[str, Any]:
        manifest = self._load()
        errors = []
        seen_ids: set[str] = set()
        for frame in manifest["frames"]:
            frame_id = frame.get("frame_id")
            if not isinstance(frame_id, str) or frame_id in seen_ids:
                errors.append({"frame_id": frame_id, "error": "duplicate_or_invalid_id"})
                continue
            seen_ids.add(frame_id)
            try:
                raw = (self.path / "blobs" / f"{frame['frame_sha256']}.rgb").read_bytes()
                png = (self.path / "blobs" / f"{frame['png_sha256']}.png").read_bytes()
                height, width, channels = frame["shape"]
                decoded = decode_rgb8_png(png)
                if hashlib.sha256(raw).hexdigest() != frame["frame_sha256"]:
                    raise ValueError("raw_sha256_mismatch")
                if hashlib.sha256(png).hexdigest() != frame["png_sha256"]:
                    raise ValueError("png_sha256_mismatch")
                if channels != 3 or len(raw) != width * height * 3 or decoded != (width, height, raw):
                    raise ValueError("pixel_shape_or_png_mismatch")
                if f"{difference_hash(width, height, raw):016x}" != frame["dhash64"]:
                    raise ValueError("dhash_mismatch")
                if frame["split"] not in {"train", "validation", "test"}:
                    raise ValueError("split_invalid")
            except (OSError, KeyError, TypeError, ValueError, struct.error, zlib.error) as error:
                # Report only a frame ID and error class; never print private paths or image bytes.
                errors.append({"frame_id": frame_id, "error": str(error)[:100]})
        split_audit = self.audit_splits()
        return {"status": "PASS" if not errors and split_audit["status"] == "PASS" else "FAIL",
                "dataset_id": self.dataset_id, "frames_checked": len(seen_ids), "errors": errors,
                "split_audit": split_audit}

    def ingest_png(self, image_path: str | Path, *, group_ids: Mapping[str, str],
                   frame_index: int = 0, frame_id: str | None = None,
                   label: Mapping[str, Any] | None = None) -> dict[str, Any]:
        source = Path(image_path).expanduser().absolute()
        if source.suffix.casefold() != ".png" or not source.is_file() or source.is_symlink():
            raise DatasetContractError("input must be a regular local PNG file")
        for ancestor in source.parents:
            is_junction = getattr(ancestor, "is_junction", None)
            if ancestor.is_symlink() or (is_junction is not None and is_junction()):
                raise DatasetContractError("input path cannot traverse a symlink or junction")
        if source.stat().st_size > 64 * 1024 * 1024:
            raise DatasetContractError("PNG input exceeds the 64 MiB defensive limit")
        try:
            width, height, pixels = decode_rgb8_png(source.read_bytes())
        except (OSError, ValueError) as error:
            raise DatasetContractError("PNG input is invalid or unreadable") from error
        observation = observe_rgb8(frame_index, width, height, pixels, source="imported_image",
                                  simulated=False, frame_id=frame_id,
                                  transforms=({"operation": "decode_png_rgb8", "version": "stdlib-png-v1"},))
        return self.register_frame(observation, pixels, group_ids=group_ids, label=label)

    def preview_frame(self, frame_id: str) -> dict[str, Any]:
        manifest = self._load()
        frame = next((item for item in manifest["frames"] if item["frame_id"] == frame_id), None)
        if frame is None:
            raise DatasetContractError("frame_id does not exist in this dataset")
        raw_path = self.path / "blobs" / f"{frame['frame_sha256']}.rgb"
        pixels = raw_path.read_bytes()
        if hashlib.sha256(pixels).hexdigest() != frame["frame_sha256"]:
            raise DatasetContractError("private raw frame blob failed its SHA-256 check")
        height, width, _channels = frame["shape"]
        rois = tuple(ROI(**item) for item in frame["rois"])
        observation = observe_rgb8(frame["frame_index"], width, height, pixels, source=frame["source"],
                                   simulated=frame["simulated"], transforms=frame["transforms"],
                                   rois=rois, frame_id=frame["frame_id"])
        output = self.path / "debug" / frame["frame_sha256"]
        if output.exists():
            manifest_path = output / "debug-manifest.json"
            try:
                existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
                raise DatasetContractError("existing debug preview is unreadable; it was preserved") from error
            if existing.get("observation", {}).get("frame_sha256") != frame["frame_sha256"]:
                raise DatasetContractError("existing debug preview does not match the source frame")
            return existing
        return write_debug_bundle(output, observation, pixels, zoom=3)

    def export_coco(self, output_dir: str | Path | None = None) -> Path:
        if self.verify_integrity()["status"] != "PASS":
            raise DatasetContractError("dataset integrity or split audit failed; export was not created")
        manifest = self._load()
        destination = (Path(output_dir).resolve() if output_dir is not None else (self.path / "exports" / "coco").resolve())
        if not destination.is_relative_to(self.path):
            raise DatasetContractError("COCO export path must stay inside the private dataset directory")
        destination.mkdir(parents=True, exist_ok=False)
        category_names = sorted({frame["label"]["class_name"] for frame in manifest["frames"]
                                 if frame.get("label") and frame["label"]["class_name"] != "unknown"
                                 and frame["label"]["review_state"] == "reviewed"})
        categories = [{"id": index + 1, "name": name, "supercategory": ""}
                      for index, name in enumerate(category_names)]
        category_ids = {item["name"]: item["id"] for item in categories}
        images, annotations = [], []
        annotation_id = 1
        for image_id, frame in enumerate(manifest["frames"], start=1):
            height, width, _channels = frame["shape"]
            images.append({"id": image_id, "file_name": f"../../blobs/{frame['png_sha256']}.png",
                           "width": width, "height": height, "split": frame["split"],
                           "frame_id": frame["frame_id"], "frame_sha256": frame["frame_sha256"]})
            label = frame.get("label")
            if not label or label["review_state"] != "reviewed" or label["class_name"] == "unknown":
                continue
            for shape in label["shapes"]:
                if shape["type"] == "bbox":
                    x, y, box_width, box_height = shape["bbox"]
                    segmentation: list[list[int]] = []
                    area = box_width * box_height
                else:
                    points = shape["polygon"]
                    xs, ys = [point[0] for point in points], [point[1] for point in points]
                    x, y = min(xs), min(ys)
                    box_width, box_height = max(xs) - x, max(ys) - y
                    segmentation = [[coordinate for point in points for coordinate in point]]
                    area = abs(sum(points[index][0] * points[(index + 1) % len(points)][1]
                                   - points[(index + 1) % len(points)][0] * points[index][1]
                                   for index in range(len(points))) / 2)
                annotations.append({"id": annotation_id, "image_id": image_id,
                                    "category_id": category_ids[label["class_name"]],
                                    "bbox": [x, y, box_width, box_height],
                                    "segmentation": segmentation, "area": area, "iscrowd": 0,
                                    "source": label["origin"], "annotator": label["annotator"],
                                    "confidence": label["confidence"]})
                annotation_id += 1
        coco = {"info": {"dataset_id": self.dataset_id, "version": manifest["version"],
                          "license_status": manifest["license_status"], "access": "private"},
                "licenses": [], "images": images, "annotations": annotations, "categories": categories}
        output = destination / "annotations.json"
        _atomic_json(output, coco)
        return output

    def export_yolo(self, output_dir: str | Path | None = None) -> Path:
        if self.verify_integrity()["status"] != "PASS":
            raise DatasetContractError("dataset integrity or split audit failed; export was not created")
        manifest = self._load()
        if any(frame.get("label") and frame["label"]["review_state"] == "reviewed"
               and any(shape["type"] == "polygon" for shape in frame["label"]["shapes"])
               for frame in manifest["frames"]):
            raise DatasetContractError("YOLO bbox export refuses reviewed polygons instead of silently dropping them")
        destination = (Path(output_dir).resolve() if output_dir is not None else (self.path / "exports" / "yolo").resolve())
        if not destination.is_relative_to(self.path):
            raise DatasetContractError("YOLO export path must stay inside the private dataset directory")
        destination.mkdir(parents=True, exist_ok=False)
        images_dir, labels_dir = destination / "images", destination / "labels"
        images_dir.mkdir(parents=True, exist_ok=True)
        labels_dir.mkdir(parents=True, exist_ok=True)
        classes = sorted({frame["label"]["class_name"] for frame in manifest["frames"]
                          if frame.get("label") and frame["label"]["class_name"] != "unknown"
                          and frame["label"]["review_state"] == "reviewed"})
        class_ids = {name: index for index, name in enumerate(classes)}
        for frame in manifest["frames"]:
            source = self.path / "blobs" / f"{frame['png_sha256']}.png"
            (images_dir / f"{frame['frame_sha256']}.png").write_bytes(source.read_bytes())
            label = frame.get("label")
            rows = []
            if label and label["review_state"] == "reviewed" and label["class_name"] in class_ids:
                height, width, _ = frame["shape"]
                for shape in label["shapes"]:
                    if shape["type"] != "bbox":
                        continue
                    x, y, box_width, box_height = shape["bbox"]
                    rows.append(f"{class_ids[label['class_name']]} {(x + box_width / 2) / width:.8f} "
                                f"{(y + box_height / 2) / height:.8f} {box_width / width:.8f} {box_height / height:.8f}")
            (labels_dir / f"{frame['frame_sha256']}.txt").write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
        yaml = "\n".join((f"path: {destination.as_posix()}", "train: images", "val: images",
                           "test: images", "names:", *[f"  {index}: {name}" for index, name in enumerate(classes)])) + "\n"
        (destination / "dataset.yaml").write_text(yaml, encoding="utf-8")
        _atomic_json(destination / "dataset-metadata.json", {
            "schema_version": SCHEMA_VERSION, "dataset_id": self.dataset_id,
            "license_status": manifest["license_status"], "access": "private",
            "split_manifest": {frame["frame_id"]: frame["split"] for frame in manifest["frames"]},
        })
        return destination

    def _write_card(self, manifest: Mapping[str, Any]) -> None:
        labels = [frame["label"] for frame in manifest["frames"] if frame.get("label")]
        split_counts = {name: sum(frame["split"] == name for frame in manifest["frames"])
                        for name in ("train", "validation", "test")}
        card = [f"# Dataset card — {self.dataset_id}", "", f"- Version: {manifest['version']}",
                f"- License status: {manifest['license_status']}", "- Access: private/local",
                f"- Pipeline: {manifest['pipeline_version']}", f"- Frames registered: {len(manifest['frames'])}",
                f"- Labels: {len(labels)}", f"- Splits: `{json.dumps(split_counts, sort_keys=True)}`",
                f"- Dedup: exact SHA-256 plus dHash64 threshold {manifest['dedup']['hamming_threshold']}",
                "- Raw pixel blobs and previews remain local under this dataset directory.",
                "- Synthetic, reference, observed and oracle provenance must remain distinct.", ""]
        (self.path / "dataset-card.md").write_text("\n".join(card), encoding="utf-8")


def _normalize_group_ids(group_ids: Mapping[str, str]) -> dict[str, str]:
    allowed = {"session_id", "checkpoint_id", "variant_id"}
    if not isinstance(group_ids, Mapping) or not group_ids or set(group_ids) - allowed:
        raise DatasetContractError("split grouping requires session, checkpoint, or variant IDs")
    normalized = {}
    for key, value in group_ids.items():
        if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
            raise DatasetContractError("split group IDs must be non-empty opaque tokens")
        normalized[f"{key}:{value}"] = value
    return normalized


def _assign_split(manifest: dict[str, Any], group_ids: Mapping[str, str]) -> str:
    group_splits = manifest["group_splits"]
    keys = [f"{key.split(':', 1)[0]}:{value}" for key, value in group_ids.items()]
    existing = {group_splits[key] for key in keys if key in group_splits}
    if len(existing) > 1:
        raise DatasetLeakageError("new frame would connect groups assigned to different splits")
    if existing:
        split = next(iter(existing))
    else:
        material = manifest["split_policy"]["seed"] + "|" + "|".join(sorted(keys))
        bucket = int.from_bytes(hashlib.sha256(material.encode("utf-8")).digest()[:4], "big") % 100
        split = "train" if bucket < 80 else "validation" if bucket < 90 else "test"
    for key in keys:
        group_splits[key] = split
    return split


def _prepare_label(label: Mapping[str, Any], frame_sha256: str) -> dict[str, Any]:
    prepared = dict(label)
    prepared.setdefault("evidence_refs", [f"frame:{frame_sha256}"])
    return prepared


def validate_label(label: Mapping[str, Any] | None, width: int, height: int, *,
                   closed_episode: ClosedEpisode | None = None) -> dict[str, Any] | None:
    if label is None:
        return None
    required = {"origin", "annotator", "confidence", "review_state", "class_name", "shapes", "evidence_refs"}
    optional_oracle = {"run_id", "episode_id", "oracle_capture_id"}
    if not isinstance(label, Mapping):
        raise DatasetContractError("label fields do not match the closed v1 contract")
    label_fields = frozenset(label)
    if label_fields not in {frozenset(required), frozenset(required | optional_oracle)}:
        raise DatasetContractError("label fields do not match the closed v1 contract")
    if not isinstance(label["origin"], str) or label["origin"] not in {"manual", "visual", "oracle"}:
        raise DatasetContractError("label origin must be explicit")
    refs = label["evidence_refs"]
    if (not isinstance(refs, list) or not refs or len(refs) > 100
            or any(not isinstance(ref, str) or not ref.strip() or len(ref) > 500 for ref in refs)):
        raise DatasetContractError("label evidence_refs must contain bounded non-empty references")
    if label["origin"] == "oracle":
        if not isinstance(closed_episode, ClosedEpisode):
            raise DatasetContractError("oracle labels require a host-verified closed episode")
        closed_episode.verify()
        if (label.get("run_id") != closed_episode.run_id or label.get("episode_id") != closed_episode.episode_id
                or not isinstance(label.get("oracle_capture_id"), str)
                or not _SAFE_ID.fullmatch(label["oracle_capture_id"])
                or f"oracle:{label['oracle_capture_id']}" not in refs):
            raise DatasetContractError("oracle label provenance does not match the closed episode")
    elif set(label) != required:
        raise DatasetContractError("non-oracle labels cannot carry oracle episode fields")
    if not isinstance(label["annotator"], str) or not label["annotator"].strip() or len(label["annotator"]) > 100:
        raise DatasetContractError("label annotator is required")
    confidence = label["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        raise DatasetContractError("label confidence must be between zero and one")
    if label["review_state"] not in {"unreviewed", "reviewed", "rejected"}:
        raise DatasetContractError("label review_state is unsupported")
    class_name = label["class_name"]
    if not isinstance(class_name, str) or not _SAFE_CLASS.fullmatch(class_name):
        raise DatasetContractError("label class_name must be explicit; use 'unknown' when unsure")
    shapes = label["shapes"]
    if not isinstance(shapes, list) or len(shapes) > 1000:
        raise DatasetContractError("label shapes must be a bounded list")
    normalized_shapes = []
    for shape in shapes:
        if not isinstance(shape, Mapping) or set(shape) not in ({"type", "bbox"}, {"type", "polygon"}):
            raise DatasetContractError("annotation shape must be a bbox or polygon")
        if shape["type"] == "bbox":
            bbox = shape["bbox"]
            if not isinstance(bbox, list) or len(bbox) != 4:
                raise DatasetContractError("bbox must be [x,y,width,height]")
            x, y, box_width, box_height = bbox
            if any(isinstance(value, bool) or not isinstance(value, int) for value in bbox):
                raise DatasetContractError("bbox coordinates must be integers")
            if x < 0 or y < 0 or box_width <= 0 or box_height <= 0 or x + box_width > width or y + box_height > height:
                raise DatasetContractError("bbox must fit within the frame")
            normalized_shapes.append({"type": "bbox", "bbox": list(bbox)})
        elif shape["type"] == "polygon":
            points = shape["polygon"]
            if not isinstance(points, list) or len(points) < 3 or len(points) > 512:
                raise DatasetContractError("polygon must contain 3..512 points")
            normalized = []
            for point in points:
                if (not isinstance(point, list) or len(point) != 2
                        or any(isinstance(value, bool) or not isinstance(value, int) for value in point)
                        or not 0 <= point[0] < width or not 0 <= point[1] < height):
                    raise DatasetContractError("polygon points must be integer pixel coordinates inside the frame")
                normalized.append(point)
            polygon_area_twice = sum(normalized[index][0] * normalized[(index + 1) % len(normalized)][1]
                                     - normalized[(index + 1) % len(normalized)][0] * normalized[index][1]
                                     for index in range(len(normalized)))
            if polygon_area_twice == 0:
                raise DatasetContractError("polygon must enclose a non-zero pixel area")
            normalized_shapes.append({"type": "polygon", "polygon": normalized})
        else:
            raise DatasetContractError("annotation geometry type is unsupported")
    return {"origin": label["origin"], "annotator": label["annotator"].strip(),
            "confidence": float(confidence), "review_state": label["review_state"],
            "class_name": class_name.strip(), "shapes": normalized_shapes,
            "evidence_refs": list(refs),
            **({"run_id": label["run_id"], "episode_id": label["episode_id"],
               "oracle_capture_id": label["oracle_capture_id"]} if label["origin"] == "oracle" else {})}


def vars_roi(roi: Any) -> dict[str, Any]:
    return {"x": roi.x, "y": roi.y, "width": roi.width, "height": roi.height, "roi_id": roi.roi_id}
