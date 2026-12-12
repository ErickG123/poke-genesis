"""Gymnasium environment and simple VISION_ONLY baselines (PG-14)."""

from __future__ import annotations

import hashlib
import math
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, ClassVar, Protocol

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .emulator import GbaButton, RGBFrame, validate_frame_count
from .ocr import ScreenState, ScreenTemplate, classify_screen

ENV_PIPELINE_VERSION = "pg14-gymnasium-v1"
ACTION_MASKS = (0, int(GbaButton.A), int(GbaButton.B), int(GbaButton.UP), int(GbaButton.DOWN),
                int(GbaButton.LEFT), int(GbaButton.RIGHT), int(GbaButton.START), int(GbaButton.SELECT),
                int(GbaButton.L), int(GbaButton.R))
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


@dataclass(frozen=True, slots=True)
class RewardSpec:
    version: str = "pg14-reward-v1"
    mode: str = "neutral"
    novelty_scale: float = 0.01
    repeated_frame_penalty: float = 0.0
    repeat_threshold: int = 3
    component_cap: float = 0.01

    def __post_init__(self) -> None:
        if self.mode not in {"neutral", "visual_novelty"}:
            raise ValueError("reward mode must be neutral or visual_novelty")
        values = (self.novelty_scale, self.repeated_frame_penalty, self.component_cap)
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError("reward scales/caps must be finite and non-negative")
        if isinstance(self.repeat_threshold, bool) or self.repeat_threshold < 1:
            raise ValueError("repeat_threshold must be positive")


class ActionPolicy(Protocol):
    def act(self, observation: np.ndarray) -> int: ...


@dataclass(frozen=True, slots=True)
class VisualTask:
    """Small visual terminal criterion backed only by separately reviewed templates."""

    task_id: str
    success_state: ScreenState
    templates: tuple[ScreenTemplate, ...]

    def __post_init__(self) -> None:
        if not _ID.fullmatch(self.task_id) or self.success_state == ScreenState.UNKNOWN:
            raise ValueError("visual task needs an opaque ID and known success screen")
        if not self.templates or any(template.state != self.success_state or not template.threshold_validated
                                     for template in self.templates):
            raise ValueError("visual task requires validated templates for its terminal screen")


