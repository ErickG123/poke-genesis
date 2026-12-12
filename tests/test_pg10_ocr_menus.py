"""PG-10 contract tests use purpose-made synthetic RGB/TSV fixtures."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.ocr import (
    CursorObservation,
    OCRResult,
    ScreenClassification,
    ScreenState,
    ScreenTemplate,
    append_human_review,
    classify_screen,
    edit_distance,
    evaluate_ocr,
    export_review_queue,
    import_human_review_export,
    parse_tesseract_tsv,
    vision_events,
)


class PG10OCRMenuTests(unittest.TestCase):
    def test_catalog_and_uncalibrated_or_empty_template_fail_closed(self) -> None:
        pixels = bytes((20, 40, 60) * 4)
        self.assertEqual({state.value for state in ScreenState}, {
            "boot_title", "overworld", "dialogue", "menu", "party", "bag", "pokedex",
            "battle", "move_selection", "transition", "fade", "unknown",
        })
        self.assertEqual(classify_screen(2, 2, pixels, []).state, ScreenState.UNKNOWN)
        uncalibrated = ScreenTemplate("human-1", ScreenState.MENU, 2, 2, pixels, 0, False, "manual", ("annotation-1",))
        self.assertEqual(classify_screen(2, 2, pixels, [uncalibrated]).reason, "no_calibrated_template")
        with self.assertRaises(ValueError):
            ScreenTemplate("invalid-calibration", ScreenState.MENU, 2, 2, pixels, 0, True,
                           "manual", ("annotation-1",))

    def test_template_mae_matches_only_validated_profile_and_rejects_ambiguity(self) -> None:
        pixels = bytes((20, 40, 60) * 4)
        menu = ScreenTemplate("menu-template", ScreenState.MENU, 2, 2, pixels, 0.02, True,
                              "manual", ("human-annotation-1",), ("calibration-fixture-1",))
        matched = classify_screen(2, 2, pixels, [menu])
        self.assertEqual(matched.state, ScreenState.MENU)
        self.assertEqual(matched.score, 0)
        self.assertEqual(classify_screen(2, 2, bytes((255, 255, 255) * 4), [menu]).state, ScreenState.UNKNOWN)
        dialogue = ScreenTemplate("dialogue-template", ScreenState.DIALOGUE, 2, 2, pixels, 0.02, True,
                                  "visual_review", ("human-annotation-2",), ("calibration-fixture-2",))
        ambiguous = classify_screen(2, 2, pixels, [menu, dialogue])
        self.assertEqual(ambiguous.state, ScreenState.UNKNOWN)
        self.assertTrue(ambiguous.ambiguous)

    def test_tsv_word_confidence_and_boxes_rescale_to_original_roi_coordinates(self) -> None:
        tsv = ("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
               "5\t1\t1\t1\t1\t1\t12\t18\t30\t9\t93.5\tPOKEMON\n"
               "5\t1\t1\t1\t1\t2\t45\t18\t24\t9\t-1\t\n")
        words = parse_tesseract_tsv(tsv, scale=3, offset_x=10, offset_y=20)
        self.assertEqual(len(words), 1)
        self.assertEqual(words[0].bbox, (14, 26, 10, 3))
        self.assertAlmostEqual(words[0].confidence or 0, 0.935)
        with self.assertRaises(ValueError):
            parse_tesseract_tsv("bad header")

    def test_metrics_are_reproducible_and_labels_require_known_source(self) -> None:
        references = [
            {"frame_id": "frame-1", "state": "menu", "text": "POKEMON BAG"},
            {"frame_id": "frame-2", "state": "dialogue", "text": "HELLO"},
        ]
        predictions = [
            {"frame_id": "frame-1", "state": "unknown", "text": "POKEMON BAG"},
            {"frame_id": "frame-2", "state": "dialogue", "text": "HELLO"},
        ]
        result = evaluate_ocr(references, predictions, annotations_source="synthetic_fixture", split_name="test")
        self.assertEqual(result["sample_count"], 2)
        self.assertEqual(result["unknown_count"], 1)
        self.assertEqual(result["cer"], 0)
        self.assertEqual(result["wer"], 0)
        self.assertEqual(result["confusion_matrix"]["menu"]["unknown"], 1)
        word_error = evaluate_ocr([{"frame_id": "one", "state": "unknown", "text": "POKEMON BAG"}],
                                  [{"frame_id": "one", "state": "unknown", "text": "POKEMON"}],
                                  annotations_source="synthetic_fixture", split_name="test")
        self.assertEqual(word_error["wer"], 0.5)
        with self.assertRaises(ValueError):
            evaluate_ocr(references, predictions, annotations_source="oracle", split_name="test")
        with self.assertRaises(ValueError):
            evaluate_ocr(references, predictions, annotations_source="human", split_name="train")
        with self.assertRaises(ValueError):
            evaluate_ocr(references, predictions, annotations_source="human", split_name="test",
                         template_training_ids=["frame-1"])
        self.assertEqual(edit_distance("POKEMON", "POKEMOM"), 1)

    def test_events_require_evidence_for_cursor_and_do_not_infer_from_ocr(self) -> None:
        current = ScreenClassification(ScreenState.MENU, 0.01, "template-1", "rgb_template_mae", "matched")
        previous = ScreenClassification(ScreenState.MENU, 0.02, "template-1", "rgb_template_mae", "matched")
        without_cursor_evidence = vision_events(run_id="run-1", episode_id="episode-1", frame_id="frame-1",
                                                frame_index=7, previous=previous, current=current)
        self.assertEqual([event["event_type"] for event in without_cursor_evidence], ["text_uncertain"])
        self.assertNotIn("menu_cursor_moved", [event["event_type"] for event in without_cursor_evidence])
        with self.assertRaises(ValueError):
            vision_events(run_id="run-1", episode_id="episode-1", frame_id="frame-2", frame_index=8,
                          current=current, cursor_before=CursorObservation(0, "ocr", "evidence-1"),
                          cursor_after=CursorObservation(1, "ocr", "evidence-2"))
        emitted = vision_events(run_id="run-1", episode_id="episode-1", frame_id="frame-3", frame_index=9,
                                current=current, cursor_before=CursorObservation(0, "manual", "annotation-0"),
                                cursor_after=CursorObservation(1, "visual_tracker", "frame-9"),
                                timestamp_utc="2026-12-12T12:00:00.000Z")
        self.assertEqual(emitted[0]["event_type"], "screen_changed")
        cursor_events = [event for event in emitted if event["event_type"] == "menu_cursor_moved"]
        self.assertEqual(len(cursor_events), 1)
        self.assertEqual(cursor_events[0]["provenance"]["mode"], "VISION_ONLY")

    def test_uncertain_text_emits_event_without_fabricated_dialogue(self) -> None:
        result = OCRResult("1.0.0", "frame-1", 1, "0" * 64, True, "synthetic_fixture",
                           "tesseract-cli", "synthetic-test-engine", "eng", 6, (), "", "", None,
                           "not_detected", 1)
        current = ScreenClassification(ScreenState.DIALOGUE, 0.1, "template", "rgb_template_mae", "matched")
        events = vision_events(run_id="run-1", episode_id=None, frame_id="frame-1", frame_index=1,
                               current=current, ocr=result)
        self.assertEqual([event["event_type"] for event in events], ["screen_changed", "text_uncertain"])

    def test_private_review_queue_and_append_only_human_intervention(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "reviews" / "queue.json"
            result = export_review_queue([{"frame_id": "frame-1", "text": "POKEM0N", "review_state": "unreviewed"}],
                                        path, private_root=root)
            queue = json.loads(path.read_text(encoding="utf-8"))
            intervention_id = queue["items"][0]["intervention_id"]
            correction = append_human_review(path, intervention_id=intervention_id, frame_id="frame-1",
                                             reviewer="reviewer-opaque", corrected_text="POKEMON",
                                             evidence_refs=["frame-1"])
            history = path.with_suffix(".json.reviews.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(result["item_count"], 1)
            self.assertEqual(correction["origin"], "human_intervention")
            self.assertEqual(correction["version"], 1)
            self.assertEqual(len(history), 1)
            export_path = root / "desktop-review.json"
            export_path.write_text(json.dumps({"origin": "human_intervention", "reviewer": "reviewer-opaque",
                                               "reviews": [{"intervention_id": intervention_id, "frame_id": "frame-1",
                                                            "corrected_text": "POKEMON", "evidence_refs": ["frame-1"]}]}),
                                   encoding="utf-8")
            imported = import_human_review_export(path, export_path)
            self.assertEqual(imported[0]["version"], 2)
            self.assertEqual(len(path.with_suffix(".json.reviews.jsonl").read_text(encoding="utf-8").splitlines()), 2)
            with self.assertRaises(ValueError):
                export_review_queue([], path, private_root=root)
            with self.assertRaises(ValueError):
                export_review_queue([], root.parent / "outside.json", private_root=root)


if __name__ == "__main__":
    unittest.main()
