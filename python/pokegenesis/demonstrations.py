"""PG-16 private demonstration, grouped split, curriculum and skill contracts.

This module records provenance and gates. It does not capture global keyboard input
or train a behavior-cloning policy.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .emulator import GbaButton

SCHEMA_VERSION = "pg16-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_ROLES = {"human", "agent", "intervention", "oracle"}
_SPLITS = {"train", "validation", "test"}
_ACTION_MASKS = (0, int(GbaButton.A), int(GbaButton.B), int(GbaButton.UP), int(GbaButton.DOWN),
                 int(GbaButton.LEFT), int(GbaButton.RIGHT), int(GbaButton.START),
                 int(GbaButton.SELECT), int(GbaButton.L), int(GbaButton.R))


class DemonstrationError(ValueError):
    """A demonstration, split, curriculum or skill violates its contract."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise DemonstrationError(f"{field} must be an opaque safe ID")
    return value


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise DemonstrationError(f"cannot read valid JSON: {path.name}") from error
    if not isinstance(value, dict):
        raise DemonstrationError(f"expected a JSON object: {path.name}")
    return value


class DemonstrationRegistry:
    """Append-only private cards referencing immutable PG-03 session traces."""

    def __init__(self, *, root: str | Path | None = None) -> None:
        repo = Path(__file__).resolve().parents[2]
        root_input = Path(root) if root is not None else repo / ".local" / "demonstrations"
        if root_input.is_symlink():
            raise DemonstrationError("demonstration root cannot be a symlink")
        self.private_root = root_input.resolve()
        self.private_root.mkdir(parents=True, exist_ok=True)
        self.cards_root = self.private_root / "cards"
        self.cards_root.mkdir(exist_ok=True)
        if self.cards_root.is_symlink():
            raise DemonstrationError("demonstration cards directory cannot be a symlink")

    def import_session(self, session_dir: str | Path, *, task_id: str, task_version: str,
                       context: str, source_role: str, operator_id: str,
                       review_status: str = "pending", reviewer_id: str | None = None,
                       evidence_refs: list[str] | None = None) -> dict[str, Any]:
        source_input = Path(session_dir)
        if source_input.is_symlink():
            raise DemonstrationError("session path cannot be a symlink")
        source = source_input.resolve(strict=True)
        if not source.is_dir():
            raise DemonstrationError("session path must be a real directory")
        manifest_path = source / "manifest.json"
        events_path = source / "events.jsonl"
        if (not manifest_path.is_file() or not events_path.is_file()
                or manifest_path.is_symlink() or events_path.is_symlink()):
            raise DemonstrationError("PG-03 manifest.json and events.jsonl are required")
        manifest = _read_json(manifest_path)
        session_id = _safe_id(manifest.get("session_id"), "session_id")
        run_id = _safe_id(manifest.get("run_id"), "run_id")
        mode = manifest.get("mode", manifest.get("session_mode"))
        authority = manifest.get("authority")
        _safe_id(authority, "session authority")
        if source_role not in _ROLES:
            raise DemonstrationError("source_role must be human, agent, intervention or oracle")
        compatible = {"manual": {"human", "intervention"}, "agent": {"agent"}, "replay": set()}
        if source_role not in compatible.get(mode, set()):
            raise DemonstrationError("declared source role does not match the PG-03 session mode")
        if review_status not in {"pending", "approved", "rejected"}:
            raise DemonstrationError("review_status must be pending, approved or rejected")
        if review_status == "approved" and not reviewer_id:
            raise DemonstrationError("approved cards require reviewer_id")
        if not isinstance(context, str) or not context.strip() or len(context) > 1000:
            raise DemonstrationError("context must be an explicit bounded description")
        task_id = _safe_id(task_id, "task_id")
        task_version = _safe_id(task_version, "task_version")
        operator_id = _safe_id(operator_id, "operator_id")
        if reviewer_id is not None:
            reviewer_id = _safe_id(reviewer_id, "reviewer_id")
        refs = evidence_refs or []
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref for ref in refs):
            raise DemonstrationError("evidence_refs must contain non-empty references")
        try:
            events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()
                      if line.strip()]
        except (OSError, json.JSONDecodeError) as error:
            raise DemonstrationError("events.jsonl is unreadable or invalid") from error
        actions: list[dict[str, Any]] = []
        for event in events:
            if not isinstance(event, dict):
                raise DemonstrationError("event rows must be JSON objects")
            if event.get("session_id") != session_id or event.get("event_type") != "action_completed":
                continue
            if event.get("mode") != mode:
                raise DemonstrationError("action event mode differs from session manifest")
            if event.get("controller") != authority:
                raise DemonstrationError("action event controller differs from session authority")
            action_id = _safe_id(event.get("action_id"), "action_id")
            mask, hold = event.get("button_mask"), event.get("hold_frames")
            if (isinstance(mask, bool) or not isinstance(mask, int) or mask < 0
                    or isinstance(hold, bool) or not isinstance(hold, int) or hold < 1):
                raise DemonstrationError("action event requires a valid button_mask and hold_frames")
            next_hash = event.get("frame_sha256")
            if not isinstance(next_hash, str) or not _SHA256.fullmatch(next_hash):
                raise DemonstrationError("action event requires frame_sha256")
            previous_hash = event.get("previous_frame_sha256")
            if previous_hash is not None and (not isinstance(previous_hash, str)
                                               or not _SHA256.fullmatch(previous_hash)):
                raise DemonstrationError("previous_frame_sha256 must be a SHA-256 or null")
            actions.append({"action_id": action_id, "button_mask": mask,
                            "hold_frames": hold, "release_frames": event.get("release_frames", 0),
                            "controller": event.get("controller"),
                            "wall_duration_ns": event.get("wall_duration_ns"),
                            "previous_frame": event.get("previous_frame"),
                            "next_frame": event.get("next_frame"),
                            "previous_frame_sha256": previous_hash,
                            "next_frame_sha256": next_hash,
                            "timestamp_utc": event.get("timestamp_utc"),
                            "monotonic_ns": event.get("monotonic_ns"),
                            "simulated": event.get("simulated")})
        if not actions:
            raise DemonstrationError("session contains no completed action events")
        simulated = bool(manifest.get("simulated")) or any(row["simulated"] is not False for row in actions)
        demo_id = "demo-" + uuid.uuid4().hex
        card = {
            "schema_version": SCHEMA_VERSION, "demo_id": demo_id,
            "created_at_utc": _utc_now(), "session_id": session_id, "run_id": run_id,
            "task_id": task_id, "task_version": task_version, "context": context.strip(),
            "source_role": source_role, "operator_id": operator_id,
            "review_status": review_status, "reviewer_id": reviewer_id,
            "mode": mode, "simulated": simulated,
            "rom_sha256": manifest.get("rom_sha256", "unknown"),
            "code_commit": manifest.get("code_commit", "unknown"),
            "session_manifest_sha256": _sha256(manifest_path),
            "session_events_sha256": _sha256(events_path),
            "action_count": len(actions), "actions": actions,
            "evidence_refs": refs,
            "intervention": source_role == "intervention",
            "privileged": source_role == "oracle",
            "training_eligible": False,
            "training_blockers": ["pg03_trace_has_frame_hashes_but_no_rgb_observation_dataset",
                                  "pg16_no_real_reviewed_training_split_or_bc_run"],
            "source_session_path": None,
        }
        target_dir = self.cards_root / source_role
        target_dir.mkdir(exist_ok=True)
        if target_dir.is_symlink():
            raise DemonstrationError("demonstration role directory cannot be a symlink")
        target = target_dir / f"{demo_id}.json"
        _atomic_create_json(target, card)
        return card


