"""Synthetic contract tests for PG-13; not evidence of FireRed battle behavior."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.battle import (
    BattleTrace,
    ObservedEncyclopedia,
    estimate_bar_fill,
    evaluate_battle_events,
)
from pokegenesis.ocr import OCRResult, OCRWord, ScreenClassification, ScreenState


class PG13BattleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.trace = BattleTrace("run-synthetic-13", "episode-synthetic-13", "variant-synthetic-13")

    def test_screen_start_requires_validated_template_and_unknown_is_explicit(self) -> None:
        uncalibrated = ScreenClassification(ScreenState.UNKNOWN, None, None, "rgb_template_mae",
                                            "no_calibrated_template")
        event = self.trace.observe_screen(uncalibrated, frame_id="frame-unknown", frame_index=10,
                                          simulated=True)[0]
        self.assertEqual(event["event_type"], "battle_observation_unknown")
        self.assertFalse(self.trace.active)
        battle = ScreenClassification(ScreenState.BATTLE, 0.01, "template-human-reviewed",
                                      "rgb_template_mae", "matched_validated_template")
        started = self.trace.observe_screen(battle, frame_id="frame-battle", frame_index=11,
                                            simulated=True)[0]
        self.assertEqual(started["event_type"], "battle_started")
        self.assertTrue(self.trace.active)
        self.assertEqual(started["provenance"]["mode"], "VISION_ONLY")
        with self.assertRaisesRegex(ValueError, "observe_screen or end"):
            self.trace.record("battle_started", frame_id="frame-forged", frame_index=12,
                              evidence_refs=("frame-forged",), observed_value={"screen_state": "battle"},
                              confidence=None, source="manual", simulated=True)
        ended = self.trace.end(frame_id="frame-end", frame_index=13, result="unknown",
                               evidence_refs=("frame-end",), source="manual", simulated=True)
        self.assertEqual(ended["event_type"], "battle_ended")
        self.assertFalse(self.trace.active)

    def test_trace_preserves_text_per_line_and_does_not_infer_causality(self) -> None:
        self.trace.observe_screen(ScreenClassification(ScreenState.BATTLE, 0.0, "template-1",
                                                       "template", "matched_validated_template"),
                                  frame_id="frame-battle", frame_index=1, simulated=True)
        words = (
            OCRWord("USED", 90.0, (0, 0, 20, 8), (0, 0, 100, 10)),
            OCRWord("TACKLE!", 80.0, (25, 0, 75, 8), (0, 0, 100, 10)),
        )
        result = OCRResult("1.0.0", "frame-text", 2, "a" * 64, True, "synthetic_fixture",
                           "tesseract-cli", "synthetic-test", "eng", 6, words, "USED TACKLE!",
                           "USED TACKLE!", None, "not_detected", 0.1)
        event = self.trace.record_ocr(result)[0]
        self.assertEqual(event["payload"]["observed_value"]["text_raw"], "USED TACKLE!")
        self.assertIsNone(event["payload"]["causal_relation"])
        self.assertEqual(event["frame_id"], "frame-text")
        with self.assertRaisesRegex(ValueError, "nondecreasing"):
            self.trace.record("battle_status_observed", frame_id="frame-old", frame_index=1,
                              evidence_refs=("frame-old",), observed_value={"text": "STATUS"},
                              confidence=0.5, source="visual", simulated=True)

    def test_bar_fill_needs_color_calibration_and_never_returns_exact_hp(self) -> None:
        uncalibrated = estimate_bar_fill(bytes((0, 255, 0, 0, 255, 0)),
                                         filled_rgb=None, empty_rgb=None)
        self.assertEqual(uncalibrated.status, "unknown")
        estimate = estimate_bar_fill(bytes((0, 255, 0, 0, 255, 0, 64, 64, 64, 64, 64, 64)),
                                     filled_rgb=(0, 255, 0), empty_rgb=(64, 64, 64),
                                     calibration_refs=("frame-cal-fill", "frame-cal-empty"))
        self.assertEqual(estimate.status, "candidate")
        self.assertEqual(estimate.fill_ratio, 0.5)
        event = self.trace.observe_hp_bar(frame_id="frame-hp", frame_index=3, side="opponent",
                                          estimate=estimate, evidence_refs=("frame-hp",), simulated=True)
        observed = event["payload"]["observed_value"]
        self.assertEqual(observed["quantity_unit"], "visual_ratio_only")
        self.assertIsNone(observed["hp_exact"])

    def test_bar_rejects_non_contiguous_fill_and_unknown_side(self) -> None:
        estimate = estimate_bar_fill(bytes((0, 255, 0, 64, 64, 64, 0, 255, 0)),
                                     filled_rgb=(0, 255, 0), empty_rgb=(64, 64, 64),
                                     calibration_refs=("frame-filled", "frame-empty"))
        self.assertEqual(estimate.status, "unknown")
        with self.assertRaises(ValueError):
            self.trace.observe_hp_bar(frame_id="frame-hp", frame_index=3, side="enemy-exact",
                                      estimate=estimate, evidence_refs=("frame-hp",), simulated=True)

    def test_encyclopedia_is_append_only_reviewed_and_isolated(self) -> None:
        catalog = ObservedEncyclopedia("run-synthetic-13", "variant-synthetic-13")
        entity = catalog.observe("entity-candidate-1", "move", observed_text="TACKLE!",
                                 frame_id="frame-move", evidence_refs=("frame-move",),
                                 confidence=0.8, source="synthetic_fixture", simulated=True)
        self.assertEqual(entity["identity_status"], "candidate")
        with self.assertRaisesRegex(ValueError, "independent"):
            catalog.review("entity-candidate-1", label="human label",
                           reviewer="reviewer-1", evidence_refs=("frame-move",), simulated=True)
        reviewed = catalog.review("entity-candidate-1", label="human label",
                                  reviewer="reviewer-1", evidence_refs=("review-frame-1",), simulated=True)
        self.assertEqual(reviewed["identity_status"], "reviewed")
        self.assertEqual(len(reviewed["history"]), 2)
        self.assertEqual([event["event_type"] for event in catalog.events],
                         ["battle_entity_observed", "battle_entity_reviewed"])
        self.assertFalse(catalog.to_dict()["reference_query_enabled"])
        with self.assertRaisesRegex(ValueError, "cannot share"):
            catalog.observe("entity-real-1", "creature", observed_text="",
                            frame_id="frame-real", evidence_refs=("frame-real",),
                            confidence=None, source="visual", simulated=False)
        with tempfile.TemporaryDirectory() as directory:
            saved = catalog.save_private(directory)
            self.assertTrue(saved.is_relative_to(Path(directory).resolve()))
            with self.assertRaises(FileExistsError):
                catalog.save_private(directory)

    def test_simulated_and_real_records_cannot_mix_and_hybrid_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BattleTrace("run-1", "episode-1", "variant-1", mode="HYBRID")
        self.trace.record("battle_status_observed", frame_id="frame-synthetic", frame_index=0,
                          evidence_refs=("frame-synthetic",), observed_value={"text": "POISON"},
                          confidence=0.7, source="synthetic_fixture", simulated=True)
        with self.assertRaisesRegex(ValueError, "cannot share"):
            self.trace.record("battle_status_observed", frame_id="frame-real", frame_index=1,
                              evidence_refs=("frame-real",), observed_value={"text": "POISON"},
                              confidence=0.7, source="visual", simulated=False)

    def test_evaluation_reports_event_metrics_and_blocks_training_overlap(self) -> None:
        refs = [{"example_id": "example-1", "event_type": "battle_started", "split": "test",
                 "label_source": "human_post_run"},
                {"example_id": "example-2", "event_type": "unknown", "split": "test",
                 "label_source": "human_post_run"}]
        predictions = [{"example_id": "example-1", "event_type": "battle_started"},
                      {"example_id": "example-2", "event_type": "battle_ended"}]
        result = evaluate_battle_events(refs, predictions, split="test")
        self.assertEqual(result["n"], 2)
        self.assertEqual(result["unknown_count"], 0)
        with self.assertRaisesRegex(ValueError, "overlap"):
            evaluate_battle_events(refs, predictions, split="test", training_ids={"example-1"})
        with self.assertRaisesRegex(ValueError, "split"):
            evaluate_battle_events(refs, predictions, split="training")
        with self.assertRaisesRegex(ValueError, "human post-run"):
            evaluate_battle_events([{"example_id": "example-1", "event_type": "battle_started",
                                     "split": "test", "label_source": "oracle"}],
                                   [{"example_id": "example-1", "event_type": "battle_started"}],
                                   split="test")


if __name__ == "__main__":
    unittest.main()
