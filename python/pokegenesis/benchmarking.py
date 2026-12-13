"""Fail-closed PG-30 protocol validation and benchmark readiness audit."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import platform
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXPECTED_GROUPS = {
    "random",
    "rules_only",
    "rl",
    "scientist_full",
    "scientist_no_branches",
    "scientist_no_memory",
    "scientist_no_curiosity",
    "scientist_no_world_model",
    "scientist_llm_prior",
}
REQUIRED_DEPENDENCIES = (17, 20, 22, 24, 25, 26, 27)
STATUS_ROW = re.compile(
    r"^\|\s*PG-(\d{2})[^|]*\|\s*(PASS|PARTIAL|IN_PROGRESS|BLOCKED|FAIL|NOT_STARTED)\s*\|",
    re.IGNORECASE,
)
CODE_HASH_PATHS = (
    Path("python/pokegenesis/benchmarking.py"),
    Path("scripts/pg30_benchmark.py"),
    Path("configs/benchmarks/PG-30-benchmark-v1.json"),
    Path("packages/contracts/schemas/v1/pg30-benchmark-protocol.schema.json"),
    Path("packages/contracts/schemas/v1/pg30-readiness.schema.json"),
)


class ProtocolValidationError(ValueError):
    """Raised when a PG-30 protocol violates a preregistration invariant."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolValidationError(message)


def validate_protocol(protocol: Any) -> dict[str, Any]:
    """Validate methodology invariants without running an evaluator or agent."""
    _require(isinstance(protocol, dict), "protocol must be a JSON object")
    _require(protocol.get("schema_version") == "pg30-benchmark-v1", "unsupported schema_version")
    _require(protocol.get("status") == "draft_blocked", "only the blocked draft may be used by this CLI")
    _require(protocol.get("mode") == "VISION_ONLY", "benchmark protocol must declare VISION_ONLY")

    questions = protocol.get("scientific_questions")
    _require(isinstance(questions, list) and bool(questions), "at least one question is required")
    question_ids = [q.get("question_id") for q in questions if isinstance(q, dict)]
    _require(len(question_ids) == len(questions) and len(set(question_ids)) == len(question_ids), "question IDs must be unique")
    _require(all(q.get("status") == "draft_blocked" and q.get("minimum_practical_effect") is None for q in questions), "draft questions cannot imply a finalized effect threshold")

    groups = protocol.get("groups")
    _require(isinstance(groups, list), "groups must be a list")
    group_ids = [g.get("group_id") for g in groups if isinstance(g, dict)]
    _require(len(group_ids) == len(groups) and len(set(group_ids)) == len(group_ids), "group IDs must be unique")
    _require(set(group_ids) == EXPECTED_GROUPS, "all required baseline, ablation, and separate-prior groups must be declared")
    _require(all(g.get("status") == "BLOCKED" and bool(g.get("reason_ref")) for g in groups), "no group can be marked executable in this blocked draft")

    seeds = protocol.get("seeds")
    _require(isinstance(seeds, list) and len(seeds) >= 3, "at least three planned seeds are required")
    _require(all(type(seed) is int and seed >= 0 for seed in seeds), "seeds must be non-negative integers")
    _require(len(seeds) == len(set(seeds)), "planned seeds must be distinct")

    budget = protocol.get("budget")
    _require(isinstance(budget, dict) and budget.get("paired_groups_required") is True, "paired group budgets are required")
    ceiling = budget.get("per_group_ceiling")
    _require(isinstance(ceiling, dict), "per-group resource ceilings are required")
    _require(set(ceiling) == {"agent_actions", "environment_frames", "wall_time_seconds", "branches"}, "budget must cap actions, frames, time, and branches")
    _require(all(type(v) is int and v >= 0 for v in ceiling.values()), "budget ceilings must be non-negative integers")
    _require(all(ceiling[k] > 0 for k in ("agent_actions", "environment_frames", "wall_time_seconds")), "action/frame/time budgets must be positive")
    _require(bool(budget.get("branch_cost_accounting")), "branch costs must be accounted")

    split = protocol.get("split")
    _require(isinstance(split, dict), "split declaration is required")
    split_sets = [
        split.get("train_episode_ids", []),
        split.get("dev_episode_ids", []),
        split.get("holdout_episode_ids", []),
    ]
    variant_sets = [
        split.get("train_variant_ids", []),
        split.get("dev_variant_ids", []),
        split.get("holdout_variant_ids", []),
    ]
    _require(all(isinstance(ids, list) and all(isinstance(item, str) and item for item in ids) for ids in split_sets + variant_sets), "split IDs must be arrays of non-empty strings")
    _require(all(not (set(left) & set(right)) for sets in (split_sets, variant_sets) for i, left in enumerate(sets) for right in sets[i + 1 :]), "episode and variant splits must be disjoint")
    _require(not split.get("holdout_commitment") and split.get("status") == "BLOCKED_NO_ELIGIBLE_SPLITS", "blocked draft must not claim a holdout commitment")

    metrics = protocol.get("metrics")
    _require(isinstance(metrics, list) and bool(metrics), "metrics must be defined before evaluation")
    metric_ids = [m.get("metric_id") for m in metrics if isinstance(m, dict)]
    _require(len(metric_ids) == len(metrics) and len(set(metric_ids)) == len(metric_ids), "metric IDs must be unique")
    _require(all(all(isinstance(m.get(field), str) and m[field].strip() for field in ("unit", "numerator", "denominator", "unknown_policy")) for m in metrics), "each metric needs a unit, numerator, denominator, and unknown policy")
    _require(any(m.get("primary") is True for m in metrics), "at least one primary metric is required")

    leakage = protocol.get("leakage_audit")
    _require(isinstance(leakage, dict), "leakage audit declaration is required")
    _require(leakage.get("evaluator_isolated") is False and leakage.get("status") == "BLOCKED", "draft must not imply a separated evaluator exists")
    _require(leakage.get("audit_before_unseal") is True and bool(leakage.get("denylist")), "holdout leakage audit and denylist are required")

    execution = protocol.get("execution")
    _require(isinstance(execution, dict), "execution state is required")
    _require(execution.get("benchmark_started") is False, "protocol validator never runs a benchmark")
    _require(execution.get("results_status") == "NOT_RUN" and execution.get("eligible") is False, "blocked protocol cannot claim results or eligibility")
    blockers = execution.get("blockers")
    _require(isinstance(blockers, list) and len(blockers) >= 1 and all(isinstance(v, str) and v for v in blockers), "blocked draft must state blockers")
    return {"valid": True, "question_count": len(questions), "group_count": len(groups), "metric_count": len(metrics), "seed_count": len(seeds)}


