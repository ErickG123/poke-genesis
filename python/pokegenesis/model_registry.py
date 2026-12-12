"""PG-15 fail-closed training preflight and private model/run artifact registry."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import statistics
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REGISTRY_VERSION = "pg15-model-registry-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SAFE_FORMATS = {"safetensors", "onnx"}


def training_preflight(manifest: dict[str, Any]) -> dict[str, Any]:
    """Fail-closed gate; it never imports a framework or starts a training process."""
    if not isinstance(manifest, dict):
        raise TypeError("training manifest must be an object")
    blockers: list[str] = []
    task = manifest.get("task", {})
    if not isinstance(task, dict) or task.get("status") != "verified_visual" or not task.get("evidence_refs"):
        blockers.append("task_not_verified_visual")
    dataset = manifest.get("dataset", {})
    if (not isinstance(dataset, dict) or dataset.get("status") != "approved"
            or dataset.get("simulated") is not False or not dataset.get("dataset_id")
            or not _is_sha256(dataset.get("split_manifest_sha256"))
            or dataset.get("splits_verified") is not True
            or dataset.get("license_status") not in {"user_owned", "permitted"}
            or dataset.get("access") != "private"):
        blockers.append("real_approved_dataset_missing")
    reward = manifest.get("reward", {})
    if (not isinstance(reward, dict) or reward.get("status") != "approved"
            or reward.get("provenance") not in {"intrinsic_visual", "assisted_declared"}
            or not reward.get("version")):
        blockers.append("approved_reward_missing")
    environment = manifest.get("environment", {})
    if (not isinstance(environment, dict) or environment.get("status") != "validated"
            or environment.get("simulated") is not False or not environment.get("version")):
        blockers.append("real_validated_environment_missing")
    framework = manifest.get("framework", {})
    if (not isinstance(framework, dict) or not framework.get("name")
            or not framework.get("version") or framework.get("lockfile_status") != "verified"):
        blockers.append("framework_not_pinned_and_verified")
    if (not isinstance(manifest.get("code_commit"), str) or not manifest["code_commit"]
            or not _is_sha256(manifest.get("config_sha256"))
            or not _is_sha256(manifest.get("dirty_tree_sha256"))):
        blockers.append("code_config_and_dirty_hashes_required")
    hardware = manifest.get("hardware", {})
    if (not isinstance(hardware, dict) or not hardware.get("cpu")
            or isinstance(hardware.get("ram_bytes"), bool)
            or not isinstance(hardware.get("ram_bytes"), int) or hardware["ram_bytes"] <= 0
            or "gpu" not in hardware):
        blockers.append("hardware_and_resource_inventory_required")
    seeds = manifest.get("seeds")
    if (not isinstance(seeds, list) or len(seeds) < 3
            or any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds)
            or len(set(seeds)) != len(seeds)):
        blockers.append("three_distinct_integer_seeds_required")
    budget = manifest.get("budget", {})
    if (not isinstance(budget, dict) or any(isinstance(budget.get(key), bool)
            or not isinstance(budget.get(key), int) or budget.get(key) <= 0
            for key in ("total_steps", "wall_seconds", "checkpoint_bytes"))):
        blockers.append("finite_step_time_and_storage_budgets_required")
    if manifest.get("mode") != "VISION_ONLY":
        blockers.append("agent_training_requires_vision_only")
    if blockers:
        return {"status": "BLOCKED", "eligible": False, "blockers": sorted(set(blockers)),
                "training_started": False, "registry_version": REGISTRY_VERSION}
    return {"status": "ELIGIBLE_FOR_EXPLICIT_START", "eligible": True, "blockers": [],
            "training_started": False, "registry_version": REGISTRY_VERSION,
            "note": "Preflight does not start training; caller must separately invoke an approved runner."}


def summarize_episodes(episodes: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize recorded episodes only; preserve unknown success values and provenance."""
    if not isinstance(episodes, list) or not episodes:
        return {"status": "NO_EPISODES", "episode_count": 0, "return_mean": None,
                "return_stdev_sample": None, "length_mean": None, "success_rate": None}
    returns: list[float] = []
    lengths: list[int] = []
    successes: list[bool] = []
    simulated_flags: set[bool] = set()
    seeds: set[int] = set()
    for row in episodes:
        if not isinstance(row, dict):
            raise TypeError("episode metrics must be objects")
        episode_id = row.get("episode_id")
        if not isinstance(episode_id, str) or not _ID.fullmatch(episode_id):
            raise ValueError("each episode requires an opaque episode_id")
        total_return = row.get("return")
        length = row.get("length")
        simulated = row.get("simulated")
        seed = row.get("seed")
        success = row.get("success")
        if isinstance(total_return, bool) or not isinstance(total_return, (int, float)) or not math.isfinite(total_return):
            raise ValueError("episode return must be a finite observed metric")
        if isinstance(length, bool) or not isinstance(length, int) or length < 0:
            raise ValueError("episode length must be a non-negative integer")
        if not isinstance(simulated, bool) or isinstance(seed, bool) or not isinstance(seed, int):
            raise TypeError("episode seed must be an integer and simulated provenance explicit")
        if success is not None and not isinstance(success, bool):
            raise ValueError("success must be true/false or unknown (null)")
        returns.append(float(total_return))
        lengths.append(length)
        simulated_flags.add(simulated)
        seeds.add(seed)
        if success is not None:
            successes.append(success)
    if len({row["episode_id"] for row in episodes}) != len(episodes):
        raise ValueError("episode IDs must be unique")
    return {"status": "SUMMARIZED", "episode_count": len(episodes),
            "seed_count": len(seeds), "return_mean": statistics.fmean(returns),
            "return_stdev_sample": statistics.stdev(returns) if len(returns) > 1 else None,
            "length_mean": statistics.fmean(lengths),
            "success_rate": statistics.fmean(successes) if successes else None,
            "success_observed_count": len(successes),
            "simulated": next(iter(simulated_flags)) if len(simulated_flags) == 1 else None,
            "mixed_simulation_provenance": len(simulated_flags) > 1,
            "seeds": sorted(seeds)}


