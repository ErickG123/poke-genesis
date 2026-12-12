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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"
ROM_REGISTRY = LOCAL / "rom-registry" / "rom-manifest.json"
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
    return {
        "title": header[0:12].split(b"\0", 1)[0].decode("ascii", "replace").strip(),
        "game_code": header[12:16].decode("ascii", "replace"),
        "maker_code_hex": header[16:18].hex(),
        "fixed_value": header[18],
        "unit_code": header[19],
        "device_type": header[20],
        "software_version": header[28],
        "header_complement": header[29],
    }


def inspect_rom(path: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=True)
    if resolved.suffix.lower() != ".gba" or not resolved.is_file():
        raise ValueError("ROM candidate must be a regular .gba file")
    with resolved.open("rb") as stream:
        header_bytes = stream.read(0xC0)
    return {
        "schema_version": "1.0.0",
        "rom_id": "rom-" + hash_file(resolved, "sha256")[:16],
        "sha256": hash_file(resolved, "sha256"),
        "sha1": hash_file(resolved, "sha1"),
        "size_bytes": resolved.stat().st_size,
        "header": parse_gba_header(header_bytes),
        "revision": None,
        "language": None,
        "compatibility": {"status": "unknown", "reason": "not validated in PG-00"},
        "source": "user-provided local file",
        "created_at": utc_now(),
        "local_path": str(resolved),
    }


def root_roms() -> list[Path]:
    return sorted((path for path in ROOT.iterdir() if path.is_file() and path.suffix.lower() == ".gba"), key=lambda p: p.name.casefold())


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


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


def command_test() -> int:
    sys.path.insert(0, str(ROOT / "tests"))
    from test_pg import FoundationTests

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(FoundationTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("bootstrap", "doctor", "rom-inspect", "test"))
    command = parser.parse_args().command
    return {
        "bootstrap": bootstrap,
        "doctor": command_doctor,
        "rom-inspect": command_rom_inspect,
        "test": command_test,
    }[command]()


if __name__ == "__main__":
    raise SystemExit(main())
