"""Curated, source-attributed FireRed reference atlas kept outside agent namespaces."""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .event_store import canonical_json
from .isolation import AccessRole, Namespace, open_namespace

SCHEMA_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BUNDLE = ROOT / "data" / "reference-atlas" / "firered-en-initial-v1.json"
DEFAULT_PRIVATE_ROOT = ROOT / ".local"
ATLAS_CATEGORIES = (
    "maps", "map_connections", "layouts", "tiles_and_behaviors", "warps", "npcs", "scripts",
    "encounters", "species", "moves", "items", "trainers", "quests", "ui_states", "mechanics", "limits",
)
ATLAS_STATUSES = {"NOT_MAPPED", "PARTIAL", "VERIFIED", "CONFLICT", "NOT_APPLICABLE"}
ATLAS_ENTITY_TYPES = {
    "map", "map_connection", "layout", "tile_behavior", "warp", "npc", "script", "encounter_table",
    "species", "move", "item", "trainer", "quest_flag", "ui_state", "mechanic", "limit",
}
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


class AtlasContractError(ValueError):
    """An atlas bundle or entry does not satisfy the versioned contract."""


def _require_id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise AtlasContractError(f"{field} must be a stable ID")
    return value


def load_bundle(path: str | Path = DEFAULT_BUNDLE) -> dict[str, Any]:
    """Load and validate the small, curated, source-pinned catalog bundle."""
    raw = Path(path).read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        raise AtlasContractError("atlas bundle exceeds 2 MiB")
    try:
        bundle = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AtlasContractError("atlas bundle is not valid UTF-8 JSON") from error
    if not isinstance(bundle, dict) or set(bundle) != {"schema_version", "catalog_id", "source_profile", "entries", "denominators"}:
        raise AtlasContractError("atlas bundle fields do not match v1")
    if bundle["schema_version"] != SCHEMA_VERSION:
        raise AtlasContractError("unsupported atlas bundle schema")
    _require_id(bundle["catalog_id"], "catalog_id")
    profile = bundle["source_profile"]
    required_profile = {"source_id", "repository_url", "revision", "license_status", "checked_at_utc", "scope", "target_rom_compatibility"}
    if not isinstance(profile, dict) or set(profile) != required_profile:
        raise AtlasContractError("source_profile fields do not match v1")
    _require_id(profile["source_id"], "source_id")
    if not isinstance(profile["repository_url"], str) or not profile["repository_url"].startswith("https://"):
        raise AtlasContractError("source repository must be an HTTPS URL")
    revision = profile["revision"]
    if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise AtlasContractError("source revision must be a full Git commit SHA")
    if profile["license_status"] not in {"declared", "not_declared", "unknown"}:
        raise AtlasContractError("source license status is unsupported")
    if profile["target_rom_compatibility"] not in {"unverified", "verified", "conflict"}:
        raise AtlasContractError("target ROM compatibility status is unsupported")
    if not isinstance(profile["scope"], str) or not profile["scope"].strip():
        raise AtlasContractError("source scope must be explicit")
    _validate_timestamp(profile["checked_at_utc"])
    denominators = bundle["denominators"]
    if not isinstance(denominators, dict) or set(denominators) != set(ATLAS_CATEGORIES):
        raise AtlasContractError("coverage denominators must list every known category")
    for category, denominator in denominators.items():
        if denominator is not None and (isinstance(denominator, bool) or not isinstance(denominator, int) or denominator < 0):
            raise AtlasContractError(f"denominator for {category} must be a non-negative integer or null")
    entries = bundle["entries"]
    if not isinstance(entries, list) or len(entries) > 100_000:
        raise AtlasContractError("entries must be a bounded array")
    entry_ids: set[str] = set()
    evidence_ids: set[str] = set()
    for entry in entries:
        _validate_entry(entry, profile, entry_ids, evidence_ids)
    return bundle


