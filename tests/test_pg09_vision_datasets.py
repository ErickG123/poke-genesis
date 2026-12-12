"""PG-09 tests use only purpose-made synthetic RGB fixtures."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.datasets import (
    DatasetContractError,
    DatasetLeakageError,
    DatasetRegistry,
)
from pokegenesis.isolation import closed_episode_from_run
from pokegenesis.png import decode_rgb8_png, encode_rgb8_png
from pokegenesis.vision import (
    ROI,
    Detection,
    apply_mask_rgb8,
    crop_rgb8,
    difference_hash,
    difference_rgb8,
    hamming_distance,
    observe_rgb8,
    render_debug_images,
    zoom_nearest_rgb8,
)


class VisionDatasetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pixels = bytes((255, 0, 0, 0, 255, 0,
                             0, 0, 255, 255, 255, 255))

    def observation(self, frame_id: str = "frame-synthetic-001", pixels: bytes | None = None,
                    rois: tuple[ROI, ...] = ()):
        return observe_rgb8(12, 2, 2, pixels or self.pixels, source="synthetic_fixture",
                            simulated=True, frame_id=frame_id, rois=rois,
                            transforms=({"operation": "synthetic_identity", "version": "1"},))

    def test_png_rgb8_encode_decode_round_trip_and_rejects_wrong_length(self) -> None:
        encoded = encode_rgb8_png(2, 2, self.pixels)
        self.assertEqual(decode_rgb8_png(encoded), (2, 2, self.pixels))
        with self.assertRaises(ValueError):
            encode_rgb8_png(2, 2, b"short")

    def test_frame_observation_hash_source_roi_and_transform_are_explicit(self) -> None:
        observation = self.observation(rois=(ROI(0, 0, 1, 2, "left-half"),))
        self.assertEqual(observation.frame_sha256, hashlib.sha256(self.pixels).hexdigest())
        self.assertEqual(observation.shape, (2, 2, 3))
        self.assertEqual(observation.pixel_format, "RGB8")
        self.assertTrue(observation.simulated)
        self.assertEqual(observation.to_dict()["pipeline_version"], "pg09-vision-v1")
        with self.assertRaises(ValueError):
            self.observation(rois=(ROI(1, 1, 2, 2),))
        with self.assertRaises(ValueError):
            observe_rgb8(0, 2, 2, self.pixels, source="oracle", simulated=False)

    def test_crop_and_integer_zoom_preserve_exact_rgb_pixels(self) -> None:
        width, height, crop = crop_rgb8(2, 2, self.pixels, ROI(1, 0, 1, 2))
        self.assertEqual((width, height), (1, 2))
        self.assertEqual(crop, self.pixels[3:6] + self.pixels[9:12])
        zoom_width, zoom_height, zoom = zoom_nearest_rgb8(2, 2, self.pixels, 2)
        self.assertEqual((zoom_width, zoom_height), (4, 4))
        self.assertEqual(zoom[:6], self.pixels[:3] * 2)
        self.assertEqual(zoom[12:18], self.pixels[:3] * 2)
        with self.assertRaises(ValueError):
            zoom_nearest_rgb8(2, 2, self.pixels, 2.5)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            zoom_nearest_rgb8(320, 240, bytes(320 * 240 * 3), 8)
        with self.assertRaises(ValueError):
            encode_rgb8_png(4097, 4096, b"")

    def test_mask_difference_and_dhash_are_bounded(self) -> None:
        masked = apply_mask_rgb8(2, 2, self.pixels, [True, False, False, True])
        self.assertEqual(masked[3:9], bytes(6))
        changed = bytes([0] * len(self.pixels))
        self.assertEqual(difference_rgb8(2, 2, self.pixels, changed), self.pixels)
        first_hash = difference_hash(2, 2, self.pixels)
        self.assertEqual(hamming_distance(first_hash, first_hash), 0)
        with self.assertRaises(ValueError):
            apply_mask_rgb8(2, 2, self.pixels, [True])

    def test_vision_debugger_emits_native_zoom_overlay_mask_and_difference(self) -> None:
        images = render_debug_images(2, 2, self.pixels, zoom=2,
                                     rois=(ROI(0, 0, 2, 2, "all"),),
                                     detections=(Detection(0, 0, 1, 1, confidence=0.4),),
                                     mask=[True, False, False, True], comparison_pixels=bytes(12))
        self.assertEqual(set(images), {"native", "zoom_nearest", "overlay", "mask", "difference"})
        self.assertEqual(decode_rgb8_png(images["native"]), (2, 2, self.pixels))
        self.assertEqual(decode_rgb8_png(images["zoom_nearest"])[0:2], (4, 4))
        overlay = decode_rgb8_png(images["overlay"])[2]
        self.assertEqual(tuple(overlay[:3]), (255, 64, 64))  # unreviewed detection stays unknown
        self.assertEqual(tuple(overlay[3:6]), (0, 255, 255))  # ROI border

    def test_dataset_ingest_provenance_exact_dedup_and_group_split(self) -> None:
        registry = DatasetRegistry("dataset-synthetic", root=self.root / "private")
        registry.create(dedup_hamming_threshold=0)
        label = {"origin": "manual", "annotator": "annotator-test", "confidence": 0.75,
                 "review_state": "unreviewed", "class_name": "unknown", "shapes": []}
        first = registry.register_frame(self.observation(), self.pixels,
                                        group_ids={"session_id": "session-synthetic", "variant_id": "variant-test"},
                                        label=label)
        duplicate = registry.register_frame(self.observation("frame-synthetic-duplicate"), self.pixels,
                                            group_ids={"session_id": "session-synthetic"})
        self.assertEqual(first["status"], "REGISTERED")
        self.assertEqual(duplicate["status"], "DUPLICATE_EXACT")
        self.assertEqual(registry.audit_splits()["status"], "PASS")
        manifest = json.loads(registry.manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["frames"]), 1)
        self.assertEqual(manifest["frames"][0]["label"]["class_name"], "unknown")
        self.assertEqual(manifest["frames"][0]["label_history"][0]["label"]["origin"], "manual")
        self.assertTrue((registry.path / "dataset-card.md").is_file())

    def test_perceptual_dedup_only_marks_candidate_and_preserves_source(self) -> None:
        registry = DatasetRegistry("dataset-dhash", root=self.root / "private")
        registry.create(dedup_hamming_threshold=64)
        registry.register_frame(self.observation(), self.pixels, group_ids={"session_id": "session-dhash-1"})
        changed = bytes(value ^ 1 for value in self.pixels)
        result = registry.register_frame(self.observation("frame-dhash-2", changed), changed,
                                         group_ids={"session_id": "session-dhash-2"})
        self.assertEqual(result["status"], "DUPLICATE_PERCEPTUAL_CANDIDATE")
        self.assertEqual(len(registry._load()["frames"]), 1)

    def test_manual_annotation_review_is_append_only_and_bbox_is_inside_frame(self) -> None:
        registry = DatasetRegistry("dataset-labels", root=self.root / "private")
        registry.create()
        registry.register_frame(self.observation(), self.pixels, group_ids={"session_id": "session-label"})
        first = registry.annotate_frame("frame-synthetic-001", {
            "origin": "manual", "annotator": "reviewer", "confidence": 1.0,
            "review_state": "unreviewed", "class_name": "player",
            "shapes": [{"type": "bbox", "bbox": [0, 0, 1, 2]}],
        })
        second = registry.annotate_frame("frame-synthetic-001", {
            "origin": "manual", "annotator": "reviewer-2", "confidence": 1.0,
            "review_state": "reviewed", "class_name": "player",
            "shapes": [{"type": "bbox", "bbox": [0, 0, 1, 2]}],
        })
        self.assertEqual((first["label_version"], second["label_version"]), (1, 2))
        frame = registry._load()["frames"][0]
        self.assertEqual(len(frame["label_history"]), 2)
        self.assertEqual(frame["label"]["review_state"], "reviewed")
        with self.assertRaises(DatasetContractError):
            registry.annotate_frame("frame-synthetic-001", {
                "origin": "manual", "annotator": "bad", "confidence": 1.0,
                "review_state": "reviewed", "class_name": "player",
                "shapes": [{"type": "bbox", "bbox": [1, 1, 2, 2]}],
            })

    def test_oracle_label_requires_closed_episode_and_capture_provenance(self) -> None:
        registry = DatasetRegistry("dataset-oracle-label", root=self.root / "private")
        registry.create()
        registry.register_frame(self.observation(), self.pixels, group_ids={"session_id": "session-oracle-label"})
        label = {"origin": "oracle", "annotator": "evaluator", "confidence": 1.0,
                 "review_state": "reviewed", "class_name": "player", "shapes": [],
                 "run_id": "run-oracle-label", "episode_id": "episode-oracle-label",
                 "oracle_capture_id": "oracle-capture-synthetic",
                 "evidence_refs": ["oracle:oracle-capture-synthetic"]}
        with self.assertRaises(DatasetContractError):
            registry.annotate_frame("frame-synthetic-001", label)
        run_dir = self.root / "closed-episode"
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(json.dumps({
            "status": "COMPLETED", "run_id": "run-oracle-label", "session_id": "episode-oracle-label",
            "access_control": {"valid_for_benchmark": True, "session_mode": "agent"},
        }), encoding="utf-8")
        closed_episode = closed_episode_from_run(run_dir)
        result = registry.annotate_frame("frame-synthetic-001", label, closed_episode=closed_episode)
        self.assertEqual(result["review_state"], "reviewed")

    def test_dataset_preview_and_coco_yolo_exports_stay_private_and_no_overwrite(self) -> None:
        registry = DatasetRegistry("dataset-export", root=self.root / "private")
        registry.create(license_status="user_owned")
        registry.register_frame(self.observation(rois=(ROI(0, 0, 1, 2, "left"),)), self.pixels,
                                group_ids={"session_id": "session-export"},
                                label={"origin": "manual", "annotator": "reviewer", "confidence": 1.0,
                                       "review_state": "reviewed", "class_name": "player",
                                       "shapes": [{"type": "bbox", "bbox": [0, 0, 1, 2]}]})
        preview = registry.preview_frame("frame-synthetic-001")
        debug = registry.path / "debug" / hashlib.sha256(self.pixels).hexdigest()
        self.assertEqual(preview["render_kind"], "local_debug_only")
        self.assertTrue((debug / "native.png").is_file())
        coco_path = registry.export_coco()
        coco = json.loads(coco_path.read_text(encoding="utf-8"))
        self.assertEqual(coco["info"]["access"], "private")
        self.assertEqual(coco["annotations"][0]["bbox"], [0, 0, 1, 2])
        with self.assertRaises(FileExistsError):
            registry.export_coco()
        yolo_path = registry.export_yolo()
        self.assertTrue((yolo_path / "dataset.yaml").is_file())
        with self.assertRaises(DatasetContractError):
            registry.export_yolo(self.root / "outside")

    def test_coco_preserves_polygon_and_yolo_refuses_lossy_polygon_export(self) -> None:
        registry = DatasetRegistry("dataset-polygon", root=self.root / "private")
        registry.create()
        registry.register_frame(self.observation(), self.pixels, group_ids={"session_id": "session-polygon"},
                                label={"origin": "manual", "annotator": "reviewer", "confidence": 1.0,
                                       "review_state": "reviewed", "class_name": "object",
                                       "shapes": [{"type": "polygon", "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]]}]})
        coco = json.loads(registry.export_coco().read_text(encoding="utf-8"))
        self.assertEqual(coco["annotations"][0]["segmentation"], [[0, 0, 1, 0, 1, 1, 0, 1]])
        with self.assertRaises(DatasetContractError):
            registry.export_yolo()

    def test_integrity_detects_corrupt_blob_and_blocks_exports_without_repair(self) -> None:
        registry = DatasetRegistry("dataset-corrupt", root=self.root / "private")
        registry.create()
        registry.register_frame(self.observation(), self.pixels, group_ids={"session_id": "session-corrupt"})
        self.assertEqual(registry.verify_integrity()["status"], "PASS")
        raw_path = registry.path / "blobs" / f"{hashlib.sha256(self.pixels).hexdigest()}.rgb"
        raw_path.write_bytes(b"corrupted fixture")
        self.assertEqual(registry.verify_integrity()["status"], "FAIL")
        with self.assertRaises(DatasetContractError):
            registry.export_coco()
        self.assertFalse((registry.path / "exports" / "coco").exists())
        self.assertEqual(raw_path.read_bytes(), b"corrupted fixture")

    def test_group_split_conflicts_reject_cross_split_linkage(self) -> None:
        registry = DatasetRegistry("dataset-leak", root=self.root / "private")
        registry.create()
        manifest = registry._load()
        manifest["group_splits"] = {"session_id:session-a": "train", "variant_id:variant-b": "test"}
        from pokegenesis.datasets import _atomic_json
        _atomic_json(registry.manifest_path, manifest)
        with self.assertRaises(DatasetLeakageError):
            registry.register_frame(self.observation(), self.pixels,
                                    group_ids={"session_id": "session-a", "variant_id": "variant-b"})

    def test_png_import_rejects_corruption_and_missing_split_provenance(self) -> None:
        registry = DatasetRegistry("dataset-import", root=self.root / "private")
        registry.create()
        corrupt = self.root / "corrupt.png"
        corrupt.write_bytes(b"not a PNG")
        with self.assertRaises(DatasetContractError):
            registry.ingest_png(corrupt, group_ids={"session_id": "session-import"})
        valid = self.root / "valid.png"
        valid.write_bytes(encode_rgb8_png(2, 2, self.pixels))
        with self.assertRaises(DatasetContractError):
            registry.ingest_png(valid, group_ids={})
        imported = registry.ingest_png(valid, group_ids={"session_id": "session-import"})
        self.assertEqual(imported["status"], "REGISTERED")
        frame = registry._load()["frames"][0]
        self.assertEqual(frame["source"], "imported_image")
        self.assertFalse(frame["simulated"])


if __name__ == "__main__":
    unittest.main()
