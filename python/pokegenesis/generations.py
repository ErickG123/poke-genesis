"""PG-27 provenance-first generation manifests and agent message contracts.

This module records candidate knowledge transfer. It does not run game policies,
upgrade claims, or expose reference/oracle data to VISION_ONLY agents.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "pg27-v1"
ROLES = {"explorer", "scientist", "critic", "teacher", "strategist"}
INHERITANCE = {"none", "text", "structured", "weights", "rules", "skills", "episodes", "combinations"}
KNOWLEDGE_STATUSES = {"proposed", "accepted", "rejected", "superseded", "inconclusive", "supported", "refuted"}
DECISIONS = {"adopt_as_prior", "reject", "defer"}
PRIVILEGED_NAMESPACES = {"reference_atlas", "oracle_eval", "oracle", "reference"}
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_ROLE_PROPOSALS = {
    "explorer": {"observation_question", "claim_proposal"},
    "scientist": {"hypothesis", "experiment_proposal"},
    "critic": {"falsifiable_test"},
    "teacher": {"inheritance_note"},
    "strategist": {"task_plan"},
}
_ROLE_RIGHTS = {
    "explorer": {"propose_observation", "propose_claim"},
    "scientist": {"propose_hypothesis", "propose_experiment"},
    "critic": {"propose_refutation_test"},
    "teacher": {"share_existing_knowledge"},
    "strategist": {"order_allowlisted_tasks"},
}
_CRITIC_FIELDS = {"null_hypothesis", "alternative_hypothesis", "intervention", "control", "refuting_outcome", "budget"}
_PLACEHOLDERS = {"null", "proposed", "unknown", "n/a", "na", "none", "-"}
_BUDGET_FIELDS = {"steps", "frames", "branches", "wall_seconds", "tokens"}
_REPLICATION_RELATIONS = {"supports", "refutes", "inconclusive"}


class GenerationError(ValueError):
    """A generation, lineage, or message violates the PG-27 contract."""


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def _id(value: Any, label: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise GenerationError(f"{label} must be a safe opaque identifier")
    return value


def _utc(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise GenerationError(f"{label} must be an ISO-8601 UTC timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise GenerationError(f"{label} is not a valid timestamp") from exc
    if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise GenerationError(f"{label} must use UTC")
    return value


def _budget(value: Any) -> dict[str, int | float]:
    if not isinstance(value, Mapping) or set(value) != _BUDGET_FIELDS:
        raise GenerationError("budget must specify steps, frames, branches, wall_seconds, and tokens")
    result: dict[str, int | float] = {}
    for field in sorted(_BUDGET_FIELDS):
        amount = value[field]
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount < 0:
            raise GenerationError(f"budget.{field} must be finite and non-negative")
        if field in {"wall_seconds", "tokens"} and amount <= 0:
            raise GenerationError(f"budget.{field} must be positive")
        if field != "wall_seconds" and not isinstance(amount, int):
            raise GenerationError(f"budget.{field} must be an integer")
        result[field] = amount
    return result


def validate_manifest(manifest: Mapping[str, Any], *, known_generations: Mapping[str, Any] | None = None,
                      available_artifacts: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Validate and canonicalize a generation manifest without changing its provenance."""
    required = {"schema_version", "generation_id", "created_at_utc", "parent_ids", "source_refs", "agent_id", "role",
                "model_id", "model_sha256", "inheritance", "inherited_claims", "artifact_refs",
                "environment_id", "variant_id", "rom_sha256", "code_commit", "dirty_hash",
                "access_mode", "budget", "seed", "status"}
    if not isinstance(manifest, Mapping) or set(manifest) != required:
        raise GenerationError("manifest fields do not match pg27-v1")
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise GenerationError("unsupported generation manifest schema")
    _id(manifest["generation_id"], "generation_id")
    _utc(manifest["created_at_utc"], "created_at_utc")
    for field in ("agent_id", "model_id", "environment_id", "variant_id"):
        _id(manifest[field], field)
    if manifest["role"] not in ROLES:
        raise GenerationError("role is not allowlisted")
    if manifest["access_mode"] != "VISION_ONLY":
        raise GenerationError("PG-27 generation agents currently require VISION_ONLY")
    if manifest["status"] not in {"created", "running", "completed", "inconclusive", "blocked", "failed"}:
        raise GenerationError("generation status is invalid")
    if manifest["model_sha256"] is not None and (not isinstance(manifest["model_sha256"], str)
                                                   or not _SHA256.fullmatch(manifest["model_sha256"])):
        raise GenerationError("model_sha256 must be a SHA-256 or null when unavailable")
    if manifest["rom_sha256"] is not None and (not isinstance(manifest["rom_sha256"], str)
                                                 or not _SHA256.fullmatch(manifest["rom_sha256"])):
        raise GenerationError("rom_sha256 must be a SHA-256 or null when no game environment is used")
    if not isinstance(manifest["code_commit"], str) or not re.fullmatch(r"[a-f0-9]{40}", manifest["code_commit"]):
        raise GenerationError("code_commit must be a 40-character Git SHA-1")
    if not isinstance(manifest["dirty_hash"], str) or not _SHA256.fullmatch(manifest["dirty_hash"]):
        raise GenerationError("dirty_hash must be a SHA-256 of the working tree delta")
    seed = manifest["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise GenerationError("seed must be a non-negative integer")
    budget = _budget(manifest["budget"])
    parents = manifest["parent_ids"]
    if not isinstance(parents, list) or len(set(parents)) != len(parents):
        raise GenerationError("parent_ids must be a unique list")
    for parent_id in parents:
        _id(parent_id, "parent_id")
        if parent_id == manifest["generation_id"]:
            raise GenerationError("generation cannot parent itself")
        if known_generations is not None and parent_id not in known_generations:
            raise GenerationError("parent generation is missing")
    source_refs = manifest["source_refs"]
    if not isinstance(source_refs, list):
        raise GenerationError("source_refs must be a list")
    source_keys: set[tuple[str, str, int]] = set()
    for source_ref in source_refs:
        if not isinstance(source_ref, Mapping) or set(source_ref) != {"source_kind", "run_id", "record_id", "version", "namespace"}:
            raise GenerationError("source reference fields do not match v1")
        if source_ref["source_kind"] != "legacy_agent_knowledge" or source_ref["namespace"] != "agent_knowledge":
            raise GenerationError("external generation sources must be legacy agent_knowledge")
        _id(source_ref["run_id"], "source_ref.run_id")
        _id(source_ref["record_id"], "source_ref.record_id")
        if isinstance(source_ref["version"], bool) or not isinstance(source_ref["version"], int) or source_ref["version"] < 1:
            raise GenerationError("source reference version must be a positive integer")
        source_key = (source_ref["run_id"], source_ref["record_id"], source_ref["version"])
        if source_key in source_keys:
            raise GenerationError("source references must be unique")
        source_keys.add(source_key)
    if not isinstance(manifest["inheritance"], list) or not manifest["inheritance"]:
        raise GenerationError("inheritance must be a non-empty list")
    inheritance = manifest["inheritance"]
    if any(item not in INHERITANCE for item in inheritance) or len(set(inheritance)) != len(inheritance):
        raise GenerationError("inheritance contains unsupported or duplicate types")
    if "none" in inheritance and (len(inheritance) != 1 or manifest["inherited_claims"] or manifest["artifact_refs"] or source_refs):
        raise GenerationError("none inheritance cannot include inherited claims, artifacts, or external sources")
    if not parents and inheritance != ["none"] and (not source_refs or not manifest["inherited_claims"]):
        raise GenerationError("root generations with knowledge transfer require explicit external source refs and claims")
    if not isinstance(manifest["artifact_refs"], list):
        raise GenerationError("artifact_refs must be a list")
    artifact_ids: set[str] = set()
    for artifact in manifest["artifact_refs"]:
        if not isinstance(artifact, Mapping) or set(artifact) != {"artifact_id", "kind", "sha256", "source_generation_id"}:
            raise GenerationError("artifact reference fields do not match v1")
        artifact_id = _id(artifact["artifact_id"], "artifact_id")
        if artifact_id in artifact_ids:
            raise GenerationError("artifact references must be unique")
        artifact_ids.add(artifact_id)
        if artifact["kind"] not in {"weights", "skills", "episodes", "combination"}:
            raise GenerationError("artifact kind is invalid")
        if not isinstance(artifact["sha256"], str) or not _SHA256.fullmatch(artifact["sha256"]):
            raise GenerationError("artifact reference requires a SHA-256")
        _id(artifact["source_generation_id"], "source_generation_id")
        if available_artifacts is None or artifact_id not in available_artifacts:
            raise GenerationError("inherited artifact is not resolvable in the local registry")
        registered = available_artifacts[artifact_id]
        if registered.get("sha256") != artifact["sha256"] or registered.get("kind") != artifact["kind"]:
            raise GenerationError("artifact hash or kind differs from the local registry")
    requested_kinds = set(inheritance) & {"weights", "skills", "episodes", "combinations"}
    artifact_kinds = {"combinations" if item["kind"] == "combination" else item["kind"]
                      for item in manifest["artifact_refs"]}
    if requested_kinds != artifact_kinds:
        raise GenerationError("every weights/skills/episodes/combination inheritance needs a resolved artifact")
    claims = manifest["inherited_claims"]
    if not isinstance(claims, list):
        raise GenerationError("inherited_claims must be a list")
    claim_keys: set[tuple[str, int]] = set()
    for claim in claims:
        fields = {"claim_id", "version", "statement", "status", "context_id", "namespace", "evidence_refs", "provenance",
                  "decision", "decision_reason", "representation"}
        if not isinstance(claim, Mapping) or set(claim) != fields:
            raise GenerationError("inherited claim fields do not match v1")
        claim_id = _id(claim["claim_id"], "claim_id")
        version = claim["version"]
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise GenerationError("claim version must be a positive integer")
        key = (claim_id, version)
        if key in claim_keys:
            raise GenerationError("inherited claims must be unique by id and version")
        claim_keys.add(key)
        if claim["status"] not in KNOWLEDGE_STATUSES:
            raise GenerationError("inherited claim status is invalid")
        if not isinstance(claim["statement"], str) or not claim["statement"].strip() or len(claim["statement"]) > 2000:
            raise GenerationError("inherited claims must preserve the source statement")
        _id(claim["context_id"], "context_id")
        if claim["namespace"] != "agent_knowledge" or claim["namespace"] in PRIVILEGED_NAMESPACES:
            raise GenerationError("only non-privileged agent_knowledge can be inherited")
        if not isinstance(claim["evidence_refs"], list) or not claim["evidence_refs"]:
            raise GenerationError("inherited claims must retain evidence references")
        for evidence_ref in claim["evidence_refs"]:
            _id(evidence_ref, "evidence_ref")
        if not isinstance(claim["provenance"], Mapping) or not claim["provenance"]:
            raise GenerationError("inherited claims must retain source provenance")
        if claim["decision"] not in DECISIONS:
            raise GenerationError("inherited claim decision is invalid")
        if not isinstance(claim["decision_reason"], str) or not claim["decision_reason"].strip():
            raise GenerationError("inherited claim decisions require a reason")
        if claim["representation"] not in {"text", "structured", "rules"}:
            raise GenerationError("claim representation is invalid")
        source_run_id = claim["provenance"].get("source_run_id")
        source_key = (source_run_id, claim_id, version)
        source_matched = any((item["run_id"], item["record_id"], item["version"]) == source_key
                             for item in source_refs)
        parent_matched = False
        if known_generations is not None:
            parent_matched = any(
                any(parent_claim.get("claim_id") == claim_id and parent_claim.get("version") == version
                    and parent_claim.get("status") == claim["status"]
                    for parent_claim in known_generations[parent_id].get("inherited_claims", []))
                for parent_id in parents
            )
        if not source_matched and not parent_matched:
            raise GenerationError("inherited claim has no matching source ref or parent lineage")
    if claims and not (set(inheritance) & {"text", "structured", "rules"}):
        raise GenerationError("claims require text, structured, or rules inheritance")
    return {**dict(manifest), "budget": budget}


def make_manifest(*, generation_id: str, parent_ids: Sequence[str], agent_id: str, role: str,
                  model_id: str, model_sha256: str | None, inheritance: Sequence[str],
                  inherited_claims: Sequence[Mapping[str, Any]], artifact_refs: Sequence[Mapping[str, Any]],
                  environment_id: str, variant_id: str, rom_sha256: str | None,
                  code_commit: str, dirty_hash: str, budget: Mapping[str, Any], seed: int,
                  status: str = "created", source_refs: Sequence[Mapping[str, Any]] = (),
                  created_at_utc: str | None = None,
                  known_generations: Mapping[str, Any] | None = None,
                  available_artifacts: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Create a validated immutable generation manifest from explicit inputs."""
    manifest = {
        "schema_version": SCHEMA_VERSION, "generation_id": generation_id,
        "created_at_utc": created_at_utc or datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "parent_ids": list(parent_ids), "source_refs": [dict(item) for item in source_refs],
        "agent_id": agent_id, "role": role, "model_id": model_id,
        "model_sha256": model_sha256, "inheritance": list(inheritance),
        "inherited_claims": [dict(item) for item in inherited_claims],
        "artifact_refs": [dict(item) for item in artifact_refs], "environment_id": environment_id,
        "variant_id": variant_id, "rom_sha256": rom_sha256, "code_commit": code_commit,
        "dirty_hash": dirty_hash, "access_mode": "VISION_ONLY", "budget": dict(budget),
        "seed": seed, "status": status,
    }
    return validate_manifest(manifest, known_generations=known_generations,
                             available_artifacts=available_artifacts)


def inherited_claim_from_record(record: Mapping[str, Any], *, decision: str,
                                decision_reason: str, representation: str) -> dict[str, Any]:
    """Copy a non-privileged PG-18 record into a child manifest without rewriting its status."""
    if not isinstance(record, Mapping) or record.get("record_type") != "knowledge":
        raise GenerationError("source must be a knowledge record")
    payload = record.get("payload")
    provenance = record.get("provenance")
    if not isinstance(payload, Mapping) or not isinstance(provenance, Mapping):
        raise GenerationError("source knowledge record is missing payload or provenance")
    if payload.get("namespace") in PRIVILEGED_NAMESPACES or payload.get("namespace") != "agent_knowledge":
        raise GenerationError("privileged or non-agent knowledge cannot be inherited in VISION_ONLY")
    if payload.get("access_mode") != "VISION_ONLY" or provenance.get("access_mode", "VISION_ONLY") != "VISION_ONLY":
        raise GenerationError("source record is not VISION_ONLY")
    if provenance.get("simulated") is True:
        raise GenerationError("synthetic knowledge cannot be represented as a real inherited discovery")
    evidence_refs = payload.get("evidence_refs")
    result = {
        "claim_id": record.get("record_id"), "version": record.get("version"),
        "statement": payload.get("statement"), "status": payload.get("status"),
        "context_id": payload.get("context_id"), "namespace": payload.get("namespace"),
        "evidence_refs": list(evidence_refs) if isinstance(evidence_refs, list) else evidence_refs,
        "provenance": {**dict(provenance), "source_record_type": payload.get("entity_type"),
                        "source_run_id": record.get("run_id"), "source_record_id": record.get("record_id"),
                        "source_version": record.get("version")},
        "decision": decision, "decision_reason": decision_reason,
        "representation": representation,
    }
    if decision not in DECISIONS or not isinstance(decision_reason, str) or not decision_reason.strip():
        raise GenerationError("inheritance decision and reason are required")
    if representation not in {"text", "structured", "rules"}:
        raise GenerationError("claim representation is invalid")
    # Use the manifest validator's exact inherited-claim contract on this record.
    validate_manifest({
        "schema_version": SCHEMA_VERSION, "generation_id": "validation-generation",
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "parent_ids": [], "source_refs": [source_ref_from_record(record)],
        "agent_id": "validation-agent", "role": "teacher",
        "model_id": "validation-model", "model_sha256": None,
        "inheritance": [representation], "inherited_claims": [result], "artifact_refs": [],
        "environment_id": "validation-environment", "variant_id": "validation-variant",
        "rom_sha256": None, "code_commit": "0" * 40, "dirty_hash": "0" * 64,
        "access_mode": "VISION_ONLY", "budget": {"steps": 1, "frames": 1, "branches": 1,
                                                     "wall_seconds": 1.0, "tokens": 1},
        "seed": 0, "status": "created",
    })
    return result


def source_ref_from_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Return the stable non-privileged legacy source locator for a knowledge record."""
    payload = record.get("payload") if isinstance(record, Mapping) else None
    if not isinstance(payload, Mapping) or payload.get("namespace") != "agent_knowledge":
        raise GenerationError("source reference requires an agent_knowledge record")
    return {"source_kind": "legacy_agent_knowledge", "run_id": record.get("run_id"),
            "record_id": record.get("record_id"), "version": record.get("version"),
            "namespace": "agent_knowledge"}


def validate_lineage(generations: Mapping[str, Mapping[str, Any]], *,
                     available_artifacts: Mapping[str, Mapping[str, Any]] | None = None) -> None:
    """Ensure known parent references form a complete acyclic lineage."""
    for generation_id, manifest in generations.items():
        if generation_id != manifest.get("generation_id"):
            raise GenerationError("generation registry key does not match manifest id")
        validate_manifest(manifest, known_generations=generations, available_artifacts=available_artifacts)
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(generation_id: str) -> None:
        if generation_id in visiting:
            raise GenerationError("generation lineage contains a cycle")
        if generation_id in visited:
            return
        visiting.add(generation_id)
        for parent in generations[generation_id]["parent_ids"]:
            visit(parent)
        visiting.remove(generation_id)
        visited.add(generation_id)

    for generation_id in generations:
        visit(generation_id)


def validate_paired_budgets(manifests: Sequence[Mapping[str, Any]]) -> dict[str, int | float]:
    """Require identical per-generation resource caps for experimental arms."""
    if len(manifests) < 2:
        raise GenerationError("paired comparison requires at least two generations")
    budgets = [_budget(item.get("budget")) for item in manifests]
    if any(item != budgets[0] for item in budgets[1:]):
        raise GenerationError("paired generations must use identical per-agent budgets")
    return budgets[0]


def validate_critic_test(proposal: Mapping[str, Any]) -> dict[str, Any]:
    """Validate that a critic proposes a refutable experiment without editing claims."""
    if not isinstance(proposal, Mapping) or set(proposal) != _CRITIC_FIELDS:
        raise GenerationError("critic proposal must include null and alternative hypotheses, intervention, control, refuting outcome, and budget")
    for field in _CRITIC_FIELDS - {"budget"}:
        if not isinstance(proposal[field], str) or not proposal[field].strip():
            raise GenerationError(f"critic proposal {field} must be non-empty")
        if proposal[field].strip().casefold() in _PLACEHOLDERS:
            raise GenerationError(f"critic proposal {field} cannot be a placeholder")
    if proposal["null_hypothesis"].strip().casefold() == proposal["alternative_hypothesis"].strip().casefold():
        raise GenerationError("critic null and alternative hypotheses must differ")
    if proposal["intervention"].strip().casefold() == proposal["control"].strip().casefold():
        raise GenerationError("critic intervention and control must differ")
    return {**dict(proposal), "budget": _budget(proposal["budget"])}


def validate_message(message: Mapping[str, Any], *, claim_refs: set[tuple[str, int]],
                     evidence_refs: set[tuple[str, int]]) -> dict[str, Any]:
    required = {"schema_version", "message_id", "created_at_utc", "generation_id", "sender_id", "role",
                "access_mode", "proposal_kind", "claim_refs", "evidence_refs", "body", "rights", "critic_test"}
    if not isinstance(message, Mapping) or set(message) != required:
        raise GenerationError("message fields do not match pg27-v1")
    if message["schema_version"] != SCHEMA_VERSION:
        raise GenerationError("unsupported message schema")
    for field in ("message_id", "generation_id", "sender_id"):
        _id(message[field], field)
    _utc(message["created_at_utc"], "created_at_utc")
    role = message["role"]
    if role not in ROLES or message["proposal_kind"] not in _ROLE_PROPOSALS[role]:
        raise GenerationError("proposal kind is not allowed for this role")
    if message["access_mode"] != "VISION_ONLY":
        raise GenerationError("generation messages require VISION_ONLY")
    if message["rights"] != sorted(_ROLE_RIGHTS[role]):
        raise GenerationError("message rights differ from the role policy")
    if not isinstance(message["body"], str) or not message["body"].strip() or len(message["body"]) > 8000:
        raise GenerationError("message body must contain 1 to 8000 characters")
    for field, known in (("claim_refs", claim_refs), ("evidence_refs", evidence_refs)):
        refs = message[field]
        if not isinstance(refs, list) or any(not isinstance(ref, Mapping) or set(ref) != {"id", "version"} for ref in refs):
            raise GenerationError(f"{field} must be a list of id/version references")
        for ref in refs:
            _id(ref["id"], field)
            if isinstance(ref["version"], bool) or not isinstance(ref["version"], int) or ref["version"] < 1:
                raise GenerationError(f"{field} references an unknown record/version")
            versioned_ref = (ref["id"], ref["version"])
            if versioned_ref not in known:
                raise GenerationError(f"{field} references an unknown record/version")
    critic = message["critic_test"]
    if role == "critic":
        validate_critic_test(critic)
    elif critic is not None:
        raise GenerationError("only the critic role can send a critic test")
    return dict(message)


def make_message(*, generation_id: str, sender_id: str, role: str, proposal_kind: str,
                 body: str, claim_refs: Sequence[Mapping[str, Any]] = (),
                 evidence_refs: Sequence[Mapping[str, Any]] = (), critic_test: Mapping[str, Any] | None = None,
                 message_id: str | None = None, created_at_utc: str | None = None) -> dict[str, Any]:
    message = {
        "schema_version": SCHEMA_VERSION, "message_id": message_id or f"msg-{uuid.uuid4().hex}",
        "created_at_utc": created_at_utc or datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "generation_id": generation_id, "sender_id": sender_id, "role": role, "access_mode": "VISION_ONLY",
        "proposal_kind": proposal_kind, "claim_refs": [dict(item) for item in claim_refs],
        "evidence_refs": [dict(item) for item in evidence_refs], "body": body,
        "rights": sorted(_ROLE_RIGHTS.get(role, set())), "critic_test": dict(critic_test) if critic_test else None,
    }
    return message


class GenerationLedger:
    """Private append-only journal for messages, inheritance decisions, and replications."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.manifest_dir = self.directory / "generations"
        self.manifest_dir.mkdir(exist_ok=True)
        self.journal_path = self.directory / "events.jsonl"
        self.events = self._read_events()
        self.head_hash = self.events[-1]["event_hash"] if self.events else "0" * 64

    def _read_events(self) -> list[dict[str, Any]]:
        if not self.journal_path.exists():
            return []
        events: list[dict[str, Any]] = []
        previous = "0" * 64
        for sequence, line in enumerate(self.journal_path.read_text(encoding="utf-8").splitlines(), 1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise GenerationError(f"generation journal has invalid JSON on line {sequence}") from exc
            digest = event.pop("event_hash", None)
            if event.get("sequence") != sequence or event.get("previous_hash") != previous:
                raise GenerationError(f"generation journal chain is broken on line {sequence}")
            if digest != hashlib.sha256(_canonical(event)).hexdigest():
                raise GenerationError(f"generation journal hash is invalid on line {sequence}")
            event["event_hash"] = digest
            previous = digest
            events.append(event)
        return events

    def _append(self, event_type: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        body = {"schema_version": SCHEMA_VERSION, "event_id": f"generation-event-{uuid.uuid4().hex}",
                "sequence": len(self.events) + 1, "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "source": "pg27_generation_ledger", "event_type": event_type, "access_mode": "VISION_ONLY",
                "payload": dict(payload), "previous_hash": self.head_hash}
        digest = hashlib.sha256(_canonical(body)).hexdigest()
        event = {**body, "event_hash": digest}
        with self.journal_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(event, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.events.append(event)
        self.head_hash = digest
        return event

    def create_generation(self, manifest: Mapping[str, Any], *, available_artifacts: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, Any]:
        known = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in self.manifest_dir.glob("*.json")}
        checked = validate_manifest(manifest, known_generations=known, available_artifacts=available_artifacts)
        validate_lineage({**known, checked["generation_id"]: checked}, available_artifacts=available_artifacts)
        digest = write_exclusive_json(self.manifest_dir / f"{checked['generation_id']}.json", checked)
        return self._append("generation_created", {"generation_id": checked["generation_id"],
                                                      "manifest_sha256": digest, "parent_ids": checked["parent_ids"],
                                                      "inheritance": checked["inheritance"], "budget": checked["budget"]})

    def _known_claims(self) -> dict[tuple[str, int], Mapping[str, Any]]:
        known: dict[tuple[str, int], Mapping[str, Any]] = {}
        for path in self.manifest_dir.glob("*.json"):
            manifest = json.loads(path.read_text(encoding="utf-8"))
            for claim in manifest.get("inherited_claims", []):
                known[(claim["claim_id"], claim["version"])] = claim
        for event in self.events:
            if event["event_type"] == "inheritance_decision":
                claim = event["payload"].get("inherited_claim")
                if isinstance(claim, Mapping):
                    known[(claim["claim_id"], claim["version"])] = claim
        return known

    def record_message(self, message: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(message, Mapping):
            raise GenerationError("message must be an object")
        generation_id = _id(message.get("generation_id"), "generation_id")
        manifest_path = self.manifest_dir / f"{generation_id}.json"
        if not manifest_path.is_file():
            raise GenerationError("message generation is not registered")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        claims = {(item["claim_id"], item["version"]): item for item in manifest["inherited_claims"]}
        evidence: set[tuple[str, int]] = set()
        for (claim_id, version), claim in claims.items():
            evidence.update((ref, 1) for ref in claim["evidence_refs"])
            evidence.add((claim_id, version))
        checked = validate_message(message, claim_refs=set(claims), evidence_refs=evidence)
        return self._append("agent_message", {"message": checked})

    def record_inheritance_decision(self, *, generation_id: str, source_record: Mapping[str, Any],
                                    decision: str, decision_reason: str,
                                    representation: str) -> dict[str, Any]:
        _id(generation_id, "generation_id")
        inherited = inherited_claim_from_record(source_record, decision=decision,
                                                decision_reason=decision_reason,
                                                representation=representation)
        manifest_path = self.manifest_dir / f"{generation_id}.json"
        if not manifest_path.exists():
            raise GenerationError("target generation is not registered")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["inheritance"] == ["none"] or representation not in manifest["inheritance"]:
            raise GenerationError("generation manifest does not allow this inheritance representation")
        if not any(item["claim_id"] == inherited["claim_id"] and item["version"] == inherited["version"]
                   and item["status"] == inherited["status"] for item in manifest["inherited_claims"]):
            raise GenerationError("source record/version/status is not present in the target manifest")
        return self._append("inheritance_decision", {"generation_id": generation_id, "inherited_claim": inherited})

    def record_replication(self, *, generation_id: str, source_claim_id: str, source_version: int,
                           relation: str, context_id: str, evidence_refs: Sequence[str],
                           rationale: str) -> dict[str, Any]:
        _id(generation_id, "generation_id")
        _id(source_claim_id, "source_claim_id")
        _id(context_id, "context_id")
        if relation not in _REPLICATION_RELATIONS:
            raise GenerationError("replication relation must be supports, refutes, or inconclusive")
        if isinstance(source_version, bool) or not isinstance(source_version, int) or source_version < 1:
            raise GenerationError("source_version must be a positive integer")
        if not evidence_refs or not isinstance(rationale, str) or not rationale.strip():
            raise GenerationError("replication requires independent evidence refs and rationale")
        for ref in evidence_refs:
            _id(ref, "replication evidence_ref")
        source_records = [event["payload"].get("inherited_claim") for event in self.events
                          if event["event_type"] == "inheritance_decision"
                          and event["payload"].get("generation_id") == generation_id]
        source_record = next((item for item in source_records if item and item["claim_id"] == source_claim_id
                              and item["version"] == source_version), None)
        if source_record is None:
            raise GenerationError("replication source was not inherited by this generation")
        if set(evidence_refs) & set(source_record["evidence_refs"]):
            raise GenerationError("replication requires evidence independent from the inherited source refs")
        return self._append("claim_replication_review", {
            "generation_id": generation_id, "source_claim_id": source_claim_id,
            "source_version": source_version, "source_status_preserved": source_record["status"],
            "relation": relation, "context_id": context_id, "evidence_refs": list(evidence_refs),
            "rationale": rationale.strip(), "new_rule_status": "proposed",
        })

    def record_conflict(self, *, generation_id: str, claim_refs: Sequence[Mapping[str, Any]],
                        context_id: str, rationale: str) -> dict[str, Any]:
        _id(generation_id, "generation_id")
        _id(context_id, "context_id")
        if len(claim_refs) < 2 or not isinstance(rationale, str) or not rationale.strip():
            raise GenerationError("conflict requires at least two claims and rationale")
        normalized: list[dict[str, Any]] = []
        known_claims = self._known_claims()
        for reference in claim_refs:
            if not isinstance(reference, Mapping) or set(reference) != {"id", "version", "status", "context_id", "namespace"}:
                raise GenerationError("conflict references must preserve source status and context")
            _id(reference["id"], "claim_ref")
            _id(reference["context_id"], "claim_context_id")
            if reference["namespace"] != "agent_knowledge" or reference["status"] not in KNOWLEDGE_STATUSES:
                raise GenerationError("conflict refs must be non-privileged knowledge records with known status")
            if isinstance(reference["version"], bool) or not isinstance(reference["version"], int) or reference["version"] < 1:
                raise GenerationError("conflict claim version must be positive")
            source = known_claims.get((reference["id"], reference["version"]))
            if (source is None or source["status"] != reference["status"]
                    or source["context_id"] != reference["context_id"]
                    or source["namespace"] != reference["namespace"]):
                raise GenerationError("conflict claim reference/status/context is not registered")
            normalized.append(dict(reference))
        return self._append("claim_conflict_recorded", {
            "generation_id": generation_id, "claim_refs": normalized, "context_id": context_id,
            "rationale": rationale.strip(), "resolution": "unresolved", "source_claims_mutated": False,
        })

    def record_generation_outcome(self, *, generation_id: str, status: str,
                                  protocol_score: Mapping[str, Any], error: str | None = None) -> dict[str, Any]:
        _id(generation_id, "generation_id")
        if not (self.manifest_dir / f"{generation_id}.json").is_file():
            raise GenerationError("generation outcome requires a registered manifest")
        if status not in {"completed", "inconclusive", "failed", "blocked"}:
            raise GenerationError("generation outcome status is invalid")
        if error is not None and (not isinstance(error, str) or not error.strip()):
            raise GenerationError("generation outcome error must be non-empty or null")
        return self._append("generation_outcome", {"generation_id": generation_id, "status": status,
                                                    "protocol_score": dict(protocol_score), "error": error})


def canonical_hash(value: Mapping[str, Any]) -> str:
    """Return a stable SHA-256 for a validated JSON object."""
    return hashlib.sha256(_canonical(value)).hexdigest()


def write_exclusive_json(path: Path, value: Mapping[str, Any]) -> str:
    """Write one private immutable JSON artifact, refusing to replace existing data."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def export_view(ledger: GenerationLedger, path: Path) -> str:
    """Export a local UI projection that retains claims and unresolved conflicts."""
    manifests = [json.loads(item.read_text(encoding="utf-8"))
                 for item in sorted(ledger.manifest_dir.glob("*.json"), key=lambda item: item.name)]
    view = {
        "schema_version": "pg27-view-v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "access_mode": "VISION_ONLY", "generations": manifests, "events": ledger.events,
        "privacy": "local_file_only_no_upload",
    }
    return write_exclusive_json(Path(path), view)