def _validate_timestamp(value: Any) -> None:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise AtlasContractError("timestamps must be ISO-8601 UTC ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise AtlasContractError("timestamp must be ISO-8601 UTC") from error
    if parsed.utcoffset() is None:
        raise AtlasContractError("timestamp must include UTC")


def _validate_entry(entry: Any, profile: Mapping[str, Any], entry_ids: set[str], evidence_ids: set[str]) -> None:
    required = {
        "schema_version", "entry_id", "variant_id", "category", "entity_type", "entity_id", "status",
        "facts", "source", "evidence", "confidence", "confidence_method", "compatibility",
    }
    if not isinstance(entry, dict) or set(entry) - (required | {"notes"}) or not required.issubset(entry):
        raise AtlasContractError("atlas entry has missing or unsupported fields")
    if entry["schema_version"] != SCHEMA_VERSION:
        raise AtlasContractError("unsupported entry schema version")
    entry_id = _require_id(entry["entry_id"], "entry_id")
    if entry_id in entry_ids:
        raise AtlasContractError(f"duplicate entry_id: {entry_id}")
    entry_ids.add(entry_id)
    _require_id(entry["variant_id"], "variant_id")
    _require_id(entry["entity_id"], "entity_id")
    if entry["category"] not in ATLAS_CATEGORIES or entry["status"] not in ATLAS_STATUSES:
        raise AtlasContractError("category or status is unsupported")
    if entry["entity_type"] not in ATLAS_ENTITY_TYPES:
        raise AtlasContractError("entity_type is unsupported")
    if not isinstance(entry["facts"], dict) or len(entry["facts"]) > 32:
        raise AtlasContractError("facts must be a bounded object")
    if len(canonical_json(entry["facts"]).encode("utf-8")) > 32 * 1024:
        raise AtlasContractError("facts exceed the 32 KiB entry cap")
    source = entry["source"]
    if not isinstance(source, dict) or set(source) != {"source_id", "repository_url", "revision", "file", "license_status"}:
        raise AtlasContractError("entry source citation fields do not match v1")
    if (source["source_id"] != profile["source_id"] or source["repository_url"] != profile["repository_url"]
            or source["revision"] != profile["revision"] or source["license_status"] != profile["license_status"]):
        raise AtlasContractError("entry citation does not match its pinned source profile")
    if not isinstance(source["file"], str) or not source["file"] or ".." in Path(source["file"]).parts:
        raise AtlasContractError("source file must be a relative repository path")
    evidence = entry["evidence"]
    if not isinstance(evidence, list) or not evidence or len(evidence) > 20:
        raise AtlasContractError("entry must cite bounded evidence")
    for item in evidence:
        if not isinstance(item, dict) or set(item) != {"evidence_id", "url", "file", "line_start", "line_end", "relation"}:
            raise AtlasContractError("evidence fields do not match v1")
        evidence_id = _require_id(item["evidence_id"], "evidence_id")
        if evidence_id in evidence_ids:
            raise AtlasContractError(f"duplicate evidence_id: {evidence_id}")
        evidence_ids.add(evidence_id)
        expected_source_suffix = f"/blob/{source['revision']}/{source['file']}"
        if (not isinstance(item["url"], str) or not item["url"].startswith("https://")
                or not item["url"].endswith(expected_source_suffix) or item["file"] != source["file"]):
            raise AtlasContractError("evidence URL/file does not match pinned source")
        start, end = item["line_start"], item["line_end"]
        if (isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool) or not isinstance(end, int)
                or start < 1 or end < start):
            raise AtlasContractError("evidence line range is invalid")
        if item["relation"] not in {"supports", "refutes", "context"}:
            raise AtlasContractError("evidence relation is unsupported")
    confidence = entry["confidence"]
    if confidence is not None and (isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1):
        raise AtlasContractError("confidence must be between 0 and 1, or unknown")
    if entry["confidence_method"] not in {"direct_source_field", "cross_source_agreement", "human_review", "not_calibrated", "unknown"}:
        raise AtlasContractError("confidence method is unsupported")
    if entry["compatibility"] not in {"source_profile_only", "verified_against_rom", "unverified", "conflict"}:
        raise AtlasContractError("compatibility state is unsupported")
    if entry.get("notes") is not None and (not isinstance(entry["notes"], str) or len(entry["notes"]) > 1000):
        raise AtlasContractError("notes exceed the limit")


