"""Small, offline-first PokéGenesis bootstrap and diagnostics CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
ROM_REGISTRY = LOCAL / "rom-registry" / "rom-manifest.json"
ROM_REGISTRY_INDEX = LOCAL / "rom-registry" / "registry.json"
ROM_REGISTRY_DIR = LOCAL / "rom-registry"
ROM_SIGNATURES = ROOT / "configs" / "rom-signatures" / "firered.json"
MIN_GBA_IMAGE_SIZE = 0xC0
MAX_GBA_IMAGE_SIZE = 32 * 1024 * 1024
LOCAL_DIRS = (
    "rom-registry",
    "runs",
    "snapshots",
    "datasets",
    "models",
    "atlas/reference",
    "atlas/observed",
    "knowledge",
    "oracle",
    "variants",
    "benchmarks",
    "backups",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def hash_file(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_gba_header(data: bytes) -> dict[str, Any]:
    if len(data) < 0xC0:
        raise ValueError("GBA image is shorter than the 0xC0-byte header region")
    header = data[0xA0:0xC0]
    calculated_complement = (-(sum(data[0xA0:0xBD]) + 0x19)) & 0xFF
    return {
        "title": header[0:12].split(b"\0", 1)[0].decode("ascii", "replace").strip(),
        "game_code": header[12:16].decode("ascii", "replace"),
        "maker_code_hex": header[16:18].hex(),
        "fixed_value": header[18],
        "unit_code": header[19],
        "device_type": header[20],
        "software_version": header[28],
        "header_complement": header[29],
        "computed_header_complement": calculated_complement,
        "header_checksum_valid": header[29] == calculated_complement,
    }


def _is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def validate_rom_path(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    absolute = Path(os.path.abspath(candidate))
    for ancestor in (absolute, *absolute.parents):
        if _is_link_or_junction(ancestor):
            raise ValueError(f"symlink or junction path is not accepted: {ancestor.name or ancestor.anchor}")
    resolved = absolute.resolve(strict=True)
    if not resolved.is_file():
        raise ValueError("ROM path must point to a regular file")
    if resolved.suffix.lower() in {".zip", ".7z", ".rar", ".gz", ".xz"}:
        raise ValueError("compressed archives are not extracted or inspected automatically; provide an inspected .gba file")
    if resolved.suffix.lower() != ".gba":
        raise ValueError("ROM input must be an uncompressed .gba file")
    size = resolved.stat().st_size
    if size < MIN_GBA_IMAGE_SIZE:
        raise ValueError(f"GBA image is too short ({size} bytes; minimum header length is {MIN_GBA_IMAGE_SIZE})")
    if size > MAX_GBA_IMAGE_SIZE:
        raise ValueError(f"GBA image exceeds the defensive 32 MiB limit ({size} bytes)")
    return resolved


def load_rom_signatures(path: Path = ROM_SIGNATURES) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0.0" or not isinstance(data.get("profiles"), list):
        raise ValueError("ROM signature database has an unsupported schema")
    return data


def classify_rom(fingerprint: dict[str, Any], signatures: dict[str, Any] | None = None) -> dict[str, Any]:
    signature_data = signatures or load_rom_signatures()
    header = fingerprint["header"]
    matches = [
        profile
        for profile in signature_data["profiles"]
        if fingerprint["size_bytes"] == profile["size_bytes"]
        and fingerprint["sha1"] == profile["sha1"]
        and fingerprint["crc32"] == profile["crc32"]
        and header["game_code"] == profile["game_code"]
        and header["title"] == profile["header_title"]
        and header["maker_code_hex"] == profile["maker_code_hex"]
        and header["fixed_value"] == profile["fixed_value"]
        and header["software_version"] == profile["software_version"]
        and header["header_checksum_valid"]
    ]
    if len(matches) == 1:
        profile = matches[0]
        return {
            "classification": "known",
            "identity_status": "matched_reference_signature",
            "header_candidate": f"{header['game_code']}{header['software_version']}",
            "known_profile": {key: profile[key] for key in ("profile_id", "game", "revision_label", "region_label", "language_label")},
            "revision": profile["revision_label"],
            "region": profile["region_label"],
            "language": profile["language_label"],
        }
    candidate = f"{header['game_code']}{header['software_version']}"
    return {
        "classification": "unknown",
        "identity_status": "unmatched_reference_signature" if not matches else "ambiguous_reference_signature",
        "header_candidate": candidate if header["game_code"].strip("\0 ") else None,
        "known_profile": None,
        "revision": None,
        "region": None,
        "language": None,
    }


def inspect_rom(path: str | Path, origin_declared_by_user: str = "not_declared") -> dict[str, Any]:
    resolved = validate_rom_path(path)
    before = resolved.stat()
    sha256 = hashlib.sha256()
    sha1 = hashlib.sha1()
    crc32 = 0
    size_bytes = 0
    with resolved.open("rb") as stream:
        header_bytes = stream.read(0xC0)
        if len(header_bytes) != 0xC0:
            raise ValueError("GBA header could not be read completely")
        sha256.update(header_bytes)
        sha1.update(header_bytes)
        crc32 = zlib.crc32(header_bytes, crc32)
        size_bytes += len(header_bytes)
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha256.update(chunk)
            sha1.update(chunk)
            crc32 = zlib.crc32(chunk, crc32)
            size_bytes += len(chunk)
    after = resolved.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or size_bytes != after.st_size:
        raise ValueError("ROM changed while it was being inspected; no manifest was written")
    header = parse_gba_header(header_bytes)
    fingerprint = {
        "size_bytes": size_bytes,
        "sha256": sha256.hexdigest(),
        "sha1": sha1.hexdigest(),
        "crc32": f"{crc32 & 0xFFFFFFFF:08x}",
        "header": header,
    }
    signature_data = load_rom_signatures()
    identity = classify_rom(fingerprint, signature_data)
    rom_id = "rom-" + fingerprint["sha256"][:16]
    return {
        "schema_version": "1.1.0",
        "rom_id": rom_id,
        "variant_id": identity["known_profile"]["profile_id"] if identity["known_profile"] else f"variant-unverified-{fingerprint['sha256'][:16]}",
        **fingerprint,
        **identity,
        "validation_state": identity["identity_status"],
        "identity_reference": {
            "source": signature_data["source"],
            "schema_version": signature_data["schema_version"],
            "profiles_checked": [profile["profile_id"] for profile in signature_data["profiles"]],
        },
        "compatibility": {
            "status": "not_tested",
            "reason": "emulator compatibility is outside PG-01 and has not been executed",
        },
        "oracle_enabled": False,
        "offset_profile": None,
        "origin_declared_by_user": origin_declared_by_user.strip() or "not_declared",
        "created_at": utc_now(),
        "local_path": str(resolved),
    }


def root_roms() -> list[Path]:
    return sorted((path for path in ROOT.iterdir() if path.is_file() and path.suffix.lower() == ".gba"), key=lambda p: p.name.casefold())


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_name = temporary.name
            temporary.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)


def ensure_registry_directory(registry_dir: Path) -> None:
    absolute = Path(os.path.abspath(registry_dir))
    for ancestor in (absolute, *absolute.parents):
        if _is_link_or_junction(ancestor):
            raise ValueError("registry path contains a symlink or junction")
    absolute.mkdir(parents=True, exist_ok=True)


def load_registered_roms(registry_dir: Path = ROM_REGISTRY_DIR) -> list[dict[str, Any]]:
    index_path = registry_dir / "registry.json"
    if index_path.exists():
        data = json.loads(index_path.read_text(encoding="utf-8"))
        if data.get("schema_version") != "1.0.0" or not isinstance(data.get("entries"), list):
            raise ValueError("ROM registry index has an unsupported schema")
        return data["entries"]
    legacy_path = registry_dir / "rom-manifest.json"
    if legacy_path.exists():
        return [json.loads(legacy_path.read_text(encoding="utf-8"))]
    return []


def register_rom(path: str | Path, origin_declared_by_user: str, registry_dir: Path = ROM_REGISTRY_DIR) -> dict[str, Any]:
    origin = origin_declared_by_user.strip()
    if not origin:
        raise ValueError("--origin-declared must contain the user's stated origin; legal status is not inferred")
    ensure_registry_directory(registry_dir)
    manifest = inspect_rom(path, origin_declared_by_user=origin)
    entries = load_registered_roms(registry_dir)
    existing = next((entry for entry in entries if entry.get("rom_id") == manifest["rom_id"]), None)
    if existing:
        if existing.get("sha256") != manifest["sha256"]:
            raise ValueError("rom_id collision: registered full SHA-256 differs; existing record preserved")
        paths = existing.get("local_paths", [])
        if not paths and existing.get("local_path"):
            paths.append(existing["local_path"])
        if manifest["local_path"] not in paths:
            paths.append(manifest["local_path"])
        origins = existing.get("origin_declarations", [])
        previous_origin = existing.get("origin_declared_by_user")
        if previous_origin and previous_origin != "user-provided local file" and previous_origin not in origins:
            origins.append(previous_origin)
        if origin not in origins:
            origins.append(origin)
        manifest["created_at"] = existing.get("created_at", manifest["created_at"])
        manifest["registered_at"] = existing.get("registered_at", utc_now())
        manifest["updated_at"] = utc_now()
        manifest["local_paths"] = paths
        manifest["origin_declarations"] = origins
        entries[entries.index(existing)] = manifest
    else:
        manifest["registered_at"] = utc_now()
        manifest["updated_at"] = manifest["registered_at"]
        manifest["local_paths"] = [manifest["local_path"]]
        manifest["origin_declarations"] = [origin]
        entries.append(manifest)
    index = {"schema_version": "1.0.0", "updated_at": utc_now(), "entries": entries}
    atomic_write_json(registry_dir / "registry.json", index)
    return manifest


def public_rom_view(manifest: dict[str, Any]) -> dict[str, Any]:
    private_keys = {"local_path", "local_paths", "origin_declared_by_user", "origin_declarations", "source"}
    return {key: value for key, value in manifest.items() if key not in private_keys}


def verify_registered_rom(target: str | None = None, registry_dir: Path = ROM_REGISTRY_DIR) -> tuple[dict[str, Any], int]:
    entries = load_registered_roms(registry_dir)
    if target and re.fullmatch(r"rom-[0-9a-f]{16}", target):
        selected = [entry for entry in entries if entry.get("rom_id") == target]
        if not selected:
            raise ValueError(f"ROM id is not registered: {target}")
        entry = selected[0]
        candidates = entry.get("local_paths", []) or ([entry["local_path"]] if entry.get("local_path") else [])
    elif target:
        inspected = inspect_rom(target)
        selected = [entry for entry in entries if entry.get("rom_id") == inspected["rom_id"]]
        if not selected:
            raise ValueError("ROM content is not registered; run `rom register` first")
        entry = selected[0]
        candidates = [target]
    else:
        if len(entries) != 1:
            raise ValueError(f"verification requires a rom_id when registry contains {len(entries)} entries")
        entry = entries[0]
        candidates = entry.get("local_paths", []) or ([entry["local_path"]] if entry.get("local_path") else [])
    if not candidates:
        raise ValueError("registry entry has no private local path to verify")
    failures: list[str] = []
    for candidate in candidates:
        try:
            current = inspect_rom(candidate)
        except (OSError, ValueError) as error:
            failures.append(type(error).__name__)
            continue
        hash_matches = current["sha256"] == entry.get("sha256")
        header_matches = current["header"] == entry.get("header")
        report = {
            "rom_id": entry["rom_id"],
            "integrity": "verified" if hash_matches else "mismatch",
            "sha256_matches_registry": hash_matches,
            "header_matches_registry": header_matches,
            "classification": current["classification"],
            "identity_status": current["identity_status"],
            "oracle_enabled": False,
            "offset_profile": None,
        }
        return report, 0 if hash_matches and header_matches else 4
    raise ValueError("no registered ROM path could be inspected (" + ", ".join(failures) + ")")


def bootstrap() -> int:
    for relative in LOCAL_DIRS:
        (LOCAL / relative).mkdir(parents=True, exist_ok=True)
    roms = root_roms()
    if len(roms) == 1:
        current = inspect_rom(roms[0])
        if ROM_REGISTRY.exists():
            existing = json.loads(ROM_REGISTRY.read_text(encoding="utf-8"))
            if existing.get("sha256") != current["sha256"]:
                print("BLOCKED: an existing private ROM manifest has a different hash; it was preserved.")
                return 4
            print("Existing private ROM manifest matches; it was preserved.")
        else:
            atomic_write_json(ROM_REGISTRY, current)
            print("Private ROM manifest written to .local/rom-registry/rom-manifest.json")
    elif len(roms) > 1:
        print("Multiple root .gba files found; no ROM was selected or registered:")
        for path in roms:
            print(f"- {path.name}")
        print("Set an explicit ROM selection in a later ROM registration phase.")
        return 3
    else:
        print("No root .gba file found; private directories are ready, ROM inspection is blocked.")
        return 3
    print("Private runtime directories are ready. No packages or global tools were installed.")
    return 0


def command_doctor() -> int:
    print(f"Platform: {platform.platform()}")
    python_ok = sys.version_info >= (3, 12)
    print(f"{'PASS' if python_ok else 'FAIL'} Python {platform.python_version()} (requires >=3.12)")
    failures = 0 if python_ok else 1
    tools = (
        ("git", ["--version"], "repository operations"),
        ("node", ["--version"], "Angular 22 UI; official supported range includes Node ^24.15.0"),
        ("npm", ["--version"], "Angular package management"),
        ("rustc", ["--version"], "Tauri/Rust desktop"),
        ("cargo", ["--version"], "Tauri/Rust desktop"),
        ("tauri", ["--version"], "optional Tauri CLI"),
        ("ng", ["version"], "optional Angular CLI"),
        ("mgba", [], "mGBA executable presence only; version/API require the PG-02 spike"),
    )
    for name, args, purpose in tools:
        executable = shutil.which(name)
        if not executable:
            state, details = "MISSING", "not installed"
            if name in ("tauri", "ng", "mgba"):
                state = "OPTIONAL-MISSING"
        else:
            if name == "mgba":
                state, details = "FOUND", "executable found; version/API not queried"
            else:
                try:
                    result = subprocess.run([executable, *args], capture_output=True, text=True, timeout=10, check=False)
                    combined = (result.stdout + "\n" + result.stderr).strip()
                    output = combined.splitlines()
                    if name == "ng":
                        match = re.search(r"Angular CLI\s*:\s*([^\s]+)", combined)
                        details = f"Angular CLI {match.group(1)} (Angular 22 is the selected target)" if match else f"exit {result.returncode}"
                    else:
                        details = output[0] if output else f"exit {result.returncode}"
                    state = "FOUND" if result.returncode == 0 else "ERROR"
                    if name == "rustc" and "nightly" in details:
                        state = "FOUND-NIGHTLY"
                        details += " (stable toolchain required before reproducible desktop build)"
                except (OSError, subprocess.TimeoutExpired) as error:
                    state, details = "ERROR", type(error).__name__
        print(f"{state} {name}: {details} — {purpose}")
        if state in ("MISSING", "ERROR"):
            failures += 1
    free_bytes = shutil.disk_usage(ROOT).free
    print(f"INFO free disk bytes: {free_bytes}")
    roms = root_roms()
    print(f"INFO root .gba candidates: {len(roms)}")
    return 1 if failures else 0


def command_rom_inspect() -> int:
    roms = root_roms()
    if len(roms) != 1:
        print(f"BLOCKED: expected exactly one root .gba file; found {len(roms)}")
        return 3
    manifest = inspect_rom(roms[0])
    atomic_write_json(ROM_REGISTRY, manifest)
    public_view = {key: value for key, value in manifest.items() if key != "local_path"}
    print(json.dumps(public_view, indent=2, ensure_ascii=False))
    print("Private local path stored only in .local/rom-registry/rom-manifest.json")
    return 0


def command_rom(parsed: argparse.Namespace) -> int:
    if parsed.rom_command == "inspect":
        manifest = inspect_rom(parsed.path)
        print(json.dumps(public_rom_view(manifest), indent=2, ensure_ascii=False))
        return 0
    if parsed.rom_command == "register":
        manifest = register_rom(parsed.path, parsed.origin_declared)
        print(json.dumps(public_rom_view(manifest), indent=2, ensure_ascii=False))
        print("Registered privately in .local/rom-registry/; no ROM copy was created.")
        return 0
    if parsed.rom_command == "list":
        entries = load_registered_roms()
        summary = [
            {
                "rom_id": item.get("rom_id"),
                "variant_id": item.get("variant_id"),
                "classification": item.get("classification", "unknown"),
                "identity_status": item.get("identity_status", "legacy_unverified"),
                "size_bytes": item.get("size_bytes"),
                "sha256": item.get("sha256"),
            }
            for item in entries
        ]
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 0
    report, code = verify_registered_rom(parsed.target)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return code


def command_test() -> int:
    sys.path.insert(0, str(ROOT / "tests"))
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def command_atlas(parsed: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "python"))
    from pokegenesis.reference_atlas import (
        coverage_report,
        search_catalog,
        sync_catalog,
        verify_catalog,
        write_markdown,
    )

    if parsed.atlas_command == "sync":
        result = sync_catalog()
    elif parsed.atlas_command == "search":
        result = search_catalog(parsed.query, limit=parsed.limit, category=parsed.category)
    elif parsed.atlas_command == "coverage":
        result = coverage_report()
    elif parsed.atlas_command == "render":
        result = write_markdown()
    elif parsed.atlas_command == "verify":
        result = verify_catalog()
    else:
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_oracle(parsed: argparse.Namespace) -> int:
    if parsed.oracle_command != "status":
        return 2
    sys.path.insert(0, str(ROOT / "python"))
    from pokegenesis.oracle_adapter import load_profiles

    profiles = load_profiles()
    result = {
        "status": "READY_FOR_EXACT_PROFILE" if profiles else "BLOCKED",
        "production_profiles": len(profiles),
        "oracle_backend": "not_configured",
        "memory_writes": "unsupported",
        "capture_gate": "ClosedEpisode",
        "namespace": "oracle_eval",
        "reason": ("No exact, source-backed and cross-validated ROM profile is approved."
                   if not profiles else None),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_dataset(parsed: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "python"))
    from pokegenesis.datasets import DatasetRegistry

    registry = DatasetRegistry(parsed.dataset_id)
    if parsed.dataset_command == "create":
        result = registry.create(license_status=parsed.license_status, split_seed=parsed.split_seed,
                                 dedup_hamming_threshold=parsed.dedup_threshold)
        result = {key: result[key] for key in ("schema_version", "dataset_id", "version", "access", "storage")}
    elif parsed.dataset_command == "inspect":
        manifest = registry._load()
        result = {"dataset_id": manifest["dataset_id"], "version": manifest["version"],
                  "frames": len(manifest["frames"]), "split_audit": registry.audit_splits(),
                  "license_status": manifest["license_status"], "access": manifest["access"]}
    elif parsed.dataset_command == "import-png":
        groups = {key: value for key, value in {
            "session_id": parsed.session_id, "checkpoint_id": parsed.checkpoint_id,
            "variant_id": parsed.variant_id,
        }.items() if value is not None}
        label = None
        if parsed.class_name is not None:
            if parsed.annotator is None:
                raise ValueError("--annotator is required when --class-name is supplied")
            label = {"origin": "manual", "annotator": parsed.annotator,
                     "confidence": parsed.confidence, "review_state": "reviewed" if parsed.reviewed else "unreviewed",
                     "class_name": parsed.class_name,
                     "shapes": ([{"type": "bbox", "bbox": parsed.bbox}] if parsed.bbox else [])}
        result = registry.ingest_png(parsed.path, group_ids=groups, frame_id=parsed.frame_id,
                                     frame_index=parsed.frame_index, label=label)
    elif parsed.dataset_command == "preview":
        result = registry.preview_frame(parsed.frame_id)
    elif parsed.dataset_command == "audit":
        result = registry.audit_splits()
    elif parsed.dataset_command == "verify":
        result = registry.verify_integrity()
    elif parsed.dataset_command == "export":
        if parsed.format == "coco":
            export_path = registry.export_coco()
        else:
            export_path = registry.export_yolo()
        result = {"status": "EXPORTED", "dataset_id": parsed.dataset_id,
                  "format": parsed.format, "output_relative": export_path.relative_to(registry.path).as_posix(),
                  "local_only": True}
    elif parsed.dataset_command == "annotate":
        if parsed.annotator is None:
            raise ValueError("--annotator is required")
        label = {"origin": parsed.origin, "annotator": parsed.annotator,
                 "confidence": parsed.confidence, "review_state": parsed.review_state,
                 "class_name": parsed.class_name,
                 "shapes": ([{"type": "bbox", "bbox": parsed.bbox}] if parsed.bbox else [])}
        result = registry.annotate_frame(parsed.frame_id, label)
    else:
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_vision(parsed: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "python"))
    from pokegenesis.ocr import (
        evaluate_ocr,
        import_human_review_export,
        run_tesseract_rgb8,
    )
    from pokegenesis.png import decode_rgb8_png

    if parsed.vision_command == "ocr-png":
        image_path = Path(parsed.path).expanduser().resolve(strict=True)
        if not image_path.is_file() or image_path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("input must be a local PNG file no larger than 16 MiB")
        width, height, pixels = decode_rgb8_png(image_path.read_bytes())
        result = run_tesseract_rgb8(width, height, pixels, frame_id=parsed.frame_id,
                                    frame_index=parsed.frame_index, source="imported_image",
                                    simulated=parsed.simulated, language=parsed.language,
                                    psm=parsed.psm, upscale=parsed.upscale,
                                    executable=parsed.executable, timeout_seconds=parsed.timeout)
        output = result.to_dict()
    elif parsed.vision_command == "evaluate":
        references = json.loads(Path(parsed.references).read_text(encoding="utf-8"))
        predictions = json.loads(Path(parsed.predictions).read_text(encoding="utf-8"))
        output = evaluate_ocr(references, predictions, annotations_source=parsed.annotations_source,
                              split_name=parsed.split_name)
    else:
        output = {"origin": "human_intervention",
                  "records": import_human_review_export(parsed.queue, parsed.reviews)}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


def command_spatial(parsed: argparse.Namespace) -> int:
    sys.path.insert(0, str(ROOT / "python"))
    from pokegenesis.png import decode_rgb8_png
    from pokegenesis.spatial import (
        estimate_camera_shift,
        estimate_tile_grid,
        evaluate_spatial,
    )

    if parsed.spatial_command == "estimate-grid":
        frames = []
        dimensions = None
        for index, path in enumerate(parsed.paths, start=1):
            image_path = Path(path).expanduser().resolve(strict=True)
            if not image_path.is_file() or image_path.stat().st_size > 16 * 1024 * 1024:
                raise ValueError("input must be a local PNG no larger than 16 MiB")
            width, height, pixels = decode_rgb8_png(image_path.read_bytes())
            if dimensions is not None and dimensions != (width, height):
                raise ValueError("all frames in a grid estimate must have the same dimensions")
            dimensions = (width, height)
            frames.append((f"frame-input-{index}", pixels))
        result = estimate_tile_grid(*dimensions, frames, candidates=parsed.candidates,
                                    minimum_repeat_score=parsed.minimum_repeat_score,
                                    minimum_margin=parsed.minimum_margin)
        output = {key: value for key, value in result.__dict__.items()} if hasattr(result, "__dict__") else {
            "tile_size": result.tile_size, "offset_x": result.offset_x, "offset_y": result.offset_y,
            "repeat_score": result.repeat_score, "runner_up_score": result.runner_up_score,
            "status": result.status, "reason": result.reason, "frame_ids": result.frame_ids, "method": result.method,
        }
    elif parsed.spatial_command == "estimate-camera":
        previous_path = Path(parsed.previous).expanduser().resolve(strict=True)
        current_path = Path(parsed.current).expanduser().resolve(strict=True)
        previous = decode_rgb8_png(previous_path.read_bytes())
        current = decode_rgb8_png(current_path.read_bytes())
        if previous[:2] != current[:2]:
            raise ValueError("camera alignment images must have identical dimensions")
        result = estimate_camera_shift(*previous[:2], previous[2], current[2], previous_frame_id="frame-before",
                                       current_frame_id="frame-after", max_dx=parsed.max_dx, max_dy=parsed.max_dy)
        output = {"dx": result.dx, "dy": result.dy, "mae": result.mae, "margin": result.margin,
                  "status": result.status, "reason": result.reason, "previous_frame_id": result.previous_frame_id,
                  "current_frame_id": result.current_frame_id, "method": result.method}
    else:
        references = json.loads(Path(parsed.references).read_text(encoding="utf-8"))
        predictions = json.loads(Path(parsed.predictions).read_text(encoding="utf-8"))
        training_ids = json.loads(Path(parsed.training_frame_ids).read_text(encoding="utf-8")) if parsed.training_frame_ids else []
        output = evaluate_spatial(references, predictions, split_name=parsed.split_name,
                                  annotations_source=parsed.annotations_source, training_frame_ids=training_ids,
                                  expected_cell_count=parsed.expected_cell_count,
                                  observed_cell_count=parsed.observed_cell_count)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("bootstrap", help="prepare local private data directories")
    subparsers.add_parser("doctor", help="check local tools and ROM candidates")
    subparsers.add_parser("rom-inspect", help="legacy PG-00 root ROM inspection")
    subparsers.add_parser("test", help="run the repository's synthetic unit tests")
    rom_parser = subparsers.add_parser("rom", help="ROM inspection and registry commands")
    rom_subparsers = rom_parser.add_subparsers(dest="rom_command", required=True)
    inspect_parser = rom_subparsers.add_parser("inspect", help="inspect one .gba file without registering it")
    inspect_parser.add_argument("path", help="local path; quote paths containing spaces")
    register_parser = rom_subparsers.add_parser("register", help="register a ROM privately")
    register_parser.add_argument("path", help="local .gba path")
    register_parser.add_argument("--origin-declared", required=True, help="user-declared source; legal status is not inferred")
    rom_subparsers.add_parser("list", help="list registry entries without exposing local paths")
    verify_parser = rom_subparsers.add_parser("verify", help="verify a registered ROM hash and header")
    verify_parser.add_argument("target", nargs="?", help="rom_id or path to a registered .gba")
    atlas_parser = subparsers.add_parser("atlas", help="reference atlas search and coverage tools")
    atlas_subparsers = atlas_parser.add_subparsers(dest="atlas_command", required=True)
    atlas_subparsers.add_parser("sync", help="idempotently import curated source facts into private reference_atlas storage")
    search_parser = atlas_subparsers.add_parser("search", help="search the private reference atlas as researcher")
    search_parser.add_argument("query")
    search_parser.add_argument("--category", choices=("maps", "map_connections", "layouts", "tiles_and_behaviors", "warps", "npcs", "scripts", "encounters", "species", "moves", "items", "trainers", "quests", "ui_states", "mechanics", "limits"))
    search_parser.add_argument("--limit", type=int, default=50)
    atlas_subparsers.add_parser("coverage", help="show coverage counts and unknown denominators by category")
    atlas_subparsers.add_parser("render", help="regenerate the attributed Markdown atlas")
    atlas_subparsers.add_parser("verify", help="verify catalog records and private SQLite integrity")
    oracle_parser = subparsers.add_parser("oracle", help="inspect fail-closed oracle readiness")
    oracle_subparsers = oracle_parser.add_subparsers(dest="oracle_command", required=True)
    oracle_subparsers.add_parser("status", help="show approved exact profiles without reading private oracle data")
    dataset_parser = subparsers.add_parser("dataset", help="manage private local image datasets")
    dataset_subparsers = dataset_parser.add_subparsers(dest="dataset_command", required=True)
    create_dataset = dataset_subparsers.add_parser("create", help="create a private dataset card and manifest")
    create_dataset.add_argument("dataset_id")
    create_dataset.add_argument("--license-status", choices=("unknown", "user_owned", "permitted", "restricted"), default="unknown")
    create_dataset.add_argument("--split-seed", default="pg09-v1")
    create_dataset.add_argument("--dedup-threshold", type=int, default=0)
    inspect_dataset = dataset_subparsers.add_parser("inspect", help="show private dataset counts and split audit")
    inspect_dataset.add_argument("dataset_id")
    import_dataset = dataset_subparsers.add_parser("import-png", help="import one local PNG into a private dataset")
    import_dataset.add_argument("dataset_id")
    import_dataset.add_argument("path")
    import_dataset.add_argument("--session-id")
    import_dataset.add_argument("--checkpoint-id")
    import_dataset.add_argument("--variant-id")
    import_dataset.add_argument("--frame-id")
    import_dataset.add_argument("--frame-index", type=int, default=0)
    import_dataset.add_argument("--class-name")
    import_dataset.add_argument("--annotator")
    import_dataset.add_argument("--confidence", type=float, default=1.0)
    import_dataset.add_argument("--bbox", nargs=4, type=int)
    import_dataset.add_argument("--reviewed", action="store_true")
    preview_dataset = dataset_subparsers.add_parser("preview", help="render a local private debug bundle")
    preview_dataset.add_argument("dataset_id")
    preview_dataset.add_argument("frame_id")
    annotate_dataset = dataset_subparsers.add_parser("annotate", help="append a manual/visual/oracle label revision")
    annotate_dataset.add_argument("dataset_id")
    annotate_dataset.add_argument("frame_id")
    annotate_dataset.add_argument("--class-name", required=True)
    annotate_dataset.add_argument("--annotator", required=True)
    annotate_dataset.add_argument("--origin", choices=("manual", "visual"), default="manual")
    annotate_dataset.add_argument("--confidence", type=float, default=1.0)
    annotate_dataset.add_argument("--review-state", choices=("unreviewed", "reviewed", "rejected"), default="unreviewed")
    annotate_dataset.add_argument("--bbox", nargs=4, type=int)
    audit_dataset = dataset_subparsers.add_parser("audit", help="check group split isolation")
    audit_dataset.add_argument("dataset_id")
    verify_dataset = dataset_subparsers.add_parser("verify", help="verify RGB/PNG blobs, hashes and split integrity")
    verify_dataset.add_argument("dataset_id")
    export_dataset = dataset_subparsers.add_parser("export", help="export local COCO or YOLO package")
    export_dataset.add_argument("dataset_id")
    export_dataset.add_argument("--format", choices=("coco", "yolo"), required=True)
    vision_parser = subparsers.add_parser("vision", help="run local screen/OCR evaluation tools")
    vision_subparsers = vision_parser.add_subparsers(dest="vision_command", required=True)
    ocr_parser = vision_subparsers.add_parser("ocr-png", help="OCR one explicitly selected local PNG using local Tesseract")
    ocr_parser.add_argument("path")
    ocr_parser.add_argument("--frame-id", default="frame-imported-image")
    ocr_parser.add_argument("--frame-index", type=int, default=0)
    ocr_parser.add_argument("--language", required=True, help="installed Tesseract language, e.g. eng or por")
    ocr_parser.add_argument("--psm", type=int, default=6)
    ocr_parser.add_argument("--upscale", type=int, default=3)
    ocr_parser.add_argument("--timeout", type=float, default=15)
    ocr_parser.add_argument("--executable", help="explicit local Tesseract CLI path")
    ocr_parser.add_argument("--simulated", action="store_true", help="mark this input as a synthetic fixture")
    evaluate_parser = vision_subparsers.add_parser("evaluate", help="score predictions against separate annotation JSON")
    evaluate_parser.add_argument("references")
    evaluate_parser.add_argument("predictions")
    evaluate_parser.add_argument("--annotations-source", choices=("human", "synthetic_fixture"), required=True)
    evaluate_parser.add_argument("--split-name", choices=("validation", "test"), required=True)
    spatial_parser = subparsers.add_parser("spatial", help="run local RGB8 geometry and tracking baselines")
    spatial_subparsers = spatial_parser.add_subparsers(dest="spatial_command", required=True)
    grid_parser = spatial_subparsers.add_parser("estimate-grid", help="estimate candidate repeated-patch tile grid from local PNGs")
    grid_parser.add_argument("paths", nargs="+", help="explicitly selected local frame PNG paths")
    grid_parser.add_argument("--candidates", nargs="+", type=int, default=[4, 8, 12, 16, 24, 32])
    grid_parser.add_argument("--minimum-repeat-score", type=float, default=0.25)
    grid_parser.add_argument("--minimum-margin", type=float, default=0.05)
    camera_parser = spatial_subparsers.add_parser("estimate-camera", help="estimate bounded RGB pixel translation between two local PNGs")
    camera_parser.add_argument("previous")
    camera_parser.add_argument("current")
    camera_parser.add_argument("--max-dx", type=int, default=16)
    camera_parser.add_argument("--max-dy", type=int, default=12)
    spatial_eval = spatial_subparsers.add_parser("evaluate", help="evaluate spatial predictions against separate JSON annotations")
    spatial_eval.add_argument("references")
    spatial_eval.add_argument("predictions")
    spatial_eval.add_argument("--annotations-source", choices=("human", "synthetic_fixture"), required=True)
    spatial_eval.add_argument("--split-name", choices=("validation", "test"), required=True)
    spatial_eval.add_argument("--training-frame-ids", help="JSON array of training/calibration frame IDs")
    spatial_eval.add_argument("--expected-cell-count", type=int)
    spatial_eval.add_argument("--observed-cell-count", type=int)
    review_import_parser = vision_subparsers.add_parser("review-import", help="append desktop corrections to a private queue history")
    review_import_parser.add_argument("queue")
    review_import_parser.add_argument("reviews")
    parsed = parser.parse_args()
    try:
        if parsed.command == "bootstrap":
            return bootstrap()
        if parsed.command == "doctor":
            return command_doctor()
        if parsed.command == "rom-inspect":
            return command_rom_inspect()
        if parsed.command == "test":
            return command_test()
        if parsed.command == "rom":
            return command_rom(parsed)
        if parsed.command == "atlas":
            return command_atlas(parsed)
        if parsed.command == "oracle":
            return command_oracle(parsed)
        if parsed.command == "dataset":
            return command_dataset(parsed)
        if parsed.command == "vision":
            return command_vision(parsed)
        if parsed.command == "spatial":
            return command_spatial(parsed)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        if isinstance(error, OSError):
            print(f"error: local file operation failed ({type(error).__name__}); check the path and permissions", file=sys.stderr)
        else:
            print(f"error: {error}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