class PokegenesisEnv(gym.Env[np.ndarray, int]):
    """RGB8-only Gymnasium adapter; no game state or privileged channel is exposed."""

    metadata: ClassVar[dict[str, Any]] = {"render_modes": []}

    def __init__(self, adapter: Any, *, action_frames: int = 1, max_episode_steps: int = 10_000,
                 reward_spec: RewardSpec | None = None, run_id: str = "run-pg14-local",
                 mode: str = "VISION_ONLY", task: VisualTask | None = None) -> None:
        super().__init__()
        if mode != "VISION_ONLY":
            raise ValueError("PG-14 agent env only accepts VISION_ONLY")
        if not _ID.fullmatch(run_id):
            raise ValueError("run_id must be an opaque safe ID")
        self.adapter = adapter
        self.action_frames = validate_frame_count(action_frames)
        if isinstance(max_episode_steps, bool) or not isinstance(max_episode_steps, int) or max_episode_steps < 1:
            raise ValueError("max_episode_steps must be positive")
        self.max_episode_steps = max_episode_steps
        self.reward_spec = reward_spec or RewardSpec()
        self.task = task
        self.run_id = run_id
        self.mode = mode
        self.action_space = spaces.Discrete(len(ACTION_MASKS))
        self.observation_space = spaces.Box(low=0, high=255, shape=(160, 240, 3), dtype=np.uint8)
        self._opened = False
        self._step_index = 0
        self._previous_pixels: np.ndarray | None = None
        self._previous_frame_hash: str | None = None
        self._same_frame_count = 0
        self._episode_over = True

    def reset(self, *, seed: int | None = None,
              options: dict[str, Any] | None = None) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        if options:
            raise ValueError("PG-14 reset options are not supported until tasks are registered")
        health = self.adapter.health()
        if health.get("status") != "healthy":
            self.adapter.open()
            self._opened = True
        else:
            self._opened = True
        self.adapter.reset()
        frame = self.adapter.get_frame()
        observation = self._observation(frame)
        self._step_index = 0
        self._previous_pixels = observation.copy()
        self._previous_frame_hash = hashlib.sha256(frame.pixels).hexdigest()
        self._same_frame_count = 1
        self._episode_over = False
        info = {"mode": self.mode, "simulated": bool(frame.simulated),
                "frame_index": frame.frame_index,
                "reward_version": self.reward_spec.version,
                "reward_provenance": "intrinsic_visual" if self.reward_spec.mode == "visual_novelty"
                else "neutral_no_signal"}
        return observation.copy(), info

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        if self._episode_over or not self._opened:
            raise RuntimeError("reset() must be called before step and after episode end")
        if isinstance(action, bool) or not self.action_space.contains(action):
            raise ValueError("action must be an integer in the discrete action space")
        mask = ACTION_MASKS[int(action)]
        previous = self._previous_pixels
        frame = self.adapter.step(mask, self.action_frames)
        observation = self._observation(frame)
        self._step_index += 1
        reward_components = self._reward(previous, observation, frame)
        reward = float(sum(reward_components.values()))
        terminated = self._task_succeeded(frame)
        truncated = not terminated and self._step_index >= self.max_episode_steps
        if terminated or truncated:
            self._episode_over = True
        info = {"mode": self.mode, "simulated": bool(frame.simulated),
                "step_index": self._step_index,
                "action_index": int(action), "input_mask": mask,
                "requested_frames": self.action_frames, "frame_index": frame.frame_index,
                "reward_version": self.reward_spec.version,
                "reward_provenance": "intrinsic_visual" if self.reward_spec.mode == "visual_novelty"
                else "neutral_no_signal",
                "reward_components": reward_components,
                "terminated_reason": "visual_task_target_observed" if terminated else None,
                "truncated_reason": "max_episode_steps" if truncated and not terminated else None}
        self._previous_pixels = observation.copy()
        return observation.copy(), reward, terminated, truncated, info

    def _task_succeeded(self, frame: RGBFrame) -> bool:
        if self.task is None:
            return False
        result = classify_screen(frame.width, frame.height, frame.pixels, self.task.templates)
        return result.state == self.task.success_state and result.reason == "matched_validated_template"

    def close(self) -> None:
        if self._opened:
            self.adapter.close()
        self._opened = False
        self._episode_over = True
        self._previous_pixels = None

    def _reward(self, previous: np.ndarray | None, current: np.ndarray,
                frame: RGBFrame) -> dict[str, float]:
        components = {"visual_novelty": 0.0, "repeated_frame_penalty": 0.0}
        if self.reward_spec.mode == "neutral":
            return components
        if previous is not None:
            delta = float(np.abs(current.astype(np.int16) - previous.astype(np.int16)).mean() / 255.0)
            components["visual_novelty"] = min(self.reward_spec.component_cap,
                                                delta * self.reward_spec.novelty_scale)
        frame_hash = hashlib.sha256(frame.pixels).hexdigest()
        self._same_frame_count = (self._same_frame_count + 1
                                  if frame_hash == self._previous_frame_hash else 1)
        if (self.reward_spec.repeated_frame_penalty > 0
                and self._same_frame_count >= self.reward_spec.repeat_threshold):
            components["repeated_frame_penalty"] = -min(self.reward_spec.component_cap,
                                                         self.reward_spec.repeated_frame_penalty)
        self._previous_frame_hash = frame_hash
        return components

    @staticmethod
    def _observation(frame: RGBFrame) -> np.ndarray:
        if not isinstance(frame, RGBFrame) or frame.status != "ok":
            raise RuntimeError("emulator returned a missing or non-OK RGB frame")
        return np.frombuffer(frame.pixels, dtype=np.uint8).reshape(frame.shape).copy()