def _knowledge_record(entry: Mapping[str, Any], profile: Mapping[str, Any], version: int) -> dict[str, Any]:
    created = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    source_refs = [{"evidence_id": item["evidence_id"], "url": item["url"], "file": item["file"],
                    "line_start": item["line_start"], "line_end": item["line_end"], "relation": item["relation"]}
                   for item in entry["evidence"]]
    return {
        "record_type": "knowledge",
        "record_id": f"reference:{profile['source_id']}:{entry['entry_id']}",
        "version": version,
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": created,
        "source": "pg07_reference_atlas",
        "run_id": None,
        "parent_id": None,
        "provenance": {
            "kind": "reference_source",
            "source_id": profile["source_id"],
            "repository_url": profile["repository_url"],
            "revision": profile["revision"],
            "license_status": profile["license_status"],
        },
        "payload": {
            "namespace": Namespace.REFERENCE_ATLAS.value,
            "statement": f"{entry['entity_type']} {entry['entity_id']} — status {entry['status']} in pinned source profile.",
            "status": entry["status"],
            "evidence_refs": source_refs,
            "entry_id": entry["entry_id"],
            "variant_id": entry["variant_id"],
            "category": entry["category"],
            "entity_type": entry["entity_type"],
            "entity_id": entry["entity_id"],
            "facts": entry["facts"],
            "confidence": entry["confidence"],
            "confidence_method": entry["confidence_method"],
            "compatibility": entry["compatibility"],
            "notes": entry.get("notes"),
        },
    }


def sync_catalog(bundle: Mapping[str, Any] | None = None, *, private_root: str | Path = DEFAULT_PRIVATE_ROOT) -> dict[str, Any]:
    """Idempotently persist curated entries under the researcher-only namespace."""
    catalog = dict(bundle) if bundle is not None else load_bundle()
    # Re-run the complete contract when callers supply an in-memory object.
    if bundle is not None:
        _validate_bundle_object(catalog)
    entries = catalog["entries"]
    profile = catalog["source_profile"]
    records = []
    with open_namespace(private_root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "read") as atlas:
        for entry in entries:
            record_id = f"reference:{profile['source_id']}:{entry['entry_id']}"
            existing = atlas.get_record(record_id)
            version = existing["version"] if existing else 1
            record = _knowledge_record(entry, profile, version)
            if existing is not None:
                record["created_at_utc"] = existing["created_at_utc"]
                if record != existing:
                    record["version"] = version + 1
            records.append(record)
    results = []
    with open_namespace(private_root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "write") as atlas:
        results.extend(atlas.store_record(record) for record in records)
    raw = canonical_json(catalog).encode("utf-8")
    return {
        "catalog_id": catalog["catalog_id"],
        "source_revision": profile["revision"],
        "entries": len(entries),
        "new_versions": sum(not row.get("idempotent", False) for row in results),
        "idempotent_versions": sum(row.get("idempotent", False) for row in results),
        "catalog_sha256": hashlib.sha256(raw).hexdigest(),
        "namespace": Namespace.REFERENCE_ATLAS.value,
        "execution_kind": "local_catalog_import",
    }