def action_mask_to_index(button_mask: int) -> int:
    """Map PG-03 single-button events onto PG-14's fixed discrete action space."""
    if isinstance(button_mask, bool) or not isinstance(button_mask, int):
        raise DemonstrationError("button_mask must be an integer")
    try:
        return _ACTION_MASKS.index(button_mask)
    except ValueError as error:
        raise DemonstrationError("PG-14 BC supports only no-op or one discrete GBA button") from error


class NearestNeighborBehaviorCloning:
    """Small deterministic RGB imitation baseline; callers must provide real approved data."""

    FEATURE_VERSION = "rgb-grid-16x24-v1"
    ACTION_COUNT = 11  # PG-14 discrete action contract: no-op plus ten GBA buttons.

    def __init__(self) -> None:
        self._features: np.ndarray | None = None
        self._actions: np.ndarray | None = None
        self._observation_shape: tuple[int, ...] | None = None
        self.training_demo_ids: tuple[str, ...] = ()
        self.split_manifest_sha256: str | None = None

    @staticmethod
    def _feature(observation: np.ndarray) -> np.ndarray:
        frame = np.asarray(observation)
        if frame.dtype != np.uint8 or frame.ndim != 3 or frame.shape[2] != 3:
            raise DemonstrationError("BC observations must be RGB8 HxWx3 arrays")
        if frame.shape[0] < 16 or frame.shape[1] < 24:
            raise DemonstrationError("BC observation must be at least 16x24 RGB")
        ys = np.linspace(0, frame.shape[0] - 1, 16).round().astype(np.intp)
        xs = np.linspace(0, frame.shape[1] - 1, 24).round().astype(np.intp)
        return frame[ys[:, None], xs[None, :], :].astype(np.float32).reshape(-1) / 255.0

    def fit(self, observations: list[np.ndarray], actions: list[int], *,
            demo_ids: list[str], split: str, split_manifest_sha256: str,
            source_role: str, simulated: bool) -> dict[str, Any]:
        if source_role != "human":
            raise DemonstrationError("behavior cloning only accepts reviewed human demonstrations")
        if simulated is not False:
            raise DemonstrationError("synthetic or unknown observations cannot train behavior cloning")
        if split != "train":
            raise DemonstrationError("fit accepts only the train split")
        if not isinstance(split_manifest_sha256, str) or not _SHA256.fullmatch(split_manifest_sha256):
            raise DemonstrationError("verified split manifest SHA-256 is required")
        if not observations or len(observations) != len(actions) or len(actions) != len(demo_ids):
            raise DemonstrationError("observations, actions and demo IDs must have equal non-zero length")
        ids = tuple(_safe_id(item, "demo_id") for item in demo_ids)
        if len(set(ids)) != len(ids):
            raise DemonstrationError("training demo IDs must be unique")
        labels: list[int] = []
        for action in actions:
            if isinstance(action, bool) or not isinstance(action, int) or not 0 <= action < self.ACTION_COUNT:
                raise DemonstrationError("action label is outside the PG-14 discrete action contract")
            labels.append(action)
        features = np.stack([self._feature(frame) for frame in observations])
        shape = tuple(np.asarray(observations[0]).shape)
        if any(tuple(np.asarray(frame).shape) != shape for frame in observations):
            raise DemonstrationError("all training observations must have one shape")
        self._features = features
        self._actions = np.asarray(labels, dtype=np.int64)
        self._observation_shape = shape
        self.training_demo_ids = ids
        self.split_manifest_sha256 = split_manifest_sha256
        return {"status": "TRAINED_IN_MEMORY", "algorithm": "nearest_neighbor_rgb_grid",
                "feature_version": self.FEATURE_VERSION, "training_sample_count": len(ids),
                "training_demo_ids": list(ids), "split_manifest_sha256": split_manifest_sha256,
                "simulated": False, "artifact_saved": False}

    def predict(self, observation: np.ndarray) -> int:
        if self._features is None or self._actions is None or self._observation_shape is None:
            raise DemonstrationError("behavior cloning policy is not fitted")
        if tuple(np.asarray(observation).shape) != self._observation_shape:
            raise DemonstrationError("observation shape differs from training data")
        feature = self._feature(observation)
        distances = np.sum((self._features - feature) ** 2, axis=1)
        return int(self._actions[int(np.argmin(distances))])


