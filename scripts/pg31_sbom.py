"""Build a local CycloneDX inventory from locked desktop, Rust and Python dependencies."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps" / "desktop"
LOCKFILES = (
    ROOT / "apps" / "desktop" / "package-lock.json",
    ROOT / "apps" / "desktop" / "src-tauri" / "Cargo.lock",
    ROOT / "crates" / "pg-logging" / "Cargo.lock",
    ROOT / "requirements-pg09.lock",
    ROOT / "requirements-pg14.lock",
)


def _run_json(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> dict[str, Any]:
    completed = subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if completed.returncode:
        detail = completed.stderr.strip() or f"exit {completed.returncode}"
        raise RuntimeError(f"{Path(command[0]).name} inventory failed: {detail}")
    try:
        value = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{Path(command[0]).name} emitted invalid JSON") from exc
    if not isinstance(value, dict):
        raise TypeError(f"{Path(command[0]).name} output must be a JSON object")
    return value


def _component_license(expression: str | None) -> list[dict[str, Any]]:
    if not expression:
        return []
    return [{"license": {"expression": expression}}]


def _canonical_lockfile_bytes(content: bytes) -> bytes:
    """Normalize checkout line endings before deriving a portable lock digest."""
    return content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _npm_components() -> list[dict[str, Any]]:
    npm_command = "npm.cmd" if sys.platform == "win32" else "npm"
    sbom = _run_json(
        [npm_command, "sbom", "--package-lock-only", "--sbom-format", "cyclonedx", "--sbom-type", "application"],
        APP,
    )
    components: list[dict[str, Any]] = []
    for item in sbom.get("components", []):
        component = {
            "type": item.get("type", "library"),
            "name": item["name"],
            "version": item["version"],
            "purl": item.get("purl") or f"pkg:npm/{item['name']}@{item['version']}",
            "scope": "required",
            "properties": [{"name": "pokegenesis:ecosystem", "value": "npm"}],
        }
        if item.get("licenses"):
            component["licenses"] = item["licenses"]
        if item.get("hashes"):
            component["hashes"] = item["hashes"]
        components.append(component)
    return components


def _cargo_components() -> list[dict[str, Any]]:
    metadata = _run_json(
        ["cargo", "metadata", "--locked", "--format-version", "1", "--manifest-path", str(ROOT / "apps/desktop/src-tauri/Cargo.toml")],
        ROOT,
    )
    components: list[dict[str, Any]] = []
    for item in metadata.get("packages", []):
        component: dict[str, Any] = {
            "type": "library",
            "name": item["name"],
            "version": item["version"],
            "purl": f"pkg:cargo/{item['name']}@{item['version']}",
            "scope": "required",
            "properties": [{"name": "pokegenesis:ecosystem", "value": "cargo"}],
        }
        if item.get("license"):
            component["licenses"] = _component_license(item["license"])
        if item.get("checksum"):
            component["hashes"] = [{"alg": "SHA-256", "content": item["checksum"]}]
        components.append(component)
    return components


def _python_components() -> list[dict[str, Any]]:
    requirement = re.compile(r"^([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)(?:\s+#.*)?$")
    packages: dict[str, str] = {}
    for lockfile in LOCKFILES:
        if lockfile.suffix != ".lock" or lockfile.name.endswith("Cargo.lock"):
            continue
        for line in lockfile.read_text(encoding="utf-8").splitlines():
            match = requirement.match(line.strip())
            if match:
                name, version = match.groups()
                key = f"{name.casefold().replace('_', '-')}/{version}"
                if key in packages and packages[key] != name:
                    raise RuntimeError(f"conflicting Python package spelling for {name}")
                packages[key] = name
    return [
        {
            "type": "library",
            "name": name,
            "version": key.rsplit("/", 1)[1],
            "purl": f"pkg:pypi/{name.casefold().replace('_', '-')}@{key.rsplit('/', 1)[1]}",
            "scope": "required",
            "properties": [{"name": "pokegenesis:ecosystem", "value": "python-lock"}],
        }
        for key, name in packages.items()
    ]


def build_sbom() -> dict[str, Any]:
    missing = [path.relative_to(ROOT).as_posix() for path in LOCKFILES if not path.is_file()]
    if missing:
        raise RuntimeError(f"required lockfiles are missing: {', '.join(missing)}")
    all_components = _npm_components() + _cargo_components() + _python_components()
    unique: dict[str, dict[str, Any]] = {}
    for component in all_components:
        purl = component["purl"]
        current = unique.get(purl)
        if current is None:
            unique[purl] = component
        else:
            ecosystems = {
                item["value"] for item in current.get("properties", []) + component.get("properties", [])
            }
            current["properties"] = [
                {"name": "pokegenesis:ecosystem", "value": value} for value in sorted(ecosystems)
            ]
            if not current.get("licenses") and component.get("licenses"):
                current["licenses"] = component["licenses"]

    lock_hashes = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(_canonical_lockfile_bytes(path.read_bytes())).hexdigest()
        for path in LOCKFILES
    }
    tauri_config = json.loads((ROOT / "apps/desktop/src-tauri/tauri.conf.json").read_text(encoding="utf-8"))
    digest_seed = json.dumps(lock_hashes, sort_keys=True, separators=(",", ":"))
    serial = uuid.uuid5(uuid.NAMESPACE_URL, f"pokegenesis:pg31:{digest_seed}")
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{serial}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "tools": {"components": [{"type": "application", "name": "PokéGenesis PG-31 SBOM collector", "version": "1.0.0"}]},
            "component": {
                "type": "application",
                "name": tauri_config["productName"],
                "version": tauri_config["version"],
            },
            "properties": [
                {"name": f"pokegenesis:lock-sha256:{path}", "value": digest}
                for path, digest in sorted(lock_hashes.items())
            ],
        },
        "components": [unique[purl] for purl in sorted(unique)],
    }


def main() -> int:
    output = ROOT / "docs" / "security" / "sbom-local.cdx.json"
    try:
        sbom = build_sbom()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(sbom, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    except (OSError, RuntimeError, KeyError, TypeError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    missing_license = sum(not component.get("licenses") for component in sbom["components"])
    print(
        json.dumps(
            {
                "status": "generated",
                "output": output.relative_to(ROOT).as_posix(),
                "component_count": len(sbom["components"]),
                "missing_license_count": missing_license,
                "lockfiles": len(LOCKFILES),
                "sbom_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
