"""PG-11 tests are synthetic RGB8 scenes and do not include a game ROM."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.ocr import ScreenClassification, ScreenState
from pokegenesis.png import decode_rgb8_png
from pokegenesis.spatial import (
    CameraShift,
    OccupancyGrid,
    SpatialDetection,
    associate_tracks,
    estimate_camera_shift,
    estimate_tile_grid,
    evaluate_spatial,
    render_spatial_overlay,
    spatial_context_allowed,
    spatial_event,
)


class PG11SpatialTests(unittest.TestCase):
    def test_spatial_context_requires_validated_overworld_screen(self) -> None:
        known = ScreenClassification(ScreenState.OVERWORLD, 0.02, "screen-1", "rgb_template_mae",
                                     "matched_validated_template")
        unknown = ScreenClassification(ScreenState.UNKNOWN, None, None, "rgb_template_mae", "no_calibrated_template")
        dialogue = ScreenClassification(ScreenState.DIALOGUE, 0.02, "screen-2", "rgb_template_mae",
                                        "matched_validated_template")
        self.assertTrue(spatial_context_allowed(known)[0])
        self.assertFalse(spatial_context_allowed(unknown)[0])
        self.assertFalse(spatial_context_allowed(dialogue)[0])

    def test_tile_grid_returns_unknown_on_flat_or_random_scene(self) -> None:
        flat = bytes((0, 0, 0) * (32 * 32))
        result = estimate_tile_grid(32, 32, [("frame-flat", flat)], candidates=(4, 8, 16))
        self.assertEqual(result.status, "unknown")
        self.assertIn(result.reason, {"ambiguous_grid_alignment", "ambiguous_tile_size"})

    def test_tile_grid_reports_candidate_on_repeated_pattern_and_retains_provenance(self) -> None:
        # Expand deterministic color tuples into packed RGB8 and repeat the 8x8 visual patch.
        patch = bytearray()
        for y in range(8):
            for x in range(8):
                patch.extend((x * 11 % 256, y * 17 % 256, (x + y) * 7 % 256))
        pixels = bytearray()
        for y in range(32):
            for x in range(32):
                offset = ((y % 8) * 8 + (x % 8)) * 3
                color = patch[offset:offset + 3]
                if x >= 24 and y >= 24:
                    color = bytes(255 - value for value in color)
                pixels.extend(color)
        result = estimate_tile_grid(32, 32, [("frame-grid", bytes(pixels))], candidates=(8, 16),
                                    minimum_margin=0.01)
        self.assertEqual(result.status, "candidate")
        self.assertEqual(result.tile_size, 8)
        self.assertEqual(result.frame_ids, ("frame-grid",))

    def test_camera_shift_is_separate_and_uniform_scene_is_ambiguous(self) -> None:
        width, height = 16, 12
        previous = bytes((x * 31 + y * 17 + channel * 43) % 256
                         for y in range(height) for x in range(width) for channel in range(3))
        dx, dy = 2, -1
        current = bytearray((0, 0, 0) * (width * height))
        for y in range(height):
            for x in range(width):
                new_x, new_y = x + dx, y + dy
                if 0 <= new_x < width and 0 <= new_y < height:
                    source = (y * width + x) * 3
                    target = (new_y * width + new_x) * 3
                    current[target:target + 3] = previous[source:source + 3]
        shift = estimate_camera_shift(width, height, previous, bytes(current), previous_frame_id="frame-1",
                                      current_frame_id="frame-2", max_dx=3, max_dy=2, minimum_margin=0.001)
        self.assertEqual(shift.status, "candidate")
        self.assertEqual((shift.dx, shift.dy), (dx, dy))
        self.assertIn("not_avatar_motion", shift.reason)
        ambiguous = estimate_camera_shift(width, height, bytes(width * height * 3), bytes(width * height * 3),
                                          previous_frame_id="blank-1", current_frame_id="blank-2",
                                          max_dx=2, max_dy=2)
        self.assertEqual(ambiguous.status, "unknown")

    def test_tracking_corrects_screen_delta_by_camera_and_rejects_ambiguous_match(self) -> None:
        old = [SpatialDetection("frame-1", 1, (10, 10, 4, 4), "appearance-p", "synthetic_fixture", 0.9, True)]
        new = [SpatialDetection("frame-2", 2, (13, 10, 4, 4), "appearance-p", "synthetic_fixture", 0.9, True)]
        camera = CameraShift(2, 0, 0.0, 0.2, "candidate", "synthetic", "frame-1", "frame-2")
        tracked = associate_tracks(old, new, camera=camera)
        self.assertEqual(tracked[0].status, "candidate")
        self.assertEqual(tracked[0].screen_delta, (3, 0))
        self.assertEqual(tracked[0].camera_corrected_delta, (1, 0))
        crowded = associate_tracks(old, [new[0], SpatialDetection("frame-2", 2, (14, 10, 4, 4),
                                                                   "appearance-p", "synthetic_fixture", 0.9, True)],
                                  camera=camera)
        self.assertTrue(any(item.status == "unknown" for item in crowded))

    def test_occupancy_keeps_semantics_unknown_and_hypothesis_evidence_separate(self) -> None:
        grid = OccupancyGrid(2, 2, tile_size=8)
        cell = grid.observe(0, 0, "appearance-a", frame_id="frame-1", confidence=0.8, simulated=True)
        self.assertEqual(cell.semantic_label, "unknown")
        with self.assertRaises(ValueError):
            grid.observe(0, 0, "appearance-a", frame_id="frame-real", confidence=0.8, simulated=False)
        hypothesis = grid.add_obstacle_hypothesis(0, 0, hypothesis_id="hypothesis-1", experiment_id="experiment-1",
                                                   evidence_refs=["blocked-action-1", "alternate-route-1"])
        manifest = grid.to_dict()
        self.assertEqual(hypothesis.semantic_label, "unknown")
        self.assertEqual(manifest["cells"][0]["obstacle_hypothesis_id"], "hypothesis-1")
        self.assertEqual(manifest["obstacle_hypotheses"][0]["status"], "hypothesis_not_confirmed")
        self.assertEqual(manifest["obstacle_hypotheses"][0]["evidence_refs"], ["blocked-action-1", "alternate-route-1"])
        with self.assertRaises(ValueError):
            grid.add_obstacle_hypothesis(1, 1, hypothesis_id="hypothesis-2", experiment_id="experiment-1",
                                         evidence_refs=["frame-1"])

    def test_evaluation_requires_holdout_and_reports_only_declared_metrics(self) -> None:
        references = [{"frame_id": "frame-test", "track_id": "track-1", "x": 10, "y": 4}]
        predictions = [{"frame_id": "frame-test", "track_id": "track-1", "x": 13, "y": 8,
                        "label": "unknown", "simulated": True}]
        metrics = evaluate_spatial(references, predictions, split_name="test", annotations_source="synthetic_fixture",
                                   training_frame_ids=["frame-train"], expected_cell_count=10,
                                   observed_cell_count=4)
        self.assertEqual(metrics["track_accuracy"], 1)
        self.assertEqual(metrics["position_error_mean_px"], 5)
        self.assertEqual(metrics["observed_cell_coverage"], 0.4)
        self.assertTrue(metrics["simulated"])
        with self.assertRaises(ValueError):
            evaluate_spatial(references, predictions, split_name="train", annotations_source="human")
        with self.assertRaises(ValueError):
            evaluate_spatial(references, predictions, split_name="test", annotations_source="human",
                             training_frame_ids=["frame-test"])

    def test_spatial_event_and_overlay_preserve_unknown_and_frame_provenance(self) -> None:
        event = spatial_event(event_type="object_candidate", run_id="run-1", frame_id="frame-1", frame_index=4,
                              payload={"label": "unknown", "appearance_id": "appearance-1"}, simulated=True,
                              timestamp_utc="2026-12-12T12:00:00.000Z")
        self.assertEqual(event["provenance"]["mode"], "VISION_ONLY")
        self.assertTrue(event["provenance"]["simulated"])
        pixels = bytes((0, 0, 0) * 16)
        detection = SpatialDetection("frame-1", 4, (1, 1, 2, 2), "appearance-1", "synthetic_fixture", 0.7, True)
        observation = detection.to_dict()
        self.assertEqual(observation["mode"], "VISION_ONLY")
        self.assertEqual(observation["semantic_label"], "unknown")
        self.assertEqual(observation["evidence_refs"], ["frame-1"])
        rendered = render_spatial_overlay(4, 4, pixels, [detection])
        self.assertEqual(decode_rgb8_png(rendered)[0:2], (4, 4))


if __name__ == "__main__":
    unittest.main()
