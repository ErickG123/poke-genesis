import copy
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "configs" / "benchmarks" / "PG-30-benchmark-v1.json"
MODULE_SPEC = importlib.util.spec_from_file_location(
    "pg30_benchmarking_test_target", ROOT / "python" / "pokegenesis" / "benchmarking.py"
)
assert MODULE_SPEC is not None and MODULE_SPEC.loader is not None
benchmarking = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(benchmarking)
ProtocolValidationError = benchmarking.ProtocolValidationError
build_readiness_report = benchmarking.build_readiness_report
load_protocol = benchmarking.load_protocol
validate_protocol = benchmarking.validate_protocol


class PG30BenchmarkProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.protocol = load_protocol(PROTOCOL_PATH)

    def test_current_manifest_has_unique_groups_seeds_and_metric_denominators(self) -> None:
        result = validate_protocol(self.protocol)
        self.assertEqual(result["group_count"], 9)
        self.assertEqual(result["seed_count"], 5)
        self.assertGreaterEqual(result["metric_count"], 5)
        self.assertTrue(all(item["denominator"] for item in self.protocol["metrics"]))

    def test_duplicate_seed_is_rejected(self) -> None:
        bad = copy.deepcopy(self.protocol)
        bad["seeds"][-1] = bad["seeds"][0]
        with self.assertRaisesRegex(ProtocolValidationError, "distinct"):
            validate_protocol(bad)

    def test_unmatched_group_budget_fields_are_rejected(self) -> None:
        bad = copy.deepcopy(self.protocol)
        bad["budget"]["per_group_ceiling"]["unmetered_gpu_seconds"] = 100
        with self.assertRaisesRegex(ProtocolValidationError, "must cap actions"):
            validate_protocol(bad)

    def test_overlapping_episode_holdout_is_rejected(self) -> None:
        bad = copy.deepcopy(self.protocol)
        bad["split"]["train_episode_ids"] = ["episode-a"]
        bad["split"]["holdout_episode_ids"] = ["episode-a"]
        with self.assertRaisesRegex(ProtocolValidationError, "disjoint"):
            validate_protocol(bad)

    def test_executable_group_or_result_claim_is_rejected(self) -> None:
        bad = copy.deepcopy(self.protocol)
        bad["groups"][0]["status"] = "READY"
        with self.assertRaisesRegex(ProtocolValidationError, "no group can be marked executable"):
            validate_protocol(bad)
        bad = copy.deepcopy(self.protocol)
        bad["execution"]["benchmark_started"] = True
        with self.assertRaisesRegex(ProtocolValidationError, "never runs a benchmark"):
            validate_protocol(bad)

    def test_readiness_report_is_blocked_and_records_no_game_access_or_results(self) -> None:
        report = build_readiness_report(ROOT, self.protocol, created_at_utc="2026-12-13T12:00:00Z")
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["eligible"])
        self.assertFalse(report["benchmark_started"])
        self.assertFalse(report["training_started"])
        self.assertEqual(report["dependency_status"]["PG-20"], "PARTIAL")
        self.assertEqual(report["data_access"], {"rom": False, "save": False, "frames": False, "datasets": False, "models": False, "oracle": False})
        self.assertTrue(report["blockers"])
        self.assertEqual(report["outputs"], [])


if __name__ == "__main__":
    unittest.main()