class RandomPolicy:
    """Seeded uniform action baseline; it does not learn or inspect game metadata."""

    def __init__(self, seed: int) -> None:
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)

    def act(self, observation: np.ndarray) -> int:
        if observation.dtype != np.uint8 or observation.shape != (160, 240, 3):
            raise ValueError("policy accepts only RGB8 GBA observations")
        return int(self.rng.integers(0, len(ACTION_MASKS)))

    def reset_seed(self, seed: int) -> None:
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)


class ScriptedPolicy:
    """Fixed action sequence for software smoke tests; never reports task success."""

    def __init__(self, actions: tuple[int, ...]) -> None:
        if not actions or any(isinstance(action, bool) or not 0 <= action < len(ACTION_MASKS)
                              for action in actions):
            raise ValueError("scripted actions must be non-empty valid action indices")
        self.actions = actions
        self._cursor = 0

    def act(self, observation: np.ndarray) -> int:
        if observation.dtype != np.uint8 or observation.shape != (160, 240, 3):
            raise ValueError("policy accepts only RGB8 GBA observations")
        action = self.actions[self._cursor % len(self.actions)]
        self._cursor += 1
        return action

    def reset_seed(self, seed: int) -> None:
        del seed
        self._cursor = 0


def run_baseline(env: PokegenesisEnv, policy: ActionPolicy, *, seeds: tuple[int, ...],
                 max_steps_per_episode: int | None = None) -> dict[str, Any]:
    """Run a bounded software/baseline rollout and report every seed, not the best episode."""
    if not seeds:
        raise ValueError("at least one seed is required")
    started_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    started_perf = time.perf_counter()
    budget = max_steps_per_episode or env.max_episode_steps
    if isinstance(budget, bool) or budget < 1 or budget > env.max_episode_steps:
        raise ValueError("baseline step budget must be within the environment limit")
    episodes = []
    for seed in seeds:
        reset_policy = getattr(policy, "reset_seed", None)
        if callable(reset_policy):
            reset_policy(seed)
        observation, reset_info = env.reset(seed=seed)
        episode_id = f"episode-{uuid.uuid4().hex}"
        reward_sum = 0.0
        terminated = truncated = False
        steps = 0
        action_trace = []
        while not (terminated or truncated) and steps < budget:
            action = policy.act(observation)
            observation, reward, terminated, truncated, info = env.step(action)
            reward_sum += reward
            steps += 1
            action_trace.append({"action_id": f"action-{episode_id}-{info['step_index']}",
                                 "step_index": info["step_index"],
                                 "action_index": info["action_index"], "input_mask": info["input_mask"],
                                 "requested_frames": info["requested_frames"],
                                 "frame_index": info["frame_index"], "reward": reward,
                                 "reward_version": info["reward_version"],
                                 "reward_components": info["reward_components"],
                                 "terminated": terminated, "truncated": truncated,
                                 "timestamp_utc": datetime.now(timezone.utc).isoformat(
                                     timespec="milliseconds").replace("+00:00", "Z")})
        reason = info.get("truncated_reason") if steps else None
        if not terminated and not truncated and steps >= budget:
            truncated = True
            reason = "baseline_step_budget"
        episodes.append({"seed": int(seed), "steps": steps, "reward_sum": reward_sum,
                         "episode_id": episode_id,
                         "terminated": terminated, "truncated": truncated,
                         "simulated": reset_info["simulated"],
                         "reason": reason, "action_trace": action_trace})
    return {"schema_version": "1.0.0", "pipeline_version": ENV_PIPELINE_VERSION,
            "started_at_utc": started_at,
            "ended_at_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "duration_seconds": round(time.perf_counter() - started_perf, 6),
            "run_id": env.run_id, "mode": env.mode, "execution_kind": "baseline_rollout",
            "reward_version": env.reward_spec.version, "policy": type(policy).__name__,
            "episodes": episodes, "episode_count": len(episodes),
            "reward_mean": sum(item["reward_sum"] for item in episodes) / len(episodes),
            "termination_count": sum(item["terminated"] for item in episodes),
            "truncation_count": sum(item["truncated"] for item in episodes),
            "game_success_claimed": False}
