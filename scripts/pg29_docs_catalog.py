"""Build a deterministic, local-only catalog of approved project documents."""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

CATALOG_VERSION = "1.0.0"
INCLUDED_DIRS = (
    "reports",
    "specifications",
    "adr",
    "benchmarks",
    "architecture",
    "game",
    "knowledge",
    "causal",
    "multiverse",
    "battles",
    "campaigns",
    "generations",
    "training",
    "datasets",
    "environments",
    "baselines",
    "rewards",
    "spatial",
    "progression",
    "world-model",
    "variants",
    "skills",
    "scientist",
    "oracle",
    "security",
    "operations",
    "research",
)
EXCLUDED_PATHS = {
    "game/rom-identity.md",
    "reports/PG-01-report.md",
    "operations/inventario-ambiente.md",
}
INTERNAL_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
PHASE_ID = re.compile(r"PG-(\d{2})|SPEC-(\d{4})|ADR-(\d{4})", re.IGNORECASE)
MAX_SOURCE_BYTES = 1_000_000
ROM_REPORT_PATTERNS = {
    "sha256": re.compile(r"\|\s*SHA-256\s*\|\s*`([0-9a-f]{64})`", re.IGNORECASE),
    "sha1": re.compile(r"\|\s*SHA-1\s*\|\s*`([0-9a-f]{40})`", re.IGNORECASE),
    "crc32": re.compile(r"\|\s*CRC-32\s*\|\s*`([0-9a-f]{8})`", re.IGNORECASE),
    "rom_id": re.compile(r"\|\s*`rom_id`\s*\|\s*`([^`]+)`"),
    "variant_id": re.compile(r"\|\s*`variant_id`\s*\|\s*`([^`]+)`"),
}


def private_rom_fingerprints(root: Path) -> list[str]:
    report = root / "docs" / "reports" / "PG-01-report.md"
    if not report.is_file():
        raise ValueError("PG-01 report is required to redact the local ROM fingerprint")
    content = report.read_text(encoding="utf-8")
    values = [pattern.search(content) for pattern in ROM_REPORT_PATTERNS.values()]
    missing = [key for key, match in zip(ROM_REPORT_PATTERNS, values, strict=True) if not match]
    if missing:
        raise ValueError(f"could not locate local ROM fingerprint fields for redaction: {', '.join(missing)}")
    return [match.group(1) for match in values if match]


def namespace_for(path: str) -> str:
    if path == "game/reference-atlas.md" or path.startswith("oracle/"):
        return "reference_atlas" if path == "game/reference-atlas.md" else "oracle_protocol"
    if path == "game/cobertura.md" or path.startswith("spatial/"):
        return "observed_atlas"
    if path.startswith(("knowledge/", "causal/", "multiverse/", "battles/", "generations/", "scientist/")):
        return "agent_knowledge_protocol"
    if path.startswith(("training/", "datasets/", "baselines/", "environments/", "rewards/")):
        return "training_and_evaluation"
    if path.startswith("security/"):
        return "security_contract"
    return "project_documentation"


def title_of(content: str, fallback: str) -> str:
    for line in content.splitlines():
        heading = re.match(r"^#\s+(.+?)\s*#*\s*$", line)
        if heading:
            return heading.group(1)
    return fallback


def phase_statuses(root: Path) -> dict[str, str]:
    status_file = root / "docs" / "STATUS.md"
    if not status_file.is_file():
        return {}
    result: dict[str, str] = {}
    row = re.compile(r"^\|\s*(PG-\d{2})[^|]*\|\s*(PASS|PARTIAL|IN_PROGRESS|BLOCKED|FAIL|NOT_STARTED)\s*\|", re.IGNORECASE)
    for line in status_file.read_text(encoding="utf-8").splitlines():
        match = row.match(line)
        if match:
            result[match.group(1).upper()] = match.group(2).upper()
    return result


