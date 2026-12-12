"""Reproducible RGB8 observations and a small, dependency-free vision debugger."""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .emulator import RGBFrame
from .png import encode_rgb8_png

PIPELINE_VERSION = "pg09-vision-v1"
PIXEL_FORMAT = "RGB8"
MAX_DEBUG_PIXELS = 4_194_304
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


@dataclass(frozen=True, slots=True)
class ROI:
    x: int
    y: int
    width: int
    height: int
    roi_id: str = "roi"


@dataclass(frozen=True, slots=True)
class Detection:
    x: int
    y: int
    width: int
    height: int
    class_name: str = "unknown"
    confidence: float | None = None
    source: str = "unreviewed"


@dataclass(frozen=True, slots=True)
class FrameObservation:
    schema_version: str
    frame_id: str
    frame_index: int
    frame_sha256: str
    width: int
    height: int
    channels: int
    pixel_format: str
    source: str
    simulated: bool
    transforms: tuple[Mapping[str, Any], ...]
    rois: tuple[ROI, ...]
    pipeline_version: str

    @property
    def shape(self) -> tuple[int, int, int]:
        return self.height, self.width, self.channels

    def to_dict(self) -> dict[str, Any]:
        return {
            **{key: value for key, value in asdict(self).items() if key != "rois"},
            "shape": list(self.shape),
            "rois": [asdict(roi) for roi in self.rois],
        }


def _validate_rect(x: int, y: int, width: int, height: int, frame_width: int,
                   frame_height: int, label: str) -> None:
    values = (x, y, width, height)
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        raise ValueError(f"{label} coordinates must be integers")
    if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > frame_width or y + height > frame_height:
        raise ValueError(f"{label} must fit within the frame bounds")


def observe_rgb8(frame_index: int, width: int, height: int, pixels: bytes, *, source: str,
                 simulated: bool, transforms: Sequence[Mapping[str, Any]] = (),
                 rois: Sequence[ROI] = (), frame_id: str | None = None) -> FrameObservation:
    if isinstance(frame_index, bool) or not isinstance(frame_index, int) or frame_index < 0:
        raise ValueError("frame_index must be a non-negative integer")
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        raise ValueError("frame width must be a positive integer")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        raise ValueError("frame height must be a positive integer")
    if not isinstance(pixels, bytes):
        raise TypeError("pixels must be packed RGB8 bytes")
    if len(pixels) != width * height * 3:
        raise ValueError("pixel length must match tightly packed RGB8 dimensions")
    if source not in {"manual_emulator", "agent_emulator", "imported_image", "synthetic_fixture"}:
        raise ValueError("frame source is not in the provenance allowlist")
    if not isinstance(simulated, bool):
        raise TypeError("simulated must be explicit")
    identifier = frame_id or f"frame-{uuid.uuid4().hex}"
    if not _SAFE_ID.fullmatch(identifier):
        raise ValueError("frame_id is invalid")
    normalized_rois = tuple(rois)
    for roi in normalized_rois:
        if not isinstance(roi, ROI) or not _SAFE_ID.fullmatch(roi.roi_id):
            raise ValueError("ROI entry is invalid")
        _validate_rect(roi.x, roi.y, roi.width, roi.height, width, height, "ROI")
    if len(transforms) > 32 or any(not isinstance(item, Mapping) for item in transforms):
        raise ValueError("transforms must be a bounded list of objects")
    normalized_transforms = tuple(dict(item) for item in transforms)
    return FrameObservation(
        "1.0.0", identifier, frame_index, hashlib.sha256(pixels).hexdigest(), width, height,
        3, PIXEL_FORMAT, source, simulated, normalized_transforms, normalized_rois, PIPELINE_VERSION,
    )


def observe_frame(frame: RGBFrame, *, source: str, rois: Sequence[ROI] = ()) -> FrameObservation:
    if not isinstance(frame, RGBFrame):
        raise TypeError("frame must satisfy the RGBFrame contract")
    return observe_rgb8(frame.frame_index, frame.width, frame.height, frame.pixels,
                        source=source, simulated=frame.simulated, rois=rois)


