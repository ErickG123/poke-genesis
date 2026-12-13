import json
import tempfile
import unittest
from pathlib import Path

from scripts.pg21_make_plot import make_svg


class PG21PlotTests(unittest.TestCase):
    def test_plot_uses_real_campaign_frame_hashes(self):
        report = {
            "campaign_id": "campaign-pg21-interior-128f-20261213",
            "simulated": False,
            "assignments": [
                {
                    "strategy": strategy,
                    "evidence_refs": [f"frame-sha256:{value}" for value in hashes],
                }
                for strategy, hashes in (
                    ("active", ["a", "b", "c", "d"]),
                    ("passive", ["a", "a", "a", "a"]),
                    ("random", ["a", "b", "c", "d"]),
                )
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "report.json"
            output = root / "plot.svg"
            source.write_text(json.dumps(report), encoding="utf-8")
            make_svg(source, output)
            svg = output.read_text(encoding="utf-8")
        self.assertIn("active", svg)
        self.assertIn("passive", svg)
        self.assertIn("random", svg)
        self.assertIn("not a step, movement, discovery or performance metric", svg)

    def test_plot_rejects_synthetic_report(self):
        report = {
            "campaign_id": "campaign-pg21-interior-128f-20261213",
            "simulated": True,
            "assignments": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "report.json"
            source.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "real campaign"):
                make_svg(source, root / "plot.svg")


if __name__ == "__main__":
    unittest.main()
