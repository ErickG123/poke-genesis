"""Versioned scientific memory restricted to the PG-06 agent_knowledge namespace."""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Self

from .event_contracts import SCHEMA_VERSION
from .isolation import (
    AccessDenied,
    AccessRole,
    Namespace,
    NamespaceHandle,
    open_private_namespace,
)

PG18_SCHEMA_VERSION = "pg18-v1"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")
_ENTITY_TYPES = {
    "observation", "claim", "hypothesis", "evidence_link", "experiment", "rule_revision",
    "prediction", "contradiction", "skill", "concept", "belief",
}
_STATUSES: dict[str, set[str]] = {
    "observation": {"observed", "candidate", "unknown", "rejected"},
    "claim": {"proposed", "accepted", "rejected", "superseded"},
    "hypothesis": {"proposed", "testing", "supported", "refuted", "inconclusive", "superseded"},
    "evidence_link": {"active", "withdrawn"},
    "experiment": {"planned", "running", "completed", "aborted", "inconclusive"},
    "rule_revision": {"proposed", "accepted", "refuted", "inconclusive", "superseded"},
    "prediction": {"pending", "observed", "not_observed", "unknown"},
    "contradiction": {"open", "resolved", "unresolved", "inconclusive"},
    "skill": {"candidate", "validated", "deprecated"},
    "concept": {"provisional", "reviewed", "split", "merged", "deprecated"},
    "belief": {"active", "revised", "rejected", "superseded"},
}
_SOURCE_KINDS = {
    "visual_observation", "human_annotation", "agent_inference", "experiment_record",
    "user_supplied_nonprivileged", "concept_cluster", "rule_review",
}
_MEMORY_TYPES = {"episodic", "spatial", "semantic", "procedural"}
_EVIDENCE_RELATIONS = {"supports", "refutes", "inconclusive"}
_RELATIONS = _EVIDENCE_RELATIONS | {
    "relates_to", "contradicts", "revises", "derived_from", "predicts", "observed_in",
    "alias_of", "split_from", "merged_from",
}
_FORBIDDEN_ATTRIBUTE_KEYS = {
    "pixels_rgb8", "frame_pixels", "blob_bytes", "checkpoint_bytes", "model_weights",
    "raw_rom", "savestate_bytes", "memory_address", "oracle_result", "reference_atlas_fact",
    "confidence", "probability", "confidence_probability",
}
_PRIVATE_PATH = re.compile(r"(?i)(?:[a-z]:[\\/]|\\\\[^\\]+\\|/(?:users|home)/)")
_DEFAULT_MEMORY_TYPE = {
    "observation": "episodic", "claim": "semantic", "hypothesis": "semantic",
    "evidence_link": "episodic", "experiment": "episodic", "rule_revision": "semantic",
    "prediction": "episodic", "contradiction": "semantic", "skill": "procedural",
    "concept": "semantic", "belief": "semantic",
}