def crop_rgb8(width: int, height: int, pixels: bytes, roi: ROI) -> tuple[int, int, bytes]:
    _validate_rgb(width, height, pixels)
    _validate_rect(roi.x, roi.y, roi.width, roi.height, width, height, "crop ROI")
    result = bytearray(roi.width * roi.height * 3)
    for row in range(roi.height):
        source = ((roi.y + row) * width + roi.x) * 3
        target = row * roi.width * 3
        result[target:target + roi.width * 3] = pixels[source:source + roi.width * 3]
    return roi.width, roi.height, bytes(result)


def zoom_nearest_rgb8(width: int, height: int, pixels: bytes, scale: int = 3) -> tuple[int, int, bytes]:
    _validate_rgb(width, height, pixels)
    if isinstance(scale, bool) or not isinstance(scale, int) or not 1 <= scale <= 8:
        raise ValueError("nearest-neighbor zoom scale must be an integer from 1 to 8")
    output_width, output_height = width * scale, height * scale
    if output_width * output_height > MAX_DEBUG_PIXELS:
        raise ValueError("nearest-neighbor debug image exceeds the 4-megapixel safety limit")
    result = bytearray(output_width * output_height * 3)
    for y in range(output_height):
        source_y = y // scale
        for x in range(output_width):
            source = (source_y * width + x // scale) * 3
            target = (y * output_width + x) * 3
            result[target:target + 3] = pixels[source:source + 3]
    return output_width, output_height, bytes(result)


def difference_rgb8(width: int, height: int, first: bytes, second: bytes) -> bytes:
    _validate_rgb(width, height, first)
    _validate_rgb(width, height, second)
    return bytes(abs(left - right) for left, right in zip(first, second, strict=True))


def apply_mask_rgb8(width: int, height: int, pixels: bytes, mask: Sequence[bool]) -> bytes:
    _validate_rgb(width, height, pixels)
    if len(mask) != width * height or any(not isinstance(value, bool) for value in mask):
        raise ValueError("mask must contain one boolean per pixel")
    result = bytearray(pixels)
    for index, keep in enumerate(mask):
        if not keep:
            result[index * 3:index * 3 + 3] = b"\x00\x00\x00"
    return bytes(result)


def difference_hash(width: int, height: int, pixels: bytes) -> int:
    """64-bit difference hash; nearest sample, no interpolation."""
    _validate_rgb(width, height, pixels)
    reduced: list[int] = []
    for y in range(8):
        source_y = min(height - 1, (2 * y + 1) * height // 16)
        for x in range(9):
            source_x = min(width - 1, (2 * x + 1) * width // 18)
            offset = (source_y * width + source_x) * 3
            r, g, b = pixels[offset:offset + 3]
            reduced.append((299 * r + 587 * g + 114 * b) // 1000)
    result = 0
    for row in range(8):
        for col in range(8):
            index = row * 9 + col
            result = (result << 1) | int(reduced[index] > reduced[index + 1])
    return result


def hamming_distance(first: int, second: int) -> int:
    if any(isinstance(item, bool) or not isinstance(item, int) or not 0 <= item < (1 << 64)
           for item in (first, second)):
        raise ValueError("difference hashes must be unsigned 64-bit integers")
    return (first ^ second).bit_count()


def benchmark_synthetic_pipeline(width: int, height: int, pixels: bytes, *, iterations: int = 100) -> dict[str, Any]:
    """Measure local transform/hash/PNG throughput on caller-provided fixture bytes."""
    _validate_rgb(width, height, pixels)
    if isinstance(iterations, bool) or not isinstance(iterations, int) or not 1 <= iterations <= 100_000:
        raise ValueError("iterations must be between 1 and 100000")
    start = time.perf_counter_ns()
    for index in range(iterations):
        observe_rgb8(index, width, height, pixels, source="synthetic_fixture", simulated=True)
        difference_hash(width, height, pixels)
        encode_rgb8_png(width, height, pixels)
    elapsed_ns = time.perf_counter_ns() - start
    seconds = elapsed_ns / 1_000_000_000
    return {"execution_kind": "synthetic_microbenchmark", "simulated": True,
            "pipeline_version": PIPELINE_VERSION, "iterations": iterations,
            "frame_shape": [height, width, 3], "elapsed_ms": elapsed_ns / 1_000_000,
            "frames_per_second": iterations / seconds if seconds else None,
            "operations": ["sha256", "dhash64", "png_rgb8_encode"]}


def render_debug_images(width: int, height: int, pixels: bytes, *, zoom: int = 3,
                        rois: Sequence[ROI] = (), detections: Sequence[Detection] = (),
                        mask: Sequence[bool] | None = None,
                        comparison_pixels: bytes | None = None) -> dict[str, bytes]:
    """Build native, integer-zoom, overlay, optional mask and difference PNG views."""
    _validate_rgb(width, height, pixels)
    native = encode_rgb8_png(width, height, pixels)
    zoom_width, zoom_height, zoom_pixels = zoom_nearest_rgb8(width, height, pixels, zoom)
    overlay = bytearray(pixels)
    metadata_detections = []
    for roi in rois:
        _validate_rect(roi.x, roi.y, roi.width, roi.height, width, height, "ROI")
        _draw_rect(overlay, width, height, roi.x, roi.y, roi.width, roi.height, (0, 255, 255))
    for detection in detections:
        _validate_rect(detection.x, detection.y, detection.width, detection.height, width, height, "detection")
        if detection.class_name != "unknown" and (not isinstance(detection.class_name, str) or not detection.class_name):
            raise ValueError("unreviewed detection class must remain 'unknown'")
        if detection.confidence is not None and (not math.isfinite(detection.confidence)
                or not 0 <= detection.confidence <= 1):
            raise ValueError("detection confidence must be between 0 and 1")
        if detection.source not in {"unreviewed", "manual", "visual", "oracle"}:
            raise ValueError("detection source is not supported")
        color = (255, 64, 64) if detection.class_name == "unknown" else (64, 255, 64)
        _draw_rect(overlay, width, height, detection.x, detection.y, detection.width, detection.height, color)
        metadata_detections.append(asdict(detection))
    images = {
        "native": native,
        "zoom_nearest": encode_rgb8_png(zoom_width, zoom_height, zoom_pixels),
        "overlay": encode_rgb8_png(width, height, bytes(overlay)),
    }
    if mask is not None:
        images["mask"] = encode_rgb8_png(width, height, apply_mask_rgb8(width, height, pixels, mask))
    if comparison_pixels is not None:
        images["difference"] = encode_rgb8_png(width, height, difference_rgb8(width, height, pixels, comparison_pixels))
    return images


def write_debug_bundle(output_dir: str | Path, observation: FrameObservation, pixels: bytes, **options: Any) -> dict[str, Any]:
    destination = Path(output_dir).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    detections = options.get("detections", ())
    images = render_debug_images(observation.width, observation.height, pixels, rois=observation.rois, **options)
    hashes = {}
    for name, png_bytes in images.items():
        path = destination / f"{name}.png"
        path.write_bytes(png_bytes)
        hashes[name] = hashlib.sha256(png_bytes).hexdigest()
    metadata = {"schema_version": "1.0.0", "observation": observation.to_dict(),
                "debug_images_sha256": hashes, "detections": [asdict(item) for item in detections],
                "render_kind": "local_debug_only"}
    (destination / "debug-manifest.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return metadata


def _draw_rect(pixels: bytearray, width: int, height: int, x: int, y: int,
               box_width: int, box_height: int, color: tuple[int, int, int]) -> None:
    x2, y2 = x + box_width - 1, y + box_height - 1
    for px in range(x, x2 + 1):
        _set_pixel(pixels, width, px, y, color)
        _set_pixel(pixels, width, px, y2, color)
    for py in range(y, y2 + 1):
        _set_pixel(pixels, width, x, py, color)
        _set_pixel(pixels, width, x2, py, color)


def _set_pixel(pixels: bytearray, width: int, x: int, y: int, color: tuple[int, int, int]) -> None:
    offset = (y * width + x) * 3
    pixels[offset:offset + 3] = bytes(color)


def _validate_rgb(width: int, height: int, pixels: bytes) -> None:
    if (isinstance(width, bool) or not isinstance(width, int) or width <= 0
            or isinstance(height, bool) or not isinstance(height, int) or height <= 0
            or not isinstance(pixels, bytes) or len(pixels) != width * height * 3):
        raise ValueError("data must be tightly packed RGB8 and match positive dimensions")
