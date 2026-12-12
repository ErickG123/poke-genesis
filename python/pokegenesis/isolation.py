"""Application-level access modes and fail-closed agent/evaluator boundaries.

This module is policy plumbing, not an OS sandbox and not an agent implementation.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Self

from .emulator import FRAME_CHANNELS, FRAME_HEIGHT, FRAME_WIDTH, validate_input

SCHEMA_VERSION = "1.0.0"
MAX_AGENT_MESSAGE_BYTES = 512 * 1024
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SAFE_FIELD = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
class AccessMode(str, Enum):
    VISION_ONLY = "VISION_ONLY"
    VISION_ORACLE_REWARD = "VISION_ORACLE_REWARD"
    HYBRID = "HYBRID"
    ORACLE_ANALYSIS = "ORACLE_ANALYSIS"


class RewardProvenance(str, Enum):
    NONE = "none"
    INTRINSIC_VISUAL = "intrinsic_visual"
    PRIVILEGED_ORACLE_REWARD = "privileged_oracle_reward"


class Namespace(str, Enum):
    REFERENCE_ATLAS = "reference_atlas"
    OBSERVED_ATLAS = "observed_atlas"
    AGENT_KNOWLEDGE = "agent_knowledge"
    ORACLE_EVAL = "oracle_eval"


_NAMESPACE_PATHS = {
    Namespace.REFERENCE_ATLAS: Path("atlas") / "reference",
    Namespace.OBSERVED_ATLAS: Path("atlas") / "observed",
    Namespace.AGENT_KNOWLEDGE: Path("knowledge"),
    Namespace.ORACLE_EVAL: Path("oracle"),
}


class AccessRole(str, Enum):
    AGENT = "agent"
    EVALUATOR = "evaluator"
    RESEARCHER = "researcher"


@dataclass(frozen=True, slots=True)
class ClosedEpisode:
    """Host-derived capability tied to an unchanged terminal run manifest."""

    run_id: str
    episode_id: str
    manifest_sha256: str
    _manifest_path: Path = field(repr=False, compare=False)

    def verify(self) -> None:
        try:
            raw = self._manifest_path.read_bytes()
            manifest = json.loads(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise AccessDenied("closed-episode evidence is unavailable") from error
        if hashlib.sha256(raw).hexdigest() != self.manifest_sha256:
            raise AccessDenied("closed-episode manifest changed after authorization")
        access = manifest.get("access_control", {})
        if (manifest.get("status") != "COMPLETED" or manifest.get("run_id") != self.run_id
                or manifest.get("session_id") != self.episode_id
                or access.get("session_mode", manifest.get("session_mode")) not in {"agent", "replay"}
                or access.get("valid_for_benchmark") is not True):
            raise AccessDenied("evaluator access requires the same completed, uncontaminated episode")


def closed_episode_from_run(run_dir: str | Path) -> ClosedEpisode:
    manifest_path = Path(run_dir).resolve() / "manifest.json"
    try:
        raw = manifest_path.read_bytes()
        manifest = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AccessDenied("completed run manifest is unavailable") from error
    access = manifest.get("access_control", {})
    if manifest.get("status") != "COMPLETED" or access.get("valid_for_benchmark") is not True:
        raise AccessDenied("evaluator access requires a completed, non-invalidated run")
    run_id = _require_id(manifest.get("run_id"), "run_id")
    episode_id = _require_id(manifest.get("session_id"), "episode_id")
    if access.get("session_mode", manifest.get("session_mode")) not in {"agent", "replay"}:
        raise AccessDenied("evaluator only accepts a closed competitive or replay episode")
    token = ClosedEpisode(run_id, episode_id, hashlib.sha256(raw).hexdigest(), manifest_path)
    token.verify()
    return token


class AccessDenied(PermissionError):
    """The requested field, mode, namespace, or operation is not authorized."""


class IsolationContractError(ValueError):
    """A mode-specific contract is incomplete or malformed."""


def load_default_hybrid_policy() -> dict[str, Any]:
    """Load the versioned, deny-by-default policy from a fixed source-controlled path."""
    repo_root = Path(__file__).resolve().parents[2]
    path = repo_root / "configs" / "access-modes" / "hybrid-default-v1.json"
    raw = path.read_bytes()
    policy = json.loads(raw.decode("utf-8"))
    if set(policy) != {"schema_version", "policy_version", "allowed_fields", "default"}:
        raise IsolationContractError("HYBRID policy fields do not match the closed contract")
    if policy["schema_version"] != SCHEMA_VERSION or policy["default"] != "deny":
        raise IsolationContractError("HYBRID policy must be versioned and deny by default")
    version = _require_id(policy["policy_version"], "hybrid policy version")
    fields = policy["allowed_fields"]
    if not isinstance(fields, list) or any(not isinstance(name, str) or not _SAFE_FIELD.fullmatch(name) for name in fields):
        raise IsolationContractError("HYBRID policy allowlist must be safe field names")
    if len(set(fields)) != len(fields):
        raise IsolationContractError("HYBRID policy allowlist contains duplicate fields")
    return {"policy_version": version, "allowed_fields": tuple(sorted(fields)),
            "policy_sha256": hashlib.sha256(raw).hexdigest()}


def _require_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SAFE_ID.fullmatch(value):
        raise IsolationContractError(f"{field} must be an opaque safe identifier")
    return value


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _scalar(value: Any, field: str) -> bool | int | float:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if abs(value) > 2**53:
            raise IsolationContractError(f"{field} is outside the safe scalar range")
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    raise IsolationContractError(f"{field} must be a finite JSON scalar")


def project_reward(mode: AccessMode | str, reward: Mapping[str, Any] | None) -> dict[str, Any] | None:
    access_mode = AccessMode(mode)
    if access_mode == AccessMode.ORACLE_ANALYSIS:
        raise AccessDenied("ORACLE_ANALYSIS has no agent reward channel")
    if reward is None:
        return None
    if not isinstance(reward, Mapping) or set(reward) != {"value", "provenance", "method_id"}:
        raise AccessDenied("reward contains unsupported fields")
    try:
        provenance = RewardProvenance(reward["provenance"])
    except (ValueError, TypeError) as error:
        raise IsolationContractError("reward provenance is unsupported") from error
    if provenance == RewardProvenance.NONE:
        raise IsolationContractError("a present reward cannot have provenance none")
    if access_mode == AccessMode.VISION_ONLY and provenance != RewardProvenance.INTRINSIC_VISUAL:
        raise AccessDenied("VISION_ONLY refuses privileged reward")
    if access_mode == AccessMode.VISION_ORACLE_REWARD and provenance != RewardProvenance.PRIVILEGED_ORACLE_REWARD:
        raise AccessDenied("VISION_ORACLE_REWARD accepts only its declared privileged reward channel")
    if access_mode == AccessMode.HYBRID and provenance == RewardProvenance.PRIVILEGED_ORACLE_REWARD:
        raise AccessDenied("HYBRID privileged reward is not enabled in this contract revision")
    return {
        "value": _scalar(reward["value"], "reward.value"),
        "provenance": provenance.value,
        "method_id": _require_id(reward["method_id"], "reward.method_id"),
    }


def build_agent_payload(
    mode: AccessMode | str,
    *,
    run_id: str,
    episode_id: str,
    pixels_rgb8: bytes,
    action_history: Sequence[Mapping[str, Any]],
    reward: Mapping[str, Any] | None = None,
    hybrid_fields: Mapping[str, Any] | None = None,
    hybrid_allowlist: Iterable[str] = (),
    hybrid_policy_version: str | None = None,
    hybrid_policy_sha256: str | None = None,
) -> dict[str, Any]:
    """Project only explicitly supported agent inputs into the v1 wire contract."""
    access_mode = AccessMode(mode)
    if access_mode == AccessMode.ORACLE_ANALYSIS:
        raise AccessDenied("ORACLE_ANALYSIS has no agent input contract")
    _require_id(run_id, "run_id")
    _require_id(episode_id, "episode_id")
    if not isinstance(pixels_rgb8, bytes) or len(pixels_rgb8) != FRAME_WIDTH * FRAME_HEIGHT * FRAME_CHANNELS:
        raise IsolationContractError("pixels_rgb8 must contain one complete 240x160 RGB8 frame")

    projected_history: list[dict[str, Any]] = []
    for index, action in enumerate(action_history):
        if not isinstance(action, Mapping) or set(action) != {"action_id", "button_mask", "hold_frames"}:
            raise AccessDenied("action history contains unsupported or privileged fields")
        action_id = _require_id(action["action_id"], f"action_history[{index}].action_id")
        mask = validate_input(action["button_mask"])
        frames = action["hold_frames"]
        if isinstance(frames, bool) or not isinstance(frames, int) or not 1 <= frames <= 60_000:
            raise IsolationContractError("hold_frames must be an integer from 1 to 60000")
        projected_history.append({"action_id": action_id, "button_mask": mask, "hold_frames": frames})

    projected_reward = project_reward(access_mode, reward)

    raw_hybrid = dict(hybrid_fields or {})
    allowlist = set(hybrid_allowlist)
    if access_mode != AccessMode.HYBRID and raw_hybrid:
        raise AccessDenied("hybrid fields are not allowed in this access mode")
    if access_mode != AccessMode.HYBRID and (allowlist or hybrid_policy_version or hybrid_policy_sha256):
        raise AccessDenied("hybrid policy is not allowed in this access mode")
    hybrid_policy: dict[str, Any] | None = None
    if access_mode == AccessMode.HYBRID:
        if not hybrid_policy_version or not hybrid_policy_sha256:
            raise IsolationContractError("HYBRID mode requires a hashed, versioned allowlist")
        _require_id(hybrid_policy_version, "hybrid_policy_version")
        if not isinstance(hybrid_policy_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", hybrid_policy_sha256):
            raise IsolationContractError("HYBRID policy requires a SHA-256")
        hybrid_policy = {
            "policy_version": hybrid_policy_version,
            "policy_sha256": hybrid_policy_sha256,
            "allowed_fields": sorted(allowlist),
        }
    projected_hybrid: dict[str, dict[str, Any]] = {}
    for name, value in raw_hybrid.items():
        if not isinstance(name, str) or not _SAFE_FIELD.fullmatch(name):
            raise IsolationContractError("hybrid field names must be safe lowercase identifiers")
        if name not in allowlist:
            raise AccessDenied("HYBRID field is not allowlisted")
        projected_hybrid[name] = {
            "value": _scalar(value, f"hybrid_fields.{name}"),
            "provenance": "privileged_allowlisted",
            "policy_version": hybrid_policy_version,
        }

    payload = {
        "schema_version": SCHEMA_VERSION,
        "message_id": "agent-message-" + uuid.uuid4().hex,
        "run_id": run_id,
        "episode_id": episode_id,
        "access_mode": access_mode.value,
        "observation": {
            "pixel_format": "RGB8",
            "shape": [FRAME_HEIGHT, FRAME_WIDTH, FRAME_CHANNELS],
            "pixels_rgb8_base64": base64.b64encode(pixels_rgb8).decode("ascii"),
            "action_history": projected_history,
        },
        "reward": projected_reward,
        "hybrid_fields": projected_hybrid,
        "hybrid_policy": hybrid_policy,
    }
    validate_agent_payload(payload, trusted_hybrid_policy=hybrid_policy)
    return payload


def validate_agent_payload(
    payload: Mapping[str, Any],
    *,
    trusted_hybrid_policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate the deny-by-default v1 agent envelope; never accepts ORACLE_ANALYSIS."""
    required = {
        "schema_version", "message_id", "run_id", "episode_id", "access_mode",
        "observation", "reward", "hybrid_fields", "hybrid_policy",
    }
    if not isinstance(payload, Mapping) or set(payload) != required:
        raise AccessDenied("agent payload fields do not match the closed v1 schema")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise IsolationContractError("unsupported agent payload schema version")
    for field_name in ("message_id", "run_id", "episode_id"):
        _require_id(payload[field_name], field_name)
    try:
        mode = AccessMode(payload["access_mode"])
    except (ValueError, TypeError) as error:
        raise IsolationContractError("unsupported agent access mode") from error
    if mode == AccessMode.ORACLE_ANALYSIS:
        raise AccessDenied("ORACLE_ANALYSIS cannot enter the agent channel")
    observation = payload["observation"]
    if not isinstance(observation, Mapping) or set(observation) != {
        "pixel_format", "shape", "pixels_rgb8_base64", "action_history"
    }:
        raise AccessDenied("observation fields do not match the closed v1 schema")
    if observation["pixel_format"] != "RGB8" or observation["shape"] != [FRAME_HEIGHT, FRAME_WIDTH, FRAME_CHANNELS]:
        raise IsolationContractError("agent observation must be 240x160 RGB8")
    encoded = observation["pixels_rgb8_base64"]
    if not isinstance(encoded, str) or len(encoded) > MAX_AGENT_MESSAGE_BYTES:
        raise IsolationContractError("pixel payload is not bounded base64 text")
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as error:
        raise IsolationContractError("pixel payload is not valid base64") from error
    if len(decoded) != FRAME_WIDTH * FRAME_HEIGHT * FRAME_CHANNELS:
        raise IsolationContractError("decoded pixels do not match the declared frame shape")
    history = observation["action_history"]
    if not isinstance(history, list):
        raise IsolationContractError("action_history must be a list")
    for action in history:
        if not isinstance(action, Mapping) or set(action) != {"action_id", "button_mask", "hold_frames"}:
            raise AccessDenied("action history fields are not allowlisted")
        _require_id(action["action_id"], "action_id")
        validate_input(action["button_mask"])
        frames = action["hold_frames"]
        if isinstance(frames, bool) or not isinstance(frames, int) or not 1 <= frames <= 60_000:
            raise IsolationContractError("invalid action history hold_frames")
    reward = payload["reward"]
    if reward is not None:
        if not isinstance(reward, Mapping) or set(reward) != {"value", "provenance", "method_id"}:
            raise AccessDenied("reward fields are not allowlisted")
        provenance = RewardProvenance(reward["provenance"])
        _scalar(reward["value"], "reward.value")
        _require_id(reward["method_id"], "reward.method_id")
        if mode == AccessMode.VISION_ONLY and provenance == RewardProvenance.PRIVILEGED_ORACLE_REWARD:
            raise AccessDenied("VISION_ONLY payload contains privileged reward")
        if mode == AccessMode.VISION_ORACLE_REWARD and provenance != RewardProvenance.PRIVILEGED_ORACLE_REWARD:
            raise AccessDenied("reward provenance does not match declared mode")
        if mode == AccessMode.HYBRID and provenance == RewardProvenance.PRIVILEGED_ORACLE_REWARD:
            raise AccessDenied("HYBRID privileged reward is not enabled in this contract revision")
        if provenance == RewardProvenance.NONE:
            raise IsolationContractError("present reward cannot use none provenance")
    hybrid = payload["hybrid_fields"]
    if not isinstance(hybrid, Mapping):
        raise IsolationContractError("hybrid_fields must be an object")
    if mode != AccessMode.HYBRID and hybrid:
        raise AccessDenied("non-HYBRID payload contains hybrid fields")
    policy = payload["hybrid_policy"]
    if mode != AccessMode.HYBRID and policy is not None:
        raise AccessDenied("non-HYBRID payload contains hybrid policy metadata")
    if mode == AccessMode.HYBRID:
        if not isinstance(policy, Mapping) or set(policy) != {"policy_version", "policy_sha256", "allowed_fields"}:
            raise AccessDenied("HYBRID payload requires its separate versioned allowlist")
        _require_id(policy["policy_version"], "hybrid policy version")
        if not isinstance(policy["policy_sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", policy["policy_sha256"]):
            raise IsolationContractError("invalid HYBRID policy SHA-256")
        allowed_fields = policy["allowed_fields"]
        if (not isinstance(allowed_fields, list)
                or any(not isinstance(name, str) or not _SAFE_FIELD.fullmatch(name) for name in allowed_fields)
                or len(set(allowed_fields)) != len(allowed_fields)):
            raise IsolationContractError("invalid HYBRID field allowlist")
        if trusted_hybrid_policy is not None:
            expected_policy = {
                "policy_version": trusted_hybrid_policy.get("policy_version"),
                "policy_sha256": trusted_hybrid_policy.get("policy_sha256"),
                "allowed_fields": sorted(trusted_hybrid_policy.get("allowed_fields", ())),
            }
            if dict(policy) != expected_policy:
                raise AccessDenied("HYBRID payload policy does not match the trusted run configuration")
    for name, field_value in hybrid.items():
        if not isinstance(name, str) or not _SAFE_FIELD.fullmatch(name):
            raise IsolationContractError("unsafe hybrid field name")
        if not isinstance(field_value, Mapping) or set(field_value) != {"value", "provenance", "policy_version"}:
            raise AccessDenied("hybrid field provenance is incomplete")
        if field_value["provenance"] != "privileged_allowlisted":
            raise IsolationContractError("hybrid field provenance is invalid")
        _scalar(field_value["value"], f"hybrid_fields.{name}.value")
        policy_version = _require_id(field_value["policy_version"], "hybrid policy version")
        if mode != AccessMode.HYBRID or name not in policy["allowed_fields"] or policy_version != policy["policy_version"]:
            raise AccessDenied("HYBRID field is outside the payload's versioned allowlist")
    return dict(payload)


def build_evaluator_payload(
    *,
    evaluation_id: str,
    closed_episode: ClosedEpisode,
    contestant_artifact_sha256: str,
    oracle_result: Mapping[str, Any],
    evaluator_version: str,
) -> dict[str, Any]:
    if not isinstance(closed_episode, ClosedEpisode):
        raise AccessDenied("a host-verified closed episode capability is required")
    closed_episode.verify()
    for field_name, value in (("evaluation_id", evaluation_id), ("run_id", closed_episode.run_id),
                              ("episode_id", closed_episode.episode_id),
                              ("evaluator_version", evaluator_version)):
        _require_id(value, field_name)
    if not isinstance(contestant_artifact_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", contestant_artifact_sha256):
        raise IsolationContractError("contestant artifact must be identified by a SHA-256")
    if not isinstance(oracle_result, Mapping) or set(oracle_result) != {"value", "provenance", "source_id"}:
        raise AccessDenied("evaluator result fields do not match the closed schema")
    if oracle_result["provenance"] != "oracle_eval":
        raise IsolationContractError("evaluator result requires oracle_eval provenance")
    _require_id(oracle_result["source_id"], "oracle source id")
    return {
        "schema_version": SCHEMA_VERSION,
        "evaluation_id": evaluation_id,
        "run_id": closed_episode.run_id,
        "episode_id": closed_episode.episode_id,
        "evaluator_version": evaluator_version,
        "contestant_artifact_sha256": contestant_artifact_sha256,
        "oracle_result": {"value": _scalar(oracle_result["value"], "oracle_result.value"),
                          "provenance": "oracle_eval", "source_id": oracle_result["source_id"]},
    }


def validate_evaluator_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema_version", "evaluation_id", "run_id", "episode_id", "evaluator_version",
                "contestant_artifact_sha256", "oracle_result"}
    if not isinstance(payload, Mapping) or set(payload) != required:
        raise AccessDenied("evaluator payload fields do not match its separate schema")
    if payload["schema_version"] != SCHEMA_VERSION:
        raise IsolationContractError("unsupported evaluator schema version")
    for field_name in ("evaluation_id", "run_id", "episode_id", "evaluator_version"):
        _require_id(payload[field_name], field_name)
    digest = payload["contestant_artifact_sha256"]
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise IsolationContractError("invalid contestant artifact SHA-256")
    result = payload["oracle_result"]
    if not isinstance(result, Mapping) or set(result) != {"value", "provenance", "source_id"}:
        raise AccessDenied("oracle result fields do not match its separate schema")
    if result["provenance"] != "oracle_eval":
        raise IsolationContractError("oracle result provenance is required")
    _scalar(result["value"], "oracle_result.value")
    _require_id(result["source_id"], "oracle source id")
    return dict(payload)


_ACCESS: dict[AccessRole, dict[Namespace, frozenset[str]]] = {
    AccessRole.AGENT: {
        Namespace.OBSERVED_ATLAS: frozenset({"read"}),
        Namespace.AGENT_KNOWLEDGE: frozenset({"read", "write"}),
    },
    AccessRole.EVALUATOR: {
        Namespace.REFERENCE_ATLAS: frozenset({"read"}),
        Namespace.OBSERVED_ATLAS: frozenset({"read"}),
        Namespace.AGENT_KNOWLEDGE: frozenset({"read"}),
        Namespace.ORACLE_EVAL: frozenset({"read", "write"}),
    },
    AccessRole.RESEARCHER: {
        Namespace.REFERENCE_ATLAS: frozenset({"read", "write"}),
        Namespace.OBSERVED_ATLAS: frozenset({"read", "write"}),
        Namespace.AGENT_KNOWLEDGE: frozenset({"read", "write"}),
    },
}


def authorize_namespace(
    role: AccessRole | str,
    namespace: Namespace | str,
    operation: str,
    *,
    closed_episode: ClosedEpisode | None = None,
) -> tuple[AccessRole, Namespace]:
    try:
        parsed_role = AccessRole(role)
        parsed_namespace = Namespace(namespace)
    except (TypeError, ValueError) as error:
        raise AccessDenied("unknown role or namespace") from error
    if operation not in {"read", "write"}:
        raise AccessDenied("operation is not supported")
    if parsed_role == AccessRole.EVALUATOR:
        if not isinstance(closed_episode, ClosedEpisode):
            raise AccessDenied("evaluator namespaces require a host-verified closed episode")
        closed_episode.verify()
    if operation not in _ACCESS[parsed_role].get(parsed_namespace, frozenset()):
        raise AccessDenied("role is not authorized for this namespace operation")
    return parsed_role, parsed_namespace


def open_namespace(
    root: str | Path,
    role: AccessRole | str,
    namespace: Namespace | str,
    operation: str,
    *,
    closed_episode: ClosedEpisode | None = None,
):
    """Open a physically separate private EventStore only after application ACL."""
    parsed_role, parsed_namespace = authorize_namespace(role, namespace, operation, closed_episode=closed_episode)
    from .event_store import EventStore

    base = Path(root).expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    target = base / _NAMESPACE_PATHS[parsed_namespace]
    resolved = target.resolve()
    if not resolved.is_relative_to(base):
        raise AccessDenied("namespace path escapes its configured root")
    target.mkdir(parents=True, exist_ok=True)
    resolved = target.resolve()
    if not resolved.is_relative_to(base):
        raise AccessDenied("namespace path escapes its configured root")
    return NamespaceHandle(EventStore(resolved), parsed_role, parsed_namespace, operation, closed_episode)


def open_private_namespace(
    role: AccessRole | str,
    namespace: Namespace | str,
    operation: str,
    *,
    closed_episode: ClosedEpisode | None = None,
) -> NamespaceHandle:
    """Production router with a fixed private root; the agent supplies no paths."""
    repo_root = Path(__file__).resolve().parents[2]
    root = repo_root / ".local"
    return open_namespace(root, role, namespace, operation, closed_episode=closed_episode)


def _contains_privileged_provenance(value: Any) -> bool:
    if isinstance(value, Mapping):
        for key, item in value.items():
            normalized = str(key).casefold()
            if (normalized in {"access_namespace", "source_namespace", "origin_namespace", "namespace"}
                    and isinstance(item, str)
                    and item in {Namespace.REFERENCE_ATLAS.value, Namespace.ORACLE_EVAL.value}):
                return True
            if normalized in {"privileged", "oracle_derived", "reference_derived"} and item is True:
                return True
            if (normalized in {"kind", "provenance", "source"} and isinstance(item, str)
                    and item.casefold() in {"oracle", "oracle_eval", "reference_atlas", "privileged_oracle",
                                            "privileged_oracle_reward"}):
                return True
            if _contains_privileged_provenance(item):
                return True
    elif isinstance(value, (list, tuple)):
        return any(_contains_privileged_provenance(item) for item in value)
    return False


@dataclass
class NamespaceHandle:
    """Narrow app API over one namespace DB; not a filesystem security boundary."""

    _store: Any
    role: AccessRole
    namespace: Namespace
    operation: str
    closed_episode: ClosedEpisode | None

    def _check(self, action: str) -> None:
        if self.operation != action:
            raise AccessDenied(f"namespace handle is not open for {action}")
        authorize_namespace(self.role, self.namespace, action, closed_episode=self.closed_episode)

    def store_record(self, record: Mapping[str, Any]) -> dict[str, Any]:
        self._check("write")
        if (self.namespace == Namespace.AGENT_KNOWLEDGE and isinstance(record, Mapping)
                and record.get("record_type") == "knowledge"):
            raise AccessDenied("agent_knowledge records must be written through the normalized KnowledgeGraph API")
        if self.namespace in {Namespace.AGENT_KNOWLEDGE, Namespace.OBSERVED_ATLAS} and _contains_privileged_provenance(record):
            raise AccessDenied("privileged provenance cannot be written to an agent-accessible namespace")
        return self._store.store_record(record)

    def store_knowledge_record(
        self, record: Mapping[str, Any], *, entity_type: str, variant_id: str,
        context_id: str, edges: Iterable[Mapping[str, Any]] = (),
    ) -> dict[str, Any]:
        self._check("write")
        if self.namespace != Namespace.AGENT_KNOWLEDGE:
            raise AccessDenied("knowledge graph writes are restricted to agent_knowledge")
        if _contains_privileged_provenance(record) or _contains_privileged_provenance(edges):
            raise AccessDenied("privileged provenance cannot enter agent_knowledge")
        return self._store.store_knowledge_record(
            record, entity_type=entity_type, variant_id=variant_id,
            context_id=context_id, edges=edges,
        )

    def query_knowledge_nodes(self, *, entity_type: str | None = None,
                              variant_id: str | None = None, context_id: str | None = None,
                              search: str | None = None, limit: int = 100,
                              include_history: bool = False) -> list[dict[str, Any]]:
        self._check("read")
        if self.namespace != Namespace.AGENT_KNOWLEDGE:
            raise AccessDenied("knowledge graph queries are restricted to agent_knowledge")
        return self._store.query_knowledge_nodes(entity_type=entity_type, variant_id=variant_id,
                                                 context_id=context_id, search=search, limit=limit,
                                                 include_history=include_history)

    def query_knowledge_edges(self, *, source_id: str | None = None,
                              relation: str | None = None, target_ref: str | None = None,
                              limit: int = 1000) -> list[dict[str, Any]]:
        self._check("read")
        if self.namespace != Namespace.AGENT_KNOWLEDGE:
            raise AccessDenied("knowledge graph queries are restricted to agent_knowledge")
        return self._store.query_knowledge_edges(source_id=source_id, relation=relation,
                                                 target_ref=target_ref, limit=limit)

    def verify_knowledge_indexes(self) -> dict[str, Any]:
        self._check("read")
        if self.namespace != Namespace.AGENT_KNOWLEDGE:
            raise AccessDenied("knowledge graph integrity is restricted to agent_knowledge")
        return self._store.verify_knowledge_indexes()

    def append_event(self, event: Mapping[str, Any]) -> dict[str, Any]:
        self._check("write")
        if self.namespace in {Namespace.AGENT_KNOWLEDGE, Namespace.OBSERVED_ATLAS} and _contains_privileged_provenance(event):
            raise AccessDenied("privileged provenance cannot be written to an agent-accessible namespace")
        return self._store.append_event(event)

    def store_blob(self, data: bytes, **metadata: Any) -> dict[str, Any]:
        self._check("write")
        if self.namespace in {Namespace.AGENT_KNOWLEDGE, Namespace.OBSERVED_ATLAS} and _contains_privileged_provenance(metadata):
            raise AccessDenied("privileged provenance cannot be written to an agent-accessible namespace")
        metadata.pop("access_namespace", None)
        return self._store.store_blob(data, access_namespace=self.namespace.value, **metadata)

    def get_record(self, record_id: str, version: int | None = None) -> dict[str, Any] | None:
        self._check("read")
        return self._store.get_record(record_id, version)

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        self._check("read")
        return self._store.get_event(event_id)

    def query_events(self, *, run_id: str | None = None, event_type: str | None = None,
                     limit: int = 1000) -> list[dict[str, Any]]:
        self._check("read")
        return self._store.query_events(run_id=run_id, event_type=event_type, limit=limit)

    def query_records(self, *, search: str | None = None, record_type: str | None = None,
                      limit: int = 100) -> list[dict[str, Any]]:
        self._check("read")
        return self._store.query_records(search=search, record_type=record_type, limit=limit)

    def verify_integrity(self) -> dict[str, Any]:
        self._check("read")
        return self._store.verify_integrity()

    def read_blob(self, digest: str) -> bytes:
        self._check("read")
        return self._store.read_blob(digest)

    def close(self) -> None:
        self._store.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


def _worker_environment() -> dict[str, str]:
    return {
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "WINDIR": os.environ.get("WINDIR", ""),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    }


def _stage_protocol_worker(temp_root: Path, script_name: str) -> str:
    """Stage only non-private source files and return a path relative to the worker cwd."""
    repo_root = Path(__file__).resolve().parents[2]
    for relative in (
        Path("scripts") / script_name,
        Path("python") / "pokegenesis" / "__init__.py",
        Path("python") / "pokegenesis" / "emulator.py",
        Path("python") / "pokegenesis" / "isolation.py",
    ):
        source = repo_root / relative
        destination = temp_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    return str(Path("scripts") / script_name)


def _leakage_channel(payload: Mapping[str, Any]) -> str:
    aliases = {"tool_result": "tool", "oracle_score": "evaluator_result", "variant_filename": "filename"}
    allowed = {"filename", "metadata", "info", "debug", "logs", "prompt", "tool", "cache",
               "embedding", "namespace", "evaluator_result"}
    reward = payload.get("reward")
    mode = payload.get("access_mode")
    if isinstance(reward, Mapping):
        provenance = reward.get("provenance")
        if ((mode == AccessMode.VISION_ONLY.value and provenance == RewardProvenance.PRIVILEGED_ORACLE_REWARD.value)
                or (mode == AccessMode.VISION_ORACLE_REWARD.value
                    and provenance != RewardProvenance.PRIVILEGED_ORACLE_REWARD.value)
                or (mode == AccessMode.HYBRID.value
                    and provenance == RewardProvenance.PRIVILEGED_ORACLE_REWARD.value)):
            return "reward"
    def walk(value: Any):
        if isinstance(value, Mapping):
            for key, item in value.items():
                normalized = str(key).casefold()
                mapped = aliases.get(normalized, normalized)
                if mapped in allowed:
                    yield mapped
                yield from walk(item)
        elif isinstance(value, list):
            for item in value:
                yield from walk(item)
    return next(walk(payload), "info")


def _validate_audit_run_context(run_dir: str | Path, payload: Mapping[str, Any]) -> None:
    manifest = json.loads((Path(run_dir).resolve() / "manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("run_id") != payload.get("run_id")
            or manifest.get("session_id") != payload.get("episode_id")):
        raise IsolationContractError("trusted run directory does not match agent message IDs")


def run_agent_worker(
    payload: Mapping[str, Any],
    *,
    timeout_seconds: float = 5.0,
    audit_run_dir: str | Path | None = None,
    hybrid_policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Send one validated message to the fixed synthetic protocol worker.

    The worker acknowledges protocol receipt only; it does not run or simulate a policy.
    """
    if audit_run_dir is not None:
        if not isinstance(payload, Mapping):
            raise IsolationContractError("trusted audit context requires an object payload")
        _validate_audit_run_context(audit_run_dir, payload)
    try:
        if isinstance(payload, Mapping) and payload.get("access_mode") == AccessMode.HYBRID.value:
            trusted_policy = dict(hybrid_policy) if hybrid_policy is not None else load_default_hybrid_policy()
            normalized = validate_agent_payload(payload, trusted_hybrid_policy=trusted_policy)
        else:
            normalized = validate_agent_payload(payload)
    except AccessDenied:
        if audit_run_dir is not None:
            invalidate_run_for_leakage(audit_run_dir, channel=_leakage_channel(payload))
        raise
    data = (json.dumps(normalized, separators=(",", ":"), ensure_ascii=True) + "\n").encode("utf-8")
    if len(data) > MAX_AGENT_MESSAGE_BYTES:
        raise IsolationContractError("agent message exceeds 512 KiB")
    temp_dir = tempfile.TemporaryDirectory(prefix="pg06-agent-worker-")
    try:
        working_dir = Path(temp_dir.name)
        worker_script = _stage_protocol_worker(working_dir, "pg06_agent_worker.py")
        env = _worker_environment()
        result = subprocess.run(
            [sys.executable, "-I", "-S", worker_script],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=temp_dir.name,
            env=env,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError("agent protocol worker timed out") from error
    finally:
        temp_dir.cleanup()
    if result.returncode != 0 or len(result.stdout) > 4096:
        raise IsolationContractError("agent protocol worker rejected the message")
    try:
        response = json.loads(result.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise IsolationContractError("agent protocol worker returned invalid JSON") from error
    if not isinstance(response, dict) or set(response) != {"schema_version", "status", "message_id", "access_mode"}:
        raise IsolationContractError("agent protocol worker response fields are not allowlisted")
    if response["schema_version"] != SCHEMA_VERSION or response["status"] != "INPUT_ACCEPTED":
        raise IsolationContractError("agent protocol worker returned an invalid receipt")
    if response["message_id"] != normalized["message_id"] or response["access_mode"] != normalized["access_mode"]:
        raise IsolationContractError("agent protocol worker receipt does not correlate to the message")
    return response


def run_evaluator_worker(
    payload: Mapping[str, Any],
    *,
    closed_episode: ClosedEpisode,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """Validate a post-episode evaluator message in a distinct fixed subprocess.

    The process acknowledges contract receipt; it does not access an oracle or calculate a score.
    """
    if not isinstance(closed_episode, ClosedEpisode):
        raise AccessDenied("evaluator process requires a host-verified closed episode")
    closed_episode.verify()
    normalized = validate_evaluator_payload(payload)
    if normalized["run_id"] != closed_episode.run_id or normalized["episode_id"] != closed_episode.episode_id:
        raise AccessDenied("evaluator payload does not match the host-verified closed episode")
    data = (json.dumps(normalized, separators=(",", ":"), ensure_ascii=True) + "\n").encode("utf-8")
    if len(data) > 64 * 1024:
        raise IsolationContractError("evaluator message exceeds 64 KiB")
    temp_dir = tempfile.TemporaryDirectory(prefix="pg06-evaluator-worker-")
    try:
        working_dir = Path(temp_dir.name)
        worker_script = _stage_protocol_worker(working_dir, "pg06_evaluator_worker.py")
        result = subprocess.run(
            [sys.executable, "-I", "-S", worker_script],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=temp_dir.name,
            env=_worker_environment(),
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError("evaluator protocol worker timed out") from error
    finally:
        temp_dir.cleanup()
    if result.returncode != 0 or len(result.stdout) > 4096:
        raise IsolationContractError("evaluator protocol worker rejected the message")
    try:
        response = json.loads(result.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise IsolationContractError("evaluator worker returned invalid JSON") from error
    expected = {"schema_version", "status", "evaluation_id", "provenance"}
    if not isinstance(response, dict) or set(response) != expected:
        raise IsolationContractError("evaluator worker response fields are not allowlisted")
    if (response["schema_version"] != SCHEMA_VERSION or response["status"] != "INPUT_ACCEPTED"
            or response["evaluation_id"] != normalized["evaluation_id"]
            or response["provenance"] != "oracle_eval"):
        raise IsolationContractError("evaluator receipt does not correlate to the post-episode message")
    return response


def invalidate_run_for_leakage(
    run_dir: str | Path,
    *,
    channel: str,
    evidence_sha256: str | None = None,
) -> dict[str, Any]:
    """Mark a run terminally ineligible without persisting the leaked value."""
    allowed_channels = {"filename", "metadata", "info", "debug", "logs", "reward", "prompt",
                        "tool", "cache", "embedding", "namespace", "evaluator_result"}
    if channel not in allowed_channels:
        raise IsolationContractError("leakage channel is not in the audit allowlist")
    if evidence_sha256 is not None and not re.fullmatch(r"[a-f0-9]{64}", evidence_sha256):
        raise IsolationContractError("evidence reference must be a SHA-256")
    root = Path(run_dir).resolve()
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    previous_status = manifest.get("status")
    audit = {
        "event_id": "event-leakage-" + uuid.uuid4().hex,
        "schema_version": SCHEMA_VERSION,
        "event_type": "run_invalidated_leakage",
        "timestamp_utc": _utc_now(),
        "source": "pg06_isolation",
        "session_id": manifest.get("session_id"),
        "previous_status": previous_status,
        "status": "INVALID_LEAKAGE",
        "reason": "leakage_detected",
        "channel": channel,
        "evidence_sha256": evidence_sha256,
        "provenance": "synthetic_canary_audit" if evidence_sha256 is None else "leakage_audit",
    }
    manifest["status"] = "INVALID_LEAKAGE"
    access_control = manifest.setdefault("access_control", {})
    if not isinstance(access_control, dict):
        raise IsolationContractError("manifest access_control must be an object")
    access_control["valid_for_benchmark"] = False
    manifest["invalidation"] = {key: audit[key] for key in ("reason", "channel", "timestamp_utc", "evidence_sha256")}
    temporary = manifest_path.with_name(f".{manifest_path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, manifest_path)
    audit_path = root / "isolation-events.jsonl"
    with audit_path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(audit, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return {"status": "INVALID_LEAKAGE", "valid_for_benchmark": False, "channel": channel,
            "event_id": audit["event_id"], "audit_path": str(audit_path)}


def benchmark_eligibility(manifest: Mapping[str, Any]) -> tuple[bool, str | None]:
    access = manifest.get("access_control", {})
    if not isinstance(access, Mapping):
        return False, "invalid_access_control"
    if manifest.get("status") == "INVALID_LEAKAGE" or access.get("valid_for_benchmark", manifest.get("valid_for_benchmark")) is False:
        return False, "leakage_detected"
    if manifest.get("status") != "COMPLETED":
        return False, "episode_not_completed"
    if access.get("valid_for_benchmark", manifest.get("valid_for_benchmark")) is not True:
        return False, "run_not_marked_benchmark_eligible"
    access_mode = access.get("access_mode", manifest.get("access_mode"))
    session_mode = access.get("session_mode", manifest.get("session_mode"))
    reward = access.get("reward_provenance", manifest.get("reward_provenance"))
    if access_mode not in {mode.value for mode in AccessMode if mode != AccessMode.ORACLE_ANALYSIS}:
        return False, "missing_or_invalid_access_mode"
    if session_mode != "agent":
        return False, "not_a_competitive_agent_run"
    if manifest.get("simulated") is not False:
        return False, "simulation_status_not_real"
    mode = AccessMode(access_mode)
    if mode == AccessMode.VISION_ONLY and reward not in {"none", "intrinsic_visual"}:
        return False, "reward_provenance_conflicts_with_mode"
    if mode == AccessMode.VISION_ORACLE_REWARD and reward != RewardProvenance.PRIVILEGED_ORACLE_REWARD.value:
        return False, "reward_provenance_conflicts_with_mode"
    if mode == AccessMode.HYBRID and reward == RewardProvenance.PRIVILEGED_ORACLE_REWARD.value:
        return False, "reward_provenance_conflicts_with_mode"
    return True, None


def opaque_sha256(value: bytes) -> str:
    """Hash an evidence blob without exposing its content."""
    return hashlib.sha256(value).hexdigest()