class KnowledgeError(ValueError):
    """A knowledge item, relation or export violates the PG-18 contract."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _safe_id(value: Any, name: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise KnowledgeError(f"{name} must be an opaque safe identifier")
    return value


def _json_object(value: Mapping[str, Any], name: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise KnowledgeError(f"{name} must be an object")
    try:
        encoded = json.dumps(dict(value), ensure_ascii=False, sort_keys=True, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise KnowledgeError(f"{name} must contain finite JSON-compatible values") from error
    result = json.loads(encoded)
    _reject_forbidden_attributes(result)
    return result


def _reject_forbidden_attributes(value: Any) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            normalized_key = str(key).casefold()
            if (normalized_key in _FORBIDDEN_ATTRIBUTE_KEYS
                    or any(token in normalized_key for token in ("filepath", "filename", "rom_sha", "oracle", "savestate"))):
                raise KnowledgeError(f"attribute {key!r} is outside explicit scientific knowledge")
            _reject_forbidden_attributes(item)
    elif isinstance(value, list):
        for item in value:
            _reject_forbidden_attributes(item)
    elif isinstance(value, str) and _PRIVATE_PATH.search(value):
        raise KnowledgeError("personal file paths cannot be persisted as knowledge")


def knowledge_id(entity_type: str, local_key: str, variant_id: str, context_id: str) -> str:
    """Stable opaque identifier scoped to entity type, game variant and context."""
    if entity_type not in _ENTITY_TYPES:
        raise KnowledgeError("entity_type is not allowlisted")
    parts = [_safe_id(local_key, "local_key"), _safe_id(variant_id, "variant_id"),
             _safe_id(context_id, "context_id")]
    raw = json.dumps([PG18_SCHEMA_VERSION, entity_type, *parts], separators=(",", ":"))
    return "kg-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


class KnowledgeGraph:
    """Knowledge records and normalized edges in one PG-06 routed namespace."""

    def __init__(self, read_handle: NamespaceHandle, write_handle: NamespaceHandle, *,
                 export_root: str | Path | None = None) -> None:
        for handle, operation in ((read_handle, "read"), (write_handle, "write")):
            if (not isinstance(handle, NamespaceHandle) or handle.namespace != Namespace.AGENT_KNOWLEDGE
                    or handle.operation != operation):
                raise AccessDenied("KnowledgeGraph requires read/write handles for agent_knowledge only")
        self.read_handle = read_handle
        self.write_handle = write_handle
        repo = Path(__file__).resolve().parents[2]
        raw_root = Path(export_root) if export_root is not None else repo / ".local" / "knowledge" / "exports"
        if raw_root.is_symlink():
            raise KnowledgeError("knowledge export root cannot be a symlink")
        self.export_root = raw_root.resolve()
        self.export_root.mkdir(parents=True, exist_ok=True)
        if self.export_root.is_symlink():
            raise KnowledgeError("knowledge export root cannot be a symlink")
        self._closed = False

    @classmethod
    def open_private(cls, role: AccessRole | str = AccessRole.AGENT, *,
                     export_root: str | Path | None = None) -> Self:
        read = open_private_namespace(role, Namespace.AGENT_KNOWLEDGE, "read")
        try:
            write = open_private_namespace(role, Namespace.AGENT_KNOWLEDGE, "write")
        except BaseException:
            read.close()
            raise
        return cls(read, write, export_root=export_root)

    def __enter__(self) -> Self:
        self._ensure_open()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        if self._closed:
            return
        self.read_handle.close()
        if self.write_handle._store is not self.read_handle._store:
            self.write_handle.close()
        self._closed = True

    def create(self, entity_type: str, local_key: str, *, variant_id: str, context_id: str,
               statement: str, status: str, source_kind: str,
               simulated: bool,
               access_mode: str = "VISION_ONLY", run_id: str | None = None,
               evidence_refs: Sequence[str] = (), attributes: Mapping[str, Any] | None = None,
               confidence_basis: str = "not_calibrated", memory_type: str | None = None,
               parent_id: str | None = None, relation_edges: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
        self._ensure_open()
        self._validate_common(entity_type, variant_id, context_id, statement, status, source_kind,
                              access_mode, run_id, evidence_refs, confidence_basis, memory_type, simulated)
        memory_type = memory_type or _DEFAULT_MEMORY_TYPE[entity_type]
        node_id = knowledge_id(entity_type, local_key, variant_id, context_id)
        normalized_attributes = _json_object(attributes or {}, "attributes")
        self._validate_entity(entity_type, status, normalized_attributes, evidence_refs,
                              run_id, confidence_basis, variant_id)
        self._validate_run_provenance(run_id, access_mode, simulated)
        payload = {
            "namespace": Namespace.AGENT_KNOWLEDGE.value, "statement": statement.strip(),
            "status": status, "evidence_refs": list(evidence_refs), "entity_type": entity_type,
            "variant_id": variant_id, "context_id": context_id,
            "source_kind": source_kind, "access_mode": access_mode,
            "confidence_basis": confidence_basis, "memory_type": memory_type,
            "attributes": normalized_attributes,
        }
        if "simulated" in normalized_attributes and normalized_attributes["simulated"] is not simulated:
            raise KnowledgeError("simulated provenance cannot be overridden by attributes")
        provenance = {"source_kind": source_kind, "access_mode": access_mode,
                      "simulated": simulated,
                      "evidence_refs": list(evidence_refs), "method_id": normalized_attributes.get("method_id")}
        record = self._record(node_id, payload, provenance, run_id=run_id, parent_id=parent_id)
        raw_edges = list(relation_edges)
        if entity_type == "rule_revision" and len(normalized_attributes.get("scope_variant_ids", [variant_id])) > 1:
            raw_edges.extend({"source_id": node_id, "source_version": 1,
                             "target_ref": evidence_ref, "relation": "supports"}
                            for evidence_ref in normalized_attributes["validated_variant_evidence"].values())
        indexed_edges = self._normalize_edges(raw_edges, variant_id, context_id)
        saved = self.write_handle.store_knowledge_record(
            record, entity_type=entity_type, variant_id=variant_id, context_id=context_id,
            edges=indexed_edges,
        )
        return {"node_id": node_id, "version": saved["version"], "entity_type": entity_type,
                "variant_id": variant_id, "context_id": context_id, "event_sequence": saved["event_sequence"],
                "simulated": provenance["simulated"]}

    def revise(self, node_id: str, *, expected_version: int, statement: str | None = None,
               status: str | None = None, attributes: Mapping[str, Any] | None = None,
               evidence_refs: Sequence[str] | None = None, source_kind: str = "agent_inference",
               relation_edges: Sequence[Mapping[str, Any]] = (), reason: str) -> dict[str, Any]:
        self._ensure_open()
        node_id = _safe_id(node_id, "node_id")
        previous = self.read_handle.get_record(node_id)
        if previous is None or previous["record_type"] != "knowledge":
            raise KnowledgeError("knowledge node does not exist")
        if previous["version"] != expected_version:
            raise KnowledgeError("expected_version is stale; refusing lost update")
        old = previous["payload"]
        entity_type = old["entity_type"]
        new_statement = statement.strip() if statement is not None else old["statement"]
        new_status = status or old["status"]
        refs = list(evidence_refs if evidence_refs is not None else old["evidence_refs"])
        attrs = {**old["attributes"], **_json_object(attributes or {}, "attributes")}
        confidence_basis = old["confidence_basis"]
        self._validate_common(entity_type, old["variant_id"], old["context_id"], new_statement,
                              new_status, source_kind, old["access_mode"], previous["run_id"],
                              refs, confidence_basis, old.get("memory_type"),
                              previous["provenance"].get("simulated"))
        self._validate_entity(entity_type, new_status, attrs, refs, previous["run_id"],
                              confidence_basis, old["variant_id"])
        self._validate_run_provenance(previous["run_id"], old["access_mode"],
                                      previous["provenance"].get("simulated"))
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise KnowledgeError("revision reason must contain 1 to 500 characters")
        attrs["revision_reason"] = reason.strip()
        payload = {**old, "statement": new_statement, "status": new_status,
                   "evidence_refs": refs, "source_kind": source_kind, "attributes": attrs}
        provenance = {**previous["provenance"], "source_kind": source_kind,
                      "revision_of_version": previous["version"], "revision_reason": reason,
                      "evidence_refs": refs}
        record = self._record(node_id, payload, provenance, run_id=previous["run_id"],
                              parent_id=previous["parent_id"], version=expected_version + 1)
        indexed_edges = self._normalize_edges(relation_edges, old["variant_id"], old["context_id"])
        saved = self.write_handle.store_knowledge_record(
            record, entity_type=entity_type, variant_id=old["variant_id"],
            context_id=old["context_id"], edges=indexed_edges,
        )
        return {"node_id": node_id, "version": saved["version"], "previous_version": expected_version,
                "status": new_status, "event_sequence": saved["event_sequence"]}

    def link_evidence(self, local_key: str, *, claim_id: str, evidence_ref: str,
                      relation: str, rationale: str, source_kind: str,
                      variant_id: str, context_id: str, quality: str = "unrated",
                      simulated: bool, access_mode: str = "VISION_ONLY",
                      run_id: str | None = None) -> dict[str, Any]:
        if relation not in _EVIDENCE_RELATIONS:
            raise KnowledgeError("EvidenceLink relation must be supports/refutes/inconclusive")
        claim = self.read_handle.get_record(_safe_id(claim_id, "claim_id"))
        if claim is None or claim["payload"].get("entity_type") not in {"claim", "hypothesis", "rule_revision", "belief"}:
            raise KnowledgeError("EvidenceLink source must be an existing claim-like node")
        return self.create(
            "evidence_link", local_key, variant_id=variant_id, context_id=context_id,
            statement=rationale, status="active", source_kind=source_kind, simulated=simulated,
            access_mode=access_mode,
            run_id=run_id, evidence_refs=[_safe_id(evidence_ref, "evidence_ref")],
            attributes={"relation": relation, "quality": quality, "simulated": simulated,
                        "claim_id": claim_id, "method_id": "human-or-agent-evidence-link"},
            relation_edges=[{"source_id": claim_id, "source_version": claim["version"],
                             "target_ref": evidence_ref, "relation": relation}],
        )

    def record_contradiction(self, local_key: str, *, claim_ids: Sequence[str],
                             evidence_refs: Sequence[str], variant_id: str,
                             context_id: str, statement: str, disposition: str = "open",
                             source_kind: str = "agent_inference", run_id: str | None = None,
                             simulated: bool) -> dict[str, Any]:
        if len(claim_ids) < 2:
            raise KnowledgeError("a contradiction requires at least two existing claims")
        edges: list[dict[str, Any]] = []
        for claim_id in claim_ids:
            node = self.read_handle.get_record(_safe_id(claim_id, "claim_id"))
            if node is None or node["payload"].get("entity_type") not in {"claim", "hypothesis", "rule_revision", "belief"}:
                raise KnowledgeError("contradiction references an unknown claim-like node")
            edges.append({"source_id": claim_id, "source_version": node["version"],
                          "target_ref": claim_ids[0] if claim_id != claim_ids[0] else claim_ids[1],
                          "relation": "contradicts"})
        return self.create("contradiction", local_key, variant_id=variant_id,
                           context_id=context_id, statement=statement, status=disposition,
                           source_kind=source_kind, simulated=simulated, run_id=run_id,
                           evidence_refs=evidence_refs,
                           attributes={"claim_ids": list(claim_ids), "simulated": simulated},
                           relation_edges=edges)

    def relate_concept(self, source_id: str, target_ref: str, *, relation: str,
                       local_key: str, variant_id: str, context_id: str,
                       statement: str, source_kind: str = "human_annotation",
                       simulated: bool, run_id: str | None = None) -> dict[str, Any]:
        if relation not in {"alias_of", "split_from", "merged_from"}:
            raise KnowledgeError("concept relation must be alias_of, split_from, or merged_from")
        source = self.read_handle.get_record(_safe_id(source_id, "source_id"))
        if source is None or source["payload"].get("entity_type") != "concept":
            raise KnowledgeError("concept relation source must be a concept")
        statement = statement.strip()
        if not statement:
            raise KnowledgeError("concept relation requires a rationale")
        return self.create(
            "evidence_link", local_key, variant_id=variant_id, context_id=context_id,
            statement=statement, status="active", source_kind=source_kind, simulated=simulated,
            run_id=run_id, evidence_refs=[_safe_id(target_ref, "target_ref")],
            attributes={"relation": relation, "quality": "unrated", "concept_relation": True,
                        "simulated": simulated},
            relation_edges=[{"source_id": source_id, "source_version": source["version"],
                             "target_ref": target_ref, "relation": relation}],
        )

    def search(self, query: str = "", *, entity_types: Sequence[str] | None = None,
               variant_id: str | None = None, context_id: str | None = None,
               limit: int = 100) -> list[dict[str, Any]]:
        self._ensure_open()
        if not isinstance(query, str) or len(query) > 200:
            raise KnowledgeError("search query must be at most 200 characters")
        types = tuple(entity_types or sorted(_ENTITY_TYPES))
        if any(item not in _ENTITY_TYPES for item in types) or len(set(types)) != len(types):
            raise KnowledgeError("entity_types must be unique allowlisted values")
        rows = []
        for entity_type in types:
            rows.extend(self.read_handle.query_knowledge_nodes(
                entity_type=entity_type, variant_id=variant_id, context_id=context_id,
                search=query or None, limit=limit))
        return sorted(rows, key=lambda row: (row["created_at_utc"], row["record_id"]))[:limit]

    def timeline(self, *, variant_id: str | None = None,
                 context_id: str | None = None, limit: int = 1000) -> list[dict[str, Any]]:
        rows = self.read_handle.query_knowledge_nodes(variant_id=variant_id,
                                                      context_id=context_id, limit=limit,
                                                      include_history=True)
        return sorted(rows, key=lambda row: (row["created_at_utc"], row["record_id"], row["version"]))

    def rule_cards(self, *, variant_id: str | None = None,
                   context_id: str | None = None) -> list[dict[str, Any]]:
        rows = self.read_handle.query_knowledge_nodes(entity_type="rule_revision",
                                                      variant_id=variant_id, context_id=context_id,
                                                      limit=1000)
        return [row for row in rows if row["payload"].get("namespace") == "agent_knowledge"]

    def open_questions(self, *, variant_id: str | None = None,
                       context_id: str | None = None) -> list[dict[str, Any]]:
        rows = self.read_handle.query_knowledge_nodes(variant_id=variant_id,
                                                      context_id=context_id, limit=1000)
        statuses = {"proposed", "testing", "open", "unresolved", "inconclusive", "unknown"}
        return [row for row in rows if row["payload"].get("entity_type") in {"hypothesis", "contradiction", "prediction"}
                and row["payload"].get("status") in statuses]

    def export_markdown(self, *, variant_id: str | None = None,
                        context_id: str | None = None, filename: str = "encyclopedia.md") -> dict[str, Any]:
        self._ensure_open()
        if Path(filename).name != filename or filename in {".", ".."}:
            raise KnowledgeError("export filename must be a single local filename")
        rows = self.timeline(variant_id=variant_id, context_id=context_id)
        edges = self.read_handle.query_knowledge_edges(limit=10_000)
        included = {row["record_id"] for row in rows}
        lines = ["# Enciclopédia científica do agente", "",
                 "Gerada deterministicamente dos records agent_knowledge; nenhuma referência externa foi importada.", ""]
        for entity_type, title in (("concept", "Conceitos"), ("observation", "Observações"),
                                   ("claim", "Afirmações"), ("hypothesis", "Hipóteses"),
                                   ("experiment", "Experimentos"), ("rule_revision", "Regras"),
                                   ("belief", "Crenças"), ("skill", "Skills"),
                                   ("prediction", "Previsões"), ("contradiction", "Contradições")):
            selected = [row for row in rows if row["payload"].get("entity_type") == entity_type]
            lines.extend([f"## {title}", ""])
            if not selected:
                lines.extend(["_Sem registros._", ""])
                continue
            for row in selected:
                payload = row["payload"]
                lines.extend([f"### {payload['statement']}", "",
                              f"- ID/version: `{row['record_id']}` / {row['version']}",
                              f"- Variante/contexto: `{payload['variant_id']}` / `{payload['context_id']}`",
                              f"- Status/origem: `{payload['status']}` / `{payload['source_kind']}`",
                              f"- Base de confiança: `{payload['confidence_basis']}` (não é probabilidade sem calibração)",
                              f"- Evidências: {', '.join(f'`{ref}`' for ref in payload['evidence_refs']) or 'nenhuma registrada'}"])
                if payload["entity_type"] == "rule_revision":
                    attributes = payload["attributes"]
                    lines.append(f"- Escopo de variantes: `{json.dumps(attributes.get('scope_variant_ids', [payload['variant_id']]), ensure_ascii=False, sort_keys=True)}`")
                    lines.append(f"- Condições/exceções: `{json.dumps({'conditions': attributes.get('conditions'), 'exceptions': attributes.get('exceptions')}, ensure_ascii=False, sort_keys=True)}`")
                related = [edge for edge in edges if edge["source_id"] == row["record_id"]
                           and (edge["target_node_id"] in included or edge["target_node_id"] is None)]
                for edge in related:
                    lines.append(f"- Relação `{edge['relation']}` → `{edge['target_ref']}`")
                lines.append("")
        questions = self.open_questions(variant_id=variant_id, context_id=context_id)
        lines.extend(["## Perguntas em aberto", ""])
        if questions:
            lines.extend(f"- `{row['record_id']}` v{row['version']} — {row['payload']['statement']} ({row['payload']['status']})"
                         for row in questions)
        else:
            lines.append("_Sem registros._")
        lines.append("")
        content = ("\n".join(lines).rstrip() + "\n").encode("utf-8")
        digest = hashlib.sha256(content).hexdigest()
        path = self.export_root / filename
        if path.is_symlink() or path.exists():
            raise KnowledgeError("refusing to overwrite an existing or symlink export")
        temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()
        return {"path": str(path), "sha256": digest, "size_bytes": len(content), "record_count": len(rows)}

    def integrity_report(self) -> dict[str, Any]:
        self._ensure_open()
        event_store = self.read_handle.verify_integrity()
        graph = self.read_handle.verify_knowledge_indexes()
        return {"status": "PASS" if event_store["status"] == "PASS" and graph["status"] == "PASS" else "FAIL",
                "event_store": event_store, "knowledge_indexes": graph}

    def _validate_common(self, entity_type: str, variant_id: str, context_id: str,
                         statement: str, status: str, source_kind: str, access_mode: str,
                         run_id: str | None, evidence_refs: Sequence[str],
                         confidence_basis: str, memory_type: str | None,
                         simulated: Any) -> None:
        if entity_type not in _ENTITY_TYPES:
            raise KnowledgeError("entity_type is not allowlisted")
        _safe_id(variant_id, "variant_id")
        _safe_id(context_id, "context_id")
        if not isinstance(statement, str) or not statement.strip() or len(statement) > 2000:
            raise KnowledgeError("statement must contain 1 to 2000 characters")
        if not isinstance(status, str) or status not in _STATUSES[entity_type]:
            raise KnowledgeError(f"status is invalid for {entity_type}")
        if source_kind not in _SOURCE_KINDS:
            raise KnowledgeError("source_kind is not an accepted non-privileged provenance")
        if access_mode != "VISION_ONLY":
            raise AccessDenied("agent_knowledge creation is limited to VISION_ONLY provenance")
        if not isinstance(simulated, bool):
            raise KnowledgeError("simulated provenance must be an explicit boolean")
        if run_id is not None:
            _safe_id(run_id, "run_id")
        if entity_type == "observation" and (run_id is None or not evidence_refs):
            raise KnowledgeError("observations require run_id and at least one evidence reference")
        if entity_type == "observation" and source_kind not in {"visual_observation", "human_annotation"}:
            raise KnowledgeError("observation source must be a visual observation or human annotation")
        if not isinstance(evidence_refs, Sequence) or isinstance(evidence_refs, (str, bytes)):
            raise KnowledgeError("evidence_refs must be a sequence of opaque IDs")
        for ref in evidence_refs:
            _safe_id(ref, "evidence_ref")
        if confidence_basis not in {"not_calibrated", "qualitative_review", "empirical_calibration"}:
            raise KnowledgeError("confidence_basis must name a supported method; numeric confidence is not accepted")
        if memory_type is not None and memory_type not in _MEMORY_TYPES:
            raise KnowledgeError("memory_type must be episodic, spatial, semantic or procedural")

    def _validate_run_provenance(self, run_id: str | None, access_mode: str, simulated: bool) -> None:
        if run_id is None:
            return
        run = self.read_handle.get_record(run_id)
        if run is None or run["record_type"] != "run":
            raise KnowledgeError("linked run record is unavailable in agent_knowledge")
        if run["payload"].get("mode") != access_mode:
            raise AccessDenied("knowledge provenance mode differs from its linked run")
        run_simulated = run["payload"].get("simulated", run["provenance"].get("simulated"))
        if run_simulated is not simulated:
            raise KnowledgeError("knowledge simulation provenance differs from its linked run")

    def _validate_entity(self, entity_type: str, status: str, attributes: dict[str, Any],
                         evidence_refs: Sequence[str], run_id: str | None,
                         confidence_basis: str, variant_id: str) -> None:
        if entity_type == "rule_revision":
            variants = attributes.get("scope_variant_ids", [variant_id])
            if not isinstance(variants, list) or not variants or any(not isinstance(item, str) for item in variants):
                raise KnowledgeError("rule scope_variant_ids must be a non-empty list")
            if len(variants) > 1:
                validated = attributes.get("validated_variant_evidence")
                if not isinstance(validated, Mapping) or set(validated) != set(variants):
                    raise KnowledgeError("cross-variant rules require separate validation evidence for every variant")
                for ref in validated.values():
                    _safe_id(ref, "cross-variant validation evidence")
                if not set(validated.values()).issubset(set(evidence_refs)):
                    raise KnowledgeError("cross-variant validation evidence must also be listed as rule evidence_refs")
        if entity_type == "prediction":
            if not isinstance(attributes.get("imagined"), bool):
                raise KnowledgeError("prediction must declare whether it is imagined")
            if attributes["imagined"] and attributes.get("actual_observation_ref") is not None:
                raise KnowledgeError("imagined prediction cannot claim an actual observation")
        if entity_type == "evidence_link":
            relation = attributes.get("relation")
            if relation not in _EVIDENCE_RELATIONS | {"alias_of", "split_from", "merged_from"}:
                raise KnowledgeError("EvidenceLink requires an allowlisted relation")
            if attributes.get("quality", "unrated") not in {"unrated", "low", "medium", "high"}:
                raise KnowledgeError("EvidenceLink quality is qualitative, not a probability")
        if entity_type == "experiment" and status == "completed" and not evidence_refs:
            raise KnowledgeError("completed experiment requires evidence references")
        if entity_type == "skill" and attributes.get("origin") not in {"scripted", "learned", "human"}:
            raise KnowledgeError("skill origin must be explicit and separate from model weights")
        if entity_type == "concept":
            if not isinstance(attributes.get("provisional_label"), str) or not attributes["provisional_label"].strip():
                raise KnowledgeError("concept requires a provisional label")
            aliases = attributes.get("aliases", [])
            if not isinstance(aliases, list) or any(not isinstance(alias, str) for alias in aliases):
                raise KnowledgeError("concept aliases must be a list of strings")
        if confidence_basis == "empirical_calibration" and not attributes.get("calibration_artifact_ref"):
            raise KnowledgeError("empirical calibration requires an evidence/artifact reference")
        if confidence_basis == "empirical_calibration":
            _safe_id(attributes["calibration_artifact_ref"], "calibration_artifact_ref")
        if entity_type == "observation" and attributes.get("observed_status") == "observed" and not run_id:
            raise KnowledgeError("observed record must retain its run provenance")

    def _normalize_edges(self, edges: Sequence[Mapping[str, Any]], variant_id: str,
                         context_id: str) -> list[dict[str, Any]]:
        if not isinstance(edges, Sequence) or isinstance(edges, (str, bytes)):
            raise KnowledgeError("relation_edges must be a sequence")
        normalized = []
        for edge in edges:
            if not isinstance(edge, Mapping) or set(edge) - {"source_id", "source_version", "target_ref", "relation"}:
                raise KnowledgeError("relation edge has unsupported fields")
            relation = edge.get("relation")
            if relation not in _RELATIONS:
                raise KnowledgeError("relation is not allowlisted")
            normalized.append({"source_id": _safe_id(edge.get("source_id"), "source_id"),
                               "source_version": edge.get("source_version"),
                               "target_ref": _safe_id(edge.get("target_ref"), "target_ref"),
                               "relation": relation, "context_id": context_id})
        return normalized

    @staticmethod
    def _record(record_id: str, payload: Mapping[str, Any], provenance: Mapping[str, Any], *,
                run_id: str | None, parent_id: str | None, version: int = 1) -> dict[str, Any]:
        return {"record_type": "knowledge", "record_id": record_id, "version": version,
                "schema_version": SCHEMA_VERSION, "created_at_utc": _utc_now(),
                "source": "pg18_knowledge_graph", "run_id": run_id, "parent_id": parent_id,
                "provenance": dict(provenance), "payload": dict(payload)}

    def _ensure_open(self) -> None:
        if self._closed:
            raise KnowledgeError("knowledge graph is closed")
