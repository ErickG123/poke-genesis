"""Contract tests for the bounded PG-21 route-discovery probe."""

import json
import tempfile
import unittest
from pathlib import Path

from pg21_route_probe import _copy_parent_manifests, _route
from pokegenesis.emulator import GbaButton


class PG21RouteProbeTests(unittest.TestCase):
    def test_route_is_bounded_and_follows_the_preregistered_visible_path(self):
        route = _route()
        self.assertEqual(len(route), 14)
        self.assertEqual(route[:5], [(int(GbaButton.RIGHT), 8)] * 5)
        self.assertEqual(route[5:10], [(int(GbaButton.UP), 8)] * 5)
        self.assertEqual(route[10:12], [(int(GbaButton.RIGHT), 8)] * 2)
        self.assertEqual(route[12], (int(GbaButton.UP), 8))
        self.assertEqual(route[13], (int(GbaButton.A), 1))
        self.assertEqual(sum(frames for _mask, frames in route), 105)

    def test_settle_route_sends_only_neutral_frames(self):
        self.assertEqual(_route("settle"), [(0, 60)])

    def test_long_settle_route_is_bounded_and_neutral(self):
        self.assertEqual(_route("settle-long"), [(0, 180)])

    def test_approach_left_is_one_bounded_directional_step(self):
        self.assertEqual(_route("approach-left"), [(int(GbaButton.LEFT), 8)])

    def test_approach_down_is_one_bounded_directional_step(self):
        self.assertEqual(_route("approach-down"), [(int(GbaButton.DOWN), 8)])

    def test_long_left_movement_is_bounded_and_labeled_as_exploratory(self):
        self.assertEqual(_route("move-left-long"), [(int(GbaButton.LEFT), 32)])

    def test_long_right_movement_is_bounded(self):
        self.assertEqual(_route("move-right-long"), [(int(GbaButton.RIGHT), 32)])

    def test_long_up_movement_is_bounded(self):
        self.assertEqual(_route("move-up-long"), [(int(GbaButton.UP), 32)])

    def test_nearby_stair_route_is_preregisterable_and_bounded(self):
        self.assertEqual(_route("stairs-nearby"), [
            (int(GbaButton.RIGHT), 8), (int(GbaButton.UP), 16),
            (int(GbaButton.RIGHT), 8), (int(GbaButton.A), 1),
        ])

    def test_medium_up_approach_is_bounded(self):
        self.assertEqual(_route("approach-up-medium"), [(int(GbaButton.UP), 16)])

    def test_next_stair_approach_is_bounded(self):
        self.assertEqual(_route("stairs-next"), [
            (int(GbaButton.UP), 8), (int(GbaButton.RIGHT), 8), (int(GbaButton.A), 8),
        ])

    def test_unsupported_route_is_rejected(self):
        with self.assertRaises(ValueError):
            _route("oracle")

    def test_parent_manifests_are_copied_into_new_branch_root_for_ancestry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            parent = root / "parent" / "branch-1"
            parent.mkdir(parents=True)
            manifest = {"branch_id": "branch-1", "ancestor_branch_ids": []}
            (parent / "manifest-v000001.json").write_text(json.dumps(manifest), encoding="utf-8")
            staged = _copy_parent_manifests(root / "parent", root / "new" / "branches", "branch-1")
            copied = root / "new" / "branches" / "branch-1" / "manifest-v000001.json"
            self.assertEqual(len(staged), 1)
            self.assertEqual(json.loads(copied.read_text(encoding="utf-8")), manifest)

    def test_parent_manifest_copies_never_overwrite_existing_branch(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source" / "branch-1"
            source.mkdir(parents=True)
            (source / "manifest-v000001.json").write_text("{}", encoding="utf-8")
            destination = root / "target" / "branch-1"
            destination.mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                _copy_parent_manifests(root / "source", root / "target", "branch-1")


if __name__ == "__main__":
    unittest.main()
