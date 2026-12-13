#!/usr/bin/env python3
"""Compare the PG-09 RGB8 decoder/debug operations with local OpenCV on explicit PNGs."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import time
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.png import decode_rgb8_png
from pokegenesis.vision import ROI, zoom_nearest_rgb8


def measure(operation: Callable[[], object], iterations: int) -> dict[str, int | float]:
    for _ in range(5):
        operation()
    samples = []
    for _ in range(iterations):
        started = time.perf_counter_ns()
        operation()
        samples.append(time.perf_counter_ns() - started)
    return {"iterations": iterations, "median_ns": statistics.median(samples),
            "p95_ns": sorted(samples)[int((len(samples) - 1) * 0.95)]}


def compare(path: Path, iterations: int) -> dict[str, object]:
    png = path.read_bytes()
    width, height, project_rgb = decode_rgb8_png(png)
    cv_bgr = cv2.imdecode(np.frombuffer(png, dtype=np.uint8), cv2.IMREAD_COLOR)
    if cv_bgr is None:
        raise ValueError(f"OpenCV could not decode {path.name}")
    cv_rgb = cv2.cvtColor(cv_bgr, cv2.COLOR_BGR2RGB)
    if cv_rgb.shape != (height, width, 3):
        raise ValueError(f"dimension mismatch for {path.name}")
    cv_rgb_bytes = cv_rgb.tobytes()
    if project_rgb != cv_rgb_bytes:
        raise ValueError(f"RGB decode mismatch for {path.name}")

    project_zoom = zoom_nearest_rgb8(width, height, project_rgb, scale=3)
    cv_zoom = cv2.resize(cv_rgb, (width * 3, height * 3), interpolation=cv2.INTER_NEAREST)
    if project_zoom != (width * 3, height * 3, cv_zoom.tobytes()):
        raise ValueError(f"nearest-neighbor zoom mismatch for {path.name}")

    roi = ROI(10, 10, width - 20, height - 20)
    project_crop = (roi.width, roi.height,
                    b"".join(project_rgb[((roi.y + row) * width + roi.x) * 3:
                                        ((roi.y + row) * width + roi.x + roi.width) * 3]
                             for row in range(roi.height)))
    cv_crop = cv_rgb[roi.y:roi.y + roi.height, roi.x:roi.x + roi.width]
    if project_crop != (cv_crop.shape[1], cv_crop.shape[0], cv_crop.tobytes()):
        raise ValueError(f"crop mismatch for {path.name}")

    return {
        "filename": path.name,
        "input_sha256": hashlib.sha256(png).hexdigest(),
        "rgb_sha256": hashlib.sha256(project_rgb).hexdigest(),
        "shape": [height, width, 3],
        "pixel_format": "RGB8",
        "decode_exact_match": True,
        "nearest_zoom_3x_exact_match": True,
        "crop_10_10_inner_exact_match": True,
        "timings": {
            "project_png_decode": measure(lambda: decode_rgb8_png(png), iterations),
            "opencv_png_decode_plus_bgr_to_rgb": measure(
                lambda: cv2.cvtColor(cv2.imdecode(np.frombuffer(png, dtype=np.uint8), cv2.IMREAD_COLOR),
                                     cv2.COLOR_BGR2RGB), iterations),
            "project_nearest_zoom_3x": measure(
                lambda: zoom_nearest_rgb8(width, height, project_rgb, scale=3), iterations),
            "opencv_nearest_zoom_3x": measure(
                lambda: cv2.resize(cv_rgb, (width * 3, height * 3), interpolation=cv2.INTER_NEAREST),
                iterations),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path, help="explicit local PNG paths")
    parser.add_argument("--output", required=True, type=Path, help="private JSON report path")
    parser.add_argument("--iterations", type=int, default=50)
    args = parser.parse_args()
    if not 1 <= args.iterations <= 10_000:
        parser.error("--iterations must be between 1 and 10000")
    results = [compare(path.expanduser().resolve(strict=True), args.iterations) for path in args.images]
    report = {
        "protocol": "PG-09 local functional parity and per-operation timing",
        "simulated": False,
        "opencv_version": cv2.__version__,
        "numpy_version": np.__version__,
        "iterations_per_operation": args.iterations,
        "warmup_iterations_per_operation": 5,
        "results": results,
        "limitations": [
            "Only the explicitly supplied two 240x160 title-screen PNGs were measured.",
            "Timings are local diagnostics, not general throughput or detector performance.",
            "No labels, model, training, gameplay transition, or accuracy claim is produced.",
        ],
    }
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "opencv_version": cv2.__version__,
                      "images_compared": len(results), "output": str(output),
                      "all_exact_matches": all(item["decode_exact_match"] and
                                                item["nearest_zoom_3x_exact_match"] and
                                                item["crop_10_10_inner_exact_match"] for item in results)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