class ModelRegistry:
    """Append-only JSON run/model cards under a caller-selected private root."""

    def __init__(self, private_root: str | Path) -> None:
        self.root = Path(private_root).resolve()

    def append_training_run(self, manifest: dict[str, Any]) -> Path:
        run_id = manifest.get("run_id")
        if not isinstance(run_id, str) or not _ID.fullmatch(run_id):
            raise ValueError("run_id must be an opaque safe ID")
        card = dict(manifest)
        card.setdefault("schema_version", "1.0.0")
        card.setdefault("registry_version", REGISTRY_VERSION)
        card.setdefault("version", 1)
        if isinstance(card["version"], bool) or not isinstance(card["version"], int) or card["version"] < 1:
            raise ValueError("training manifest version must be a positive integer")
        card.setdefault("created_at_utc", _utc_now())
        card["preflight"] = training_preflight(card)
        card.setdefault("status", "PLANNED" if card["preflight"]["eligible"] else "BLOCKED")
        if card["status"] not in {"PLANNED", "BLOCKED"}:
            raise ValueError("PG-15 registry has no training executor; only PLANNED/BLOCKED cards may be appended")
        if card["preflight"]["eligible"] != (card["status"] == "PLANNED"):
            raise ValueError("run status must match the current training preflight")
        card["record_sha256"] = _sha256_json(card)
        return self._append("runs", run_id, f"training-run-v{card['version']}.json", card)

    def register_model(self, model_card: dict[str, Any], artifact_path: str | Path) -> Path:
        model_id = model_card.get("model_id")
        version = model_card.get("version")
        if not isinstance(model_id, str) or not _ID.fullmatch(model_id):
            raise ValueError("model_id must be an opaque safe ID")
        if not isinstance(version, str) or not _ID.fullmatch(version):
            raise ValueError("model version must be an opaque safe ID")
        required = {"algorithm", "framework", "training_run_ids", "dataset_id", "environment_id",
                    "mode", "status", "metrics", "limitations"}
        missing = required - model_card.keys()
        if missing:
            raise ValueError(f"model card missing required fields: {sorted(missing)}")
        if model_card["mode"] != "VISION_ONLY":
            raise ValueError("agent model registration only accepts VISION_ONLY")
        if model_card["status"] not in {"untrained", "blocked"} or model_card["metrics"] is not None:
            raise ValueError("this PG-15 build cannot register trained/evaluated claims or metrics")
        supplied_artifact = Path(artifact_path)
        if supplied_artifact.is_symlink():
            raise ValueError("model artifact symlinks are not allowed")
        artifact = supplied_artifact.resolve(strict=True)
        try:
            artifact.relative_to(self.root)
        except ValueError as error:
            raise ValueError("model artifact must stay under the private registry root") from error
        if not artifact.is_file() or artifact.is_symlink():
            raise ValueError("model artifact must be a regular private file, not a symlink")
        artifact_format = artifact.suffix.lower().lstrip(".")
        if artifact_format not in _SAFE_FORMATS:
            raise ValueError("registry accepts only non-pickle safetensors or ONNX artifact formats")
        card = dict(model_card)
        card.update({"schema_version": "1.0.0", "registry_version": REGISTRY_VERSION,
                     "created_at_utc": _utc_now(), "artifact_sha256": _sha256_file(artifact),
                     "artifact_size_bytes": artifact.stat().st_size,
                     "artifact_format": artifact_format,
                     "artifact_relpath": str(artifact.relative_to(self.root))})
        card["record_sha256"] = _sha256_json(card)
        return self._append("models", model_id, f"modelcard-{version}.json", card)

    def verify_registered_model(self, model_card_path: str | Path) -> dict[str, Any]:
        path = Path(model_card_path).resolve(strict=True)
        try:
            path.relative_to(self.root)
        except ValueError as error:
            raise ValueError("model card must be under the private registry root") from error
        card = json.loads(path.read_text(encoding="utf-8"))
        artifact = (self.root / card["artifact_relpath"]).resolve(strict=True)
        try:
            artifact.relative_to(self.root)
        except ValueError as error:
            raise ValueError("registered artifact path escaped private root") from error
        actual = _sha256_file(artifact)
        return {"status": "PASS" if actual == card.get("artifact_sha256") else "FAIL",
                "expected_sha256": card.get("artifact_sha256"), "actual_sha256": actual,
                "artifact_loaded": False, "deserialization_performed": False}

    def _append(self, category: str, object_id: str, filename: str, value: dict[str, Any]) -> Path:
        folder = self.root / category / object_id
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / filename
        if target.exists():
            raise FileExistsError("registry refuses to overwrite an existing run/model card")
        content = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.rename(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()
        return target


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _sha256_json(value: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