def _validate_bundle_object(catalog: dict[str, Any]) -> None:
    if not isinstance(catalog, dict) or set(catalog) != {"schema_version", "catalog_id", "source_profile", "entries", "denominators"}:
        raise AtlasContractError("atlas bundle fields do not match v1")
    if catalog["schema_version"] != SCHEMA_VERSION:
        raise AtlasContractError("unsupported atlas bundle schema")
    _require_id(catalog["catalog_id"], "catalog_id")
    profile = catalog["source_profile"]
    required_profile = {"source_id", "repository_url", "revision", "license_status", "checked_at_utc", "scope", "target_rom_compatibility"}
    if not isinstance(profile, dict) or set(profile) != required_profile:
        raise AtlasContractError("source_profile fields do not match v1")
    _require_id(profile["source_id"], "source_id")
    if not isinstance(profile["repository_url"], str) or not profile["repository_url"].startswith("https://"):
        raise AtlasContractError("source repository must be an HTTPS URL")
    if not isinstance(profile["revision"], str) or not re.fullmatch(r"[a-f0-9]{40}", profile["revision"]):
        raise AtlasContractError("source revision must be a full Git commit SHA")
    if profile["license_status"] not in {"declared", "not_declared", "unknown"}:
        raise AtlasContractError("source license status is unsupported")
    if profile["target_rom_compatibility"] not in {"unverified", "verified", "conflict"}:
        raise AtlasContractError("target ROM compatibility status is unsupported")
    if not isinstance(profile["scope"], str) or not profile["scope"].strip():
        raise AtlasContractError("source scope must be explicit")
    _validate_timestamp(profile["checked_at_utc"])
    denominators = catalog["denominators"]
    if not isinstance(denominators, dict) or set(denominators) != set(ATLAS_CATEGORIES):
        raise AtlasContractError("coverage denominators must list every known category")
    for category, denominator in denominators.items():
        if denominator is not None and (isinstance(denominator, bool) or not isinstance(denominator, int) or denominator < 0):
            raise AtlasContractError(f"denominator for {category} must be a non-negative integer or null")
    entries = catalog["entries"]
    if not isinstance(entries, list) or len(entries) > 100_000:
        raise AtlasContractError("entries must be a bounded array")
    entry_ids: set[str] = set()
    evidence_ids: set[str] = set()
    for entry in entries:
        _validate_entry(entry, profile, entry_ids, evidence_ids)


def search_catalog(query: str, *, private_root: str | Path = DEFAULT_PRIVATE_ROOT, limit: int = 50,
                   category: str | None = None) -> dict[str, Any]:
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise AtlasContractError("search query must contain 1–200 characters")
    if category is not None and category not in ATLAS_CATEGORIES:
        raise AtlasContractError("unknown atlas category")
    with open_namespace(private_root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "read") as atlas:
        rows = atlas.query_records(search=query.strip(), record_type="knowledge", limit=limit)
    matches = [row for row in rows if row["payload"].get("namespace") == Namespace.REFERENCE_ATLAS.value
               and (category is None or row["payload"].get("category") == category)]
    return {"query": query.strip(), "category": category, "matches": matches, "limit": limit,
            "namespace": Namespace.REFERENCE_ATLAS.value}


def coverage_report(*, private_root: str | Path = DEFAULT_PRIVATE_ROOT, denominators: Mapping[str, int | None] | None = None) -> dict[str, Any]:
    denominator_map = dict(denominators) if denominators is not None else load_bundle()["denominators"]
    if set(denominator_map) != set(ATLAS_CATEGORIES):
        raise AtlasContractError("coverage denominator categories are incomplete")
    with open_namespace(private_root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "read") as atlas:
        rows = atlas.query_records(record_type="knowledge", limit=1000)
    counts: dict[str, Counter[str]] = {category: Counter() for category in ATLAS_CATEGORIES}
    for row in rows:
        payload = row["payload"]
        if payload.get("namespace") == Namespace.REFERENCE_ATLAS.value and payload.get("category") in counts:
            counts[payload["category"]][payload.get("status", "NOT_MAPPED")] += 1
    categories = {}
    for category in ATLAS_CATEGORIES:
        total = sum(counts[category].values())
        denominator = denominator_map[category]
        categories[category] = {
            "entries": total,
            "by_status": dict(sorted(counts[category].items())),
            "denominator": denominator if denominator is not None else "unknown",
            "coverage_fraction": (sum(counts[category][status] for status in ("VERIFIED", "NOT_APPLICABLE")) / denominator
                                  if denominator else None),
        }
    return {"namespace": Namespace.REFERENCE_ATLAS.value, "categories": categories,
            "total_entries": sum(item["entries"] for item in categories.values())}