def build_catalog(root: Path, generated_at: str | None = None) -> dict[str, Any]:
    docs_root = (root / "docs").resolve()
    private_values = private_rom_fingerprints(root)
    docs: dict[str, dict[str, Any]] = {}
    for folder in INCLUDED_DIRS:
        directory = docs_root / folder
        if not directory.is_dir():
            continue
        for source in sorted(directory.rglob("*.md")):
            rel = source.relative_to(docs_root).as_posix()
            if rel in EXCLUDED_PATHS or source.is_symlink():
                continue
            resolved = source.resolve()
            if docs_root not in resolved.parents:
                continue
            raw = source.read_bytes()
            if len(raw) > MAX_SOURCE_BYTES:
                raise ValueError(f"document exceeds {MAX_SOURCE_BYTES} bytes: {rel}")
            content = raw.decode("utf-8")
            for value in private_values:
                content = re.sub(re.escape(value), "[LOCAL_ROM_FINGERPRINT_REDACTED]", content, flags=re.IGNORECASE)
            visible_content = content.encode("utf-8")
            phase_match = PHASE_ID.search(PurePosixPath(rel).name)
            phase = f"PG-{phase_match.group(1)}" if phase_match and phase_match.group(1) else None
            if phase is None and phase_match and phase_match.group(2):
                spec_or_adr = PurePosixPath(rel).name[:4]
                phase = f"{spec_or_adr}-{phase_match.group(2)}"
            docs[rel] = {
                "id": rel,
                "path": rel,
                "title": title_of(content, PurePosixPath(rel).stem),
                "category": PurePosixPath(rel).parent.as_posix(),
                "namespace": namespace_for(rel),
                "phase": phase,
                "status": None,
                "sha256": hashlib.sha256(visible_content).hexdigest(),
                "content": content,
                "references": [],
            }

    statuses = phase_statuses(root)
    for item in docs.values():
        phase = item["phase"]
        status_key = phase if isinstance(phase, str) and phase.startswith("PG-") else None
        item["status"] = statuses.get(status_key) if status_key else None
        parent = PurePosixPath(item["path"]).parent
        refs: dict[str, dict[str, str]] = {}
        for label, href in INTERNAL_LINK.findall(item["content"]):
            target = href.split("#", 1)[0].strip()
            if not target or "://" in target or target.startswith(("mailto:", "#")):
                continue
            try:
                resolved_rel = posixpath.normpath((parent / PurePosixPath(target)).as_posix())
                normalized = str(PurePosixPath(resolved_rel))
            except (ValueError, TypeError):
                continue
            target_doc = docs.get(normalized)
            if target_doc is None:
                continue
            refs[normalized] = {"label": label.strip(), "target_id": normalized}
        item["references"] = [refs[key] for key in sorted(refs)]

    docs_list = [docs[key] for key in sorted(docs)]
    payload = json.dumps(docs_list, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "schema_version": CATALOG_VERSION,
        "generated_at_utc": generated_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "source_root": "docs/ (allowlisted Markdown; local build input)",
        "document_count": len(docs_list),
        "catalog_sha256": hashlib.sha256(payload).hexdigest(),
        "documents": docs_list,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="fail if output differs from generated catalog")
    args = parser.parse_args(argv)
    output = args.output if args.output.is_absolute() else args.root / args.output
    try:
        prior_timestamp = None
        if output.is_file():
            try:
                prior = json.loads(output.read_text(encoding="utf-8"))
                prior_timestamp = prior.get("generated_at_utc")
            except (OSError, json.JSONDecodeError):
                prior_timestamp = None
        catalog = build_catalog(args.root, generated_at=prior_timestamp)
        if not args.check and prior_timestamp and prior.get("catalog_sha256") != catalog["catalog_sha256"]:
            catalog = build_catalog(args.root)
        serialized = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
        if args.check:
            if not output.is_file() or output.read_text(encoding="utf-8") != serialized:
                print(f"catalog is stale: {output}", file=sys.stderr)
                return 1
            print(json.dumps({"status": "valid", "document_count": catalog["document_count"], "catalog_sha256": catalog["catalog_sha256"]}))
            return 0
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(serialized, encoding="utf-8", newline="\n")
        print(json.dumps({"status": "generated", "output": str(output), "document_count": catalog["document_count"], "catalog_sha256": catalog["catalog_sha256"]}))
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"catalog generation failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