def read_phase_statuses(root: Path) -> dict[str, str]:
    status_path = root / "docs" / "STATUS.md"
    statuses: dict[str, str] = {}
    for line in status_path.read_text(encoding="utf-8").splitlines():
        match = STATUS_ROW.match(line)
        if match:
            statuses[f"PG-{match.group(1)}"] = match.group(2).upper()
    return statuses


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, check=True, capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip()


def code_content_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for relative in sorted(CODE_HASH_PATHS, key=lambda item: item.as_posix()):
        path = root / relative
        data = path.read_bytes()
        digest.update(relative.as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
    return digest.hexdigest()


def build_readiness_report(
    root: Path,
    protocol: dict[str, Any],
    *,
    created_at_utc: str | None = None,
) -> dict[str, Any]:
    protocol_validation = validate_protocol(protocol)
    statuses = read_phase_statuses(root)
    blockers: list[str] = []
    for phase in REQUIRED_DEPENDENCIES:
        phase_id = f"PG-{phase:02d}"
        status = statuses.get(phase_id, "UNKNOWN")
        if status != "PASS":
            blockers.append(f"dependency_not_pass:{phase_id}:{status}")
    blockers.extend(protocol["execution"]["blockers"])
    if protocol["split"].get("holdout_commitment") is None:
        blockers.append("no_private_holdout_commitment")
    if protocol["leakage_audit"].get("evaluator_isolated") is not True:
        blockers.append("blind_evaluator_not_isolated")
    blockers = list(dict.fromkeys(blockers))

    packages = ("numpy", "gymnasium", "torch", "stable_baselines3", "scipy", "jsonschema")
    environment = {
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "packages_importable": {name: importlib.util.find_spec(name) is not None for name in packages},
    }
    config_path = root / "configs" / "benchmarks" / "PG-30-benchmark-v1.json"
    source_reports = protocol["provenance"]["source_reports"]
    missing_sources = [path for path in source_reports if not (root / path).is_file()]
    if missing_sources:
        blockers.extend(f"source_report_missing:{path}" for path in missing_sources)

    timestamp = created_at_utc or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    run_stamp = timestamp.replace(":", "").replace("-", "").replace(".", "")
    return {
        "schema_version": "pg30-readiness-v1",
        "run_id": "pg30-readiness-" + run_stamp,
        "created_at_utc": timestamp,
        "kind": "benchmark_readiness_preflight",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "protocol_validation": protocol_validation,
        "code_commit": _git(root, "rev-parse", "HEAD"),
        "code_content_sha256": code_content_hash(root),
        "dependency_status": {f"PG-{phase:02d}": statuses.get(f"PG-{phase:02d}", "UNKNOWN") for phase in REQUIRED_DEPENDENCIES},
        "environment": environment,
        "data_access": {"rom": False, "save": False, "frames": False, "datasets": False, "models": False, "oracle": False},
        "benchmark_started": False,
        "training_started": False,
        "simulated": False,
        "gameplay_executed": False,
        "eligible": False,
        "status": "BLOCKED",
        "blockers": blockers,
        "source_report_paths": source_reports,
        "missing_source_reports": missing_sources,
        "outputs": [],
        "notes": [
            "This command performs a documentation/protocol readiness audit only.",
            "It does not execute an agent, game, training, holdout evaluator, or benchmark.",
            "Synthetic test fixtures are not included in this readiness report as benchmark observations.",
        ],
    }


def load_protocol(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProtocolValidationError(f"could not read protocol JSON: {exc}") from exc
    validate_protocol(value)
    return value