def grouped_splits(cards: list[dict[str, Any]], *, seed: str = "pg16-split-v1") -> dict[str, Any]:
    """Assign session/task groups deterministically; never split one group across sets."""
    if not isinstance(seed, str) or not seed or len(seed) > 200:
        raise DemonstrationError("split seed must be a bounded non-empty string")
    groups: dict[str, list[str]] = {}
    for card in cards:
        if not isinstance(card, dict):
            raise DemonstrationError("demonstration cards must be objects")
        demo_id = _safe_id(card.get("demo_id"), "demo_id")
        session = _safe_id(card.get("session_id"), "session_id")
        task = _safe_id(card.get("task_id"), "task_id")
        groups.setdefault(f"{session}\0{task}", []).append(demo_id)
    if len(groups) < 3:
        return {"schema_version": SCHEMA_VERSION, "status": "BLOCKED",
                "reason": "at_least_three_distinct_session_task_groups_required",
                "group_count": len(groups), "splits": {name: [] for name in sorted(_SPLITS)},
                "split_manifest_sha256": None}
    ordered = sorted(groups, key=lambda group: hashlib.sha256(f"{seed}\0{group}".encode()).hexdigest())
    assignment: dict[str, str] = {}
    group_count = len(ordered)
    train_count = max(1, int(group_count * 0.8))
    validation_count = max(1, int(group_count * 0.1))
    if train_count + validation_count >= group_count:
        train_count = group_count - 2
    for index, group in enumerate(ordered):
        split = ("train" if index < train_count else "validation"
                 if index < train_count + validation_count else "test")
        assignment[group] = split
    result_splits = {name: sorted(demo_id for group, ids in groups.items()
                                  if assignment[group] == name for demo_id in ids)
                     for name in sorted(_SPLITS)}
    manifest = {"schema_version": SCHEMA_VERSION, "seed": seed, "group_count": len(groups),
                "group_assignment": dict(sorted(assignment.items())), "splits": result_splits}
    return {**manifest, "status": "READY", "split_manifest_sha256": hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}