def verify_catalog(*, private_root: str | Path = DEFAULT_PRIVATE_ROOT) -> dict[str, Any]:
    bundle = load_bundle()
    with open_namespace(private_root, AccessRole.RESEARCHER, Namespace.REFERENCE_ATLAS, "read") as atlas:
        integrity = atlas.verify_integrity()
        rows = atlas.query_records(record_type="knowledge", limit=1000)
    indexed = {row["payload"].get("entry_id") for row in rows
               if row["payload"].get("namespace") == Namespace.REFERENCE_ATLAS.value}
    expected = {entry["entry_id"] for entry in bundle["entries"]}
    return {"status": "PASS" if integrity["status"] == "PASS" and expected.issubset(indexed) else "FAIL",
            "sqlite_integrity": integrity["status"], "catalog_id": bundle["catalog_id"],
            "expected_entries": len(expected), "indexed_entries": len(expected & indexed),
            "missing_entry_ids": sorted(expected - indexed), "catalog_sha256": hashlib.sha256(canonical_json(bundle).encode("utf-8")).hexdigest()}


def render_markdown(bundle: Mapping[str, Any] | None = None) -> str:
    catalog = dict(bundle) if bundle is not None else load_bundle()
    _validate_bundle_object(catalog)
    profile = catalog["source_profile"]
    lines = [
        "# Atlas de referência — FireRed",
        "",
        "Este documento contém apenas fatos da fonte de referência citada. Não é atlas observado e não foi entregue ao agente.",
        "A compatibilidade com a ROM local permanece **não verificada**.",
        "",
        f"- Catálogo: `{catalog['catalog_id']}`",
        f"- Fonte: [{profile['source_id']}]({profile['repository_url']})",
        f"- Commit: `{profile['revision']}`",
        f"- Licença declarada no metadata do GitHub: `{profile['license_status']}`",
        "- Denominadores: desconhecidos, salvo documentação futura compatível.",
        "",
        "## Entradas curadas",
        "",
        "| Categoria | ID | Status na fonte | Fatos curados | Evidência | Compatibilidade |",
        "|---|---|---|---|---|---|",
    ]
    for entry in catalog["entries"]:
        fact_text = "; ".join(f"{key}={value}" for key, value in sorted(entry["facts"].items()))
        evidence = entry["evidence"][0]
        citation = f"[{evidence['file']}:{evidence['line_start']}–{evidence['line_end']}]({evidence['url']})"
        lines.append(f"| {entry['category']} | `{entry['entity_id']}` | {entry['status']} | {fact_text} | {citation} | {entry['compatibility']} |")
    lines.extend(("", "## Lacunas", "", "Tiles/geometria, layouts completos, warps internos, NPCs/scripts, encontros, espécies, itens, trainers, quests, UI, mecânicas e limites permanecem sem cobertura inicial. O catálogo lista esses denominadores como unknown; ausência de entrada não significa ausência no jogo.", ""))
    return "\n".join(lines)


def write_markdown(path: str | Path = ROOT / "docs" / "game" / "reference-atlas.md") -> dict[str, Any]:
    destination = Path(path).resolve()
    if not destination.is_relative_to(ROOT.resolve()):
        raise AtlasContractError("generated atlas Markdown must stay inside the repository")
    content = render_markdown().encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    return {"file": destination.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content), "catalog_id": load_bundle()["catalog_id"]}
