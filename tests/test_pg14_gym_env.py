"""PG-14 Gymnasium tests; emulator frames are synthetic, not game rollouts."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

try:
    from gymnasium.utils.env_checker import check_env
except ImportError as error:  # The global Python stays dependency-free; use requirements-pg14.lock venv.
    raise unittest.SkipTest("install requirements-pg14.lock in the project .venv") from error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "scripts"))

from pg14_synthetic_baseline import make_run_id
from pokegenesis.emulator import SyntheticEmulatorAdapter
from pokegenesis.gym_env import (
    ACTION_MASKS,
    PokegenesisEnv,
    RandomPolicy,
    RewardSpec,
    ScriptedPolicy,
    VisualTask,
    run_baseline,
)
from pokegenesis.ocr import ScreenState, ScreenTemplate


class PG14GymnasiumTests(unittest.TestCase):
    def make_env(self, **kwargs):
        return PokegenesisEnv(SyntheticEmulatorAdapter(), **kwargs)

    def test_official_env_checker_accepts_synthetic_adapter(self) -> None:
        env = self.make_env(action_frames=2, max_episode_steps=5)
        try:
            check_env(env, skip_render_check=True)
        finally:
            env.close()

    def test_reset_returns_rgb8_and_allowlisted_info(self) -> None:
        env = self.make_env()
        observation, info = env.reset(seed=123)
        self.assertEqual(observation.shape, (160, 240, 3))
        self.assertEqual(str(observation.dtype), "uint8")
        self.assertTrue(env.observation_space.contains(observation))
        self.assertEqual(info["mode"], "VISION_ONLY")
        self.assertEqual(info["simulated"], True)
        self.assertEqual(info["reward_provenance"], "neutral_no_signal")
        self.assertFalse({"game_code", "rom_path", "rom_hash", "oracle", "atlas", "memory"} & set(info))
        self.assertFalse({"episode_id", "run_id", "seed", "action_id"} & set(info))
        env.close()

    def test_action_mapping_frame_skip_reward_and_truncation(self) -> None:
        env = self.make_env(action_frames=3, max_episode_steps=2)
        env.reset(seed=99)
        _observation, reward, terminated, truncated, info = env.step(1)
        self.assertEqual(info["input_mask"], ACTION_MASKS[1])
        self.assertEqual(info["requested_frames"], 3)
        self.assertEqual(reward, 0.0)
        self.assertFalse(terminated)
        self.assertFalse(truncated)
        self.assertEqual(set(info["reward_components"].values()), {0.0})
        _observation, _reward, terminated, truncated, second_info = env.step(0)
        self.assertFalse(terminated)
        self.assertTrue(truncated)
        self.assertEqual(second_info["truncated_reason"], "max_episode_steps")
        with self.assertRaisesRegex(RuntimeError, r"reset\(\)"):
            env.step(0)
        env.close()

    def test_visual_novelty_reward_is_versioned_and_bounded(self) -> None:
        spec = RewardSpec(mode="visual_novelty", novelty_scale=0.02, component_cap=0.01)
        env = self.make_env(reward_spec=spec, max_episode_steps=1)
        env.reset(seed=5)
        _observation, reward, _terminated, truncated, info = env.step(0)
        self.assertTrue(truncated)
        self.assertGreaterEqual(info["reward_components"]["visual_novelty"], 0.0)
        self.assertLessEqual(info["reward_components"]["visual_novelty"], spec.component_cap)
        self.assertEqual(info["reward_version"], spec.version)
        self.assertEqual(info["reward_provenance"], "intrinsic_visual")
        self.assertAlmostEqual(reward, sum(info["reward_components"].values()))
        env.close()

    def test_visual_task_template_terminates_without_game_state(self) -> None:
        reference = SyntheticEmulatorAdapter()
        reference.open()
        reference.reset()
        target_frame = reference.step(ACTION_MASKS[1], 1)
        reference.close()
        template = ScreenTemplate("screen-template-synthetic", ScreenState.OVERWORLD,
                                  target_frame.width, target_frame.height, target_frame.pixels,
                                  0.01, True, "manual", ("label-frame-synthetic",),
                                  ("calibration-frame-a", "calibration-frame-b"))
        task = VisualTask("task-synthetic-screen", ScreenState.OVERWORLD, (template,))
        env = self.make_env(action_frames=1, max_episode_steps=1, task=task)
        env.reset(seed=7)
        _observation, _reward, terminated, truncated, info = env.step(1)
        self.assertTrue(terminated)
        self.assertFalse(truncated)
        self.assertEqual(info["terminated_reason"], "visual_task_target_observed")
        self.assertNotIn("template_id", info)
        env.close()

    def test_policies_are_deterministic_and_use_only_rgb_observations(self) -> None:
        env = self.make_env()
        observation, _ = env.reset(seed=1)
        first = RandomPolicy(42)
        second = RandomPolicy(42)
        self.assertEqual([first.act(observation) for _ in range(8)],
                         [second.act(observation) for _ in range(8)])
        scripted = ScriptedPolicy((3, 4, 5))
        self.assertEqual([scripted.act(observation) for _ in range(4)], [3, 4, 5, 3])
        with self.assertRaises(ValueError):
            first.act(observation[0])
        env.close()

    def test_bounded_baseline_reports_each_seed_without_success_claim(self) -> None:
        env = self.make_env(max_episode_steps=10)
        result = run_baseline(env, RandomPolicy(0), seeds=(11, 22, 33), max_steps_per_episode=4)
        self.assertEqual(result["episode_count"], 3)
        self.assertEqual([row["seed"] for row in result["episodes"]], [11, 22, 33])
        self.assertTrue(all(row["truncated"] and row["reason"] == "baseline_step_budget"
                            for row in result["episodes"]))
        self.assertEqual(result["termination_count"], 0)
        self.assertFalse(result["game_success_claimed"])
        action_ids = [action["action_id"] for episode in result["episodes"]
                      for action in episode["action_trace"]]
        self.assertEqual(len(action_ids), len(set(action_ids)))
        env.close()

    def test_synthetic_cli_run_id_is_unique_filesystem_safe_and_requires_utc(self) -> None:
        first = make_run_id(datetime(2026, 12, 13, 10, 0, 28, 123456, tzinfo=timezone.utc))
        second = make_run_id(datetime(2026, 12, 13, 10, 0, 28, 123457, tzinfo=timezone.utc))
        self.assertNotEqual(first, second)
        self.assertRegex(first, r"^run-pg14-synthetic-random-[A-Za-z0-9._-]+$")
        with self.assertRaisesRegex(ValueError, "timezone"):
            make_run_id(datetime(2026, 12, 13, 10, 0, 28, tzinfo=timezone.utc).replace(tzinfo=None))


if __name__ == "__main__":
    unittest.main()