def evaluate_curriculum_promotion(stage: dict[str, Any], evaluation: dict[str, Any]) -> dict[str, Any]:
    """Promotion requires real independent success labels and non-reward checks."""
    if not isinstance(stage, dict) or not isinstance(evaluation, dict):
        raise DemonstrationError("stage and evaluation must be objects")
    stage_id = _safe_id(stage.get("stage_id"), "stage_id")
    task_id = _safe_id(stage.get("task_id"), "task_id")
    blocker_reasons: list[str] = []
    episodes = evaluation.get("episodes")
    checks = evaluation.get("independent_checks")
    threshold = stage.get("minimum_success_rate")
    budget = stage.get("budget_steps")
    if evaluation.get("simulated") is not False:
        blocker_reasons.append("evaluation_not_real")
    if evaluation.get("independent") is not True:
        blocker_reasons.append("evaluation_not_independent")
    if evaluation.get("task_id") != task_id:
        blocker_reasons.append("evaluation_task_mismatch")
    if not isinstance(evaluation.get("evidence_refs"), list) or not evaluation["evidence_refs"]:
        blocker_reasons.append("evaluation_evidence_missing")
    if not isinstance(episodes, list) or not episodes:
        blocker_reasons.append("episode_outcomes_missing")
        episodes = []
    elif any(not isinstance(row, dict) or type(row.get("success")) is not bool for row in episodes):
        blocker_reasons.append("explicit_boolean_success_labels_required")
    if not isinstance(checks, list) or not checks or any(not isinstance(row, dict)
            or row.get("passed") is not True or row.get("kind") in {"reward", "return", "score"}
            for row in checks):
        blocker_reasons.append("independent_non_reward_checks_not_passed")
    if (isinstance(threshold, bool) or not isinstance(threshold, (int, float))
            or not 0 <= threshold <= 1):
        blocker_reasons.append("valid_success_threshold_required")
    budget_valid = not isinstance(budget, bool) and isinstance(budget, int) and budget >= 1
    if not budget_valid:
        blocker_reasons.append("finite_stage_budget_required")
    for row in episodes:
        if isinstance(row, dict):
            used = row.get("steps")
            if (isinstance(used, bool) or not isinstance(used, int) or used < 0
                    or (budget_valid and used > budget)):
                blocker_reasons.append("episode_exceeds_or_lacks_stage_budget")
                break
    successes = sum(row.get("success") is True for row in episodes if isinstance(row, dict))
    labels_valid = "explicit_boolean_success_labels_required" not in blocker_reasons
    rate = successes / len(episodes) if episodes and labels_valid else None
    if rate is not None and isinstance(threshold, (int, float)) and rate < threshold:
        blocker_reasons.append("success_threshold_not_met")
    return {"schema_version": SCHEMA_VERSION, "stage_id": stage_id, "task_id": task_id,
            "status": "PROMOTED" if not blocker_reasons else "NOT_PROMOTED",
            "promotion_allowed": not blocker_reasons, "episode_count": len(episodes),
            "success_count": successes, "success_rate": rate,
            "budget_steps": budget if isinstance(budget, int) and not isinstance(budget, bool) else None,
            "blockers": sorted(set(blocker_reasons)), "evaluated_at_utc": _utc_now()}


def validate_skill_card(card: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(card, dict):
        raise DemonstrationError("skill card must be an object")
    skill_id = _safe_id(card.get("skill_id"), "skill_id")
    if card.get("origin") not in {"scripted", "learned", "human"}:
        raise DemonstrationError("skill origin must be scripted, learned or human")
    for field in ("preconditions", "postconditions", "fallback", "failure_modes", "validation_refs"):
        value = card.get(field)
        if not isinstance(value, list) or (field != "validation_refs" and not value):
            suffix = " (non-empty)" if field != "validation_refs" else ""
            raise DemonstrationError(f"{field} must be a list{suffix}")
        if any(not isinstance(item, str) or not item.strip() for item in value):
            raise DemonstrationError(f"{field} entries must be non-empty strings")
    timeout = card.get("timeout_frames")
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout < 1:
        raise DemonstrationError("timeout_frames must be a positive integer")
    if card["origin"] == "learned" and not card.get("model_id"):
        raise DemonstrationError("learned skill requires model_id provenance")
    return {"schema_version": SCHEMA_VERSION, **card, "skill_id": skill_id}


def _atomic_create_json(path: Path, value: dict[str, Any]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    except FileExistsError as error:
        raise DemonstrationError("demonstration card already exists; existing data is preserved") from error
    finally:
        if temporary.exists():
            temporary.unlink()
