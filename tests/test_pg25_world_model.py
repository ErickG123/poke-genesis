"""All transition records below are synthetic software fixtures, not game observations."""

import unittest

from pokegenesis.world_model import (
    WorldModelError,
    evaluate_holdout,
    fit_transition_model,
    predict_next,
)


class PG25WorldModelTests(unittest.TestCase):
    def row(self, record, episode, variant, next_state, split, **changes):
        value = {"record_id": record, "episode_id": episode, "variant_id": variant, "action_id": "action-a",
            "context_id": "context-a", "state_id": "state-a", "next_state_id": next_state,
            "mode": "VISION_ONLY", "split": split, "simulated": True, "provenance": "test_fixture",
            "evidence_status": "synthetic", "evidence_refs": [f"fixture-{record}"]}
        value.update(changes)
        return value

    def train(self):
        return [self.row("rec-1", "ep-1", "variant-1", "state-b", "train"),
                self.row("rec-2", "ep-2", "variant-2", "state-b", "train"),
                self.row("rec-3", "ep-2", "variant-2", "state-c", "train", action_id="action-b")]

    def fit(self, **kwargs):
        return fit_transition_model(model_id="wm-1", training_rows=kwargs.pop("training_rows", self.train()),
            heldout_episode_ids=kwargs.pop("heldout_episode_ids", ["ep-test"]),
            heldout_variant_ids=kwargs.pop("heldout_variant_ids", ["variant-test"]),
            synthetic_test_mode=kwargs.pop("synthetic_test_mode", True), **kwargs)

    def test_training_requires_explicit_synthetic_fixture_mode(self):
        with self.assertRaisesRegex(WorldModelError, "real, reviewed"):
            self.fit(synthetic_test_mode=False)

    def test_episode_and_variant_holdout_must_be_disjoint(self):
        with self.assertRaisesRegex(WorldModelError, "disjoint"):
            self.fit(heldout_episode_ids=["ep-1"])
        with self.assertRaisesRegex(WorldModelError, "disjoint"):
            self.fit(heldout_variant_ids=["variant-2"])

    def test_holdout_group_ids_must_be_explicit_unique_lists(self):
        with self.assertRaisesRegex(WorldModelError, "non-empty list"):
            self.fit(heldout_episode_ids="ep-test")
        with self.assertRaisesRegex(WorldModelError, "non-empty list"):
            self.fit(heldout_variant_ids=["variant-test", "variant-test"])

    def test_privileged_values_are_rejected(self):
        rows = self.train()
        rows[0]["oracle"] = {"next_state": "state-b"}
        with self.assertRaisesRegex(WorldModelError, "privileged/oracle"):
            self.fit(training_rows=rows)

    def test_unrecognized_metadata_and_path_refs_are_rejected(self):
        rows = self.train()
        rows[0]["debug_metadata"] = {"secret": "answer"}
        with self.assertRaisesRegex(WorldModelError, "unrecognized transition fields"):
            self.fit(training_rows=rows)
        rows = self.train()
        rows[0]["evidence_refs"] = [".local/private/frame.png"]
        with self.assertRaisesRegex(WorldModelError, "opaque IDs"):
            self.fit(training_rows=rows)

    def test_duplicates_split_and_simulation_mismatch_are_rejected(self):
        rows = self.train()
        rows[1]["record_id"] = rows[0]["record_id"]
        with self.assertRaisesRegex(WorldModelError, "duplicate"):
            self.fit(training_rows=rows)
        rows = self.train()
        rows[0]["split"] = "test"
        with self.assertRaisesRegex(WorldModelError, "train split"):
            self.fit(training_rows=rows)

    def test_conditional_predictor_returns_predicted_only_artifact(self):
        model = self.fit()
        prediction = predict_next(model, state_id="state-a", action_id="action-a", context_id="context-a")
        self.assertEqual(prediction["predicted_next_state_id"], "state-b")
        self.assertEqual(prediction["evidence_status"], "predicted")
        self.assertFalse(prediction["recorded_as_observation"])
        self.assertFalse(prediction["writes_observed_namespace"])
        self.assertTrue(prediction["simulated"])

    def test_unknown_action_returns_unknown_not_fabricated_outcome(self):
        model = self.fit()
        prediction = predict_next(model, state_id="state-x", action_id="action-unknown", context_id="context-a")
        self.assertIsNone(prediction["predicted_next_state_id"])
        self.assertEqual(prediction["status"], "unknown")

    def test_persistence_and_nearest_neighbor_are_explicit_baselines(self):
        model = self.fit()
        persistence = predict_next(model, state_id="state-a", action_id="action-a", context_id="context-a", method="persistence")
        nearest = predict_next(model, state_id="state-a", action_id="action-a", context_id="context-a", method="nearest_neighbor")
        self.assertEqual(persistence["predicted_next_state_id"], "state-a")
        self.assertEqual(nearest["predicted_next_state_id"], "state-b")
        self.assertNotEqual(persistence["method"], nearest["method"])

    def test_holdout_requires_disjoint_preregistered_episode_and_variant(self):
        model = self.fit()
        holdout = [self.row("test-1", "ep-test", "variant-test", "state-b", "test")]
        result = evaluate_holdout(model, holdout, synthetic_test_mode=True)
        self.assertEqual(result["status"], "synthetic_contract_evaluation")
        self.assertTrue(result["simulated"])
        with self.assertRaisesRegex(WorldModelError, "outside preregistered"):
            evaluate_holdout(model, [self.row("test-2", "ep-other", "variant-test", "state-b", "test")], synthetic_test_mode=True)
        with self.assertRaisesRegex(WorldModelError, "disjoint"):
            evaluate_holdout(model, [self.row("test-3", "ep-1", "variant-test", "state-b", "test")], synthetic_test_mode=True)

    def test_metrics_compare_model_to_baselines_without_causal_claim(self):
        model = self.fit()
        rows = [self.row("test-1", "ep-test", "variant-test", "state-b", "test")]
        result = evaluate_holdout(model, rows, synthetic_test_mode=True)
        self.assertEqual(result["metrics"]["conditional"]["top1_accuracy"], 1.0)
        self.assertEqual(result["metrics"]["persistence"]["top1_accuracy"], 0.0)
        self.assertFalse(result["causal_claim"])
        self.assertFalse(result["writes_observed_namespace"])
        self.assertEqual(result["predictions"]["conditional"][0]["evidence_status"], "predicted")

    def test_model_and_prediction_artifacts_detect_tampering(self):
        model = self.fit()
        model["counts"]["action-a|context-a"]["state-b"] = 0
        with self.assertRaisesRegex(WorldModelError, "model hash"):
            predict_next(model, state_id="state-a", action_id="action-a", context_id="context-a")

    def test_holdout_records_are_not_training_records(self):
        model = self.fit()
        with self.assertRaisesRegex(WorldModelError, "split"):
            evaluate_holdout(model, [self.row("test-1", "ep-test", "variant-test", "state-b", "train")], synthetic_test_mode=True)

    def test_no_training_rows_or_test_rows_fails_closed(self):
        with self.assertRaisesRegex(WorldModelError, "non-empty"):
            self.fit(training_rows=[])
        with self.assertRaisesRegex(WorldModelError, "non-empty"):
            evaluate_holdout(self.fit(), [], synthetic_test_mode=True)


if __name__ == "__main__":
    unittest.main()
