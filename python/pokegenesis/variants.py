"""PG-24 private variant manifests, blind views, and preregistered splits."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")
_VARIANT_ID = re.compile(r"^var-[a-f0-9]{16,64}$")
_SHA256 = re.compile(r"^[a-f0-9]{64}$")
SPLITS = ("train", "dev", "test")


class VariantError(ValueError):
    """Variant manifest is unsafe, leaking, or not independently verified."""


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def preregister_splits(variant_ids: Sequence[str], secret: bytes) -> dict[str, Any]:
    """Assign train/dev/test deterministically from a private key; return private mapping and commitment."""
    if not isinstance(variant_ids, Sequence) or isinstance(variant_ids, (str, bytes)) or len(variant_ids) < 3:
        raise VariantError("at least three variant IDs are required to reserve train/dev/test")
    if any(not isinstance(item, str) or not _VARIANT_ID.fullmatch(item) for item in variant_ids) or len(set(variant_ids)) != len(variant_ids):
        raise VariantError("variant IDs must be unique opaque var-hex IDs")
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise VariantError("private split key must contain at least 32 bytes")
    ordered = sorted(variant_ids, key=lambda item: hmac.new(secret, item.encode(), hashlib.sha256).hexdigest())
    n = len(ordered)
    train_count = max(1, int(n * 0.7))
    dev_count = max(1, int(n * 0.15))
    if train_count + dev_count >= n:
        train_count, dev_count = n - 2, 1
    split_map = {item: ("train" if index < train_count else "dev" if index < train_count + dev_count else "test")
                 for index, item in enumerate(ordered)}
    body = {"method": "HMAC-SHA256 rank; approximate 70/15/15 with minimum 1 per split",
            "variant_ids": sorted(variant_ids), "split_map": split_map,
            "secret_commitment": hashlib.sha256(secret).hexdigest(), "selection_locked": True}
    body["split_manifest_sha256"] = hashlib.sha256(_canonical(body)).hexdigest()
    return body


def build_variant_manifest(*, variant_id: str, simulated: bool, backend: str,
                           base_hash: str | None = None, patch_hash: str | None = None,
                           semantic_changes: Sequence[Mapping[str, Any]] = (),
                           split_manifest_sha256: str | None = None,
                           verification_refs: Mapping[str, str] | None = None,
                           base_unchanged_verified: bool = False,
                           build_verified: bool = False, boot_verified: bool = False,
                           playability_verified: bool = False) -> dict[str, Any]:
    """Build a real manifest only after external checks; test fixture never claims a modified FireRed world."""
    if not isinstance(variant_id, str) or not _VARIANT_ID.fullmatch(variant_id):
        raise VariantError("variant_id must be an opaque var-hex identifier")
    if not isinstance(simulated, bool):
        raise VariantError("simulated must be explicit")
    if simulated:
        if backend != "software_fixture" or any((base_hash, patch_hash, semantic_changes)):
            raise VariantError("synthetic mode is software-only and cannot carry ROM/patch or semantic-game data")
        return {"schema_version": "pg24-v1", "variant_id": variant_id, "status": "software_fixture_only",
                "target": "none", "backend": backend, "mode": "VISION_ONLY", "simulated": True,
                "base_hash": None, "patch_hash": None, "semantic_changes": [], "split_manifest_sha256": None,
                "verification": {"base_unchanged": None, "build": None, "boot": None, "playability": None}}
    if backend != "local_build" or not all((base_unchanged_verified, build_verified, boot_verified, playability_verified)):
        raise VariantError("real variant is blocked until immutable base, build, boot, and playability are verified")
    if not isinstance(base_hash, str) or not _SHA256.fullmatch(base_hash) or not isinstance(patch_hash, str) or not _SHA256.fullmatch(patch_hash):
        raise VariantError("real variant requires recorded base and patch/build SHA-256 hashes")
    if not semantic_changes or any(not isinstance(item, Mapping) or not _ID.fullmatch(str(item.get("change_id", ""))) for item in semantic_changes):
        raise VariantError("real variant requires opaque semantic change IDs")
    if not isinstance(split_manifest_sha256, str) or not _SHA256.fullmatch(split_manifest_sha256):
        raise VariantError("real variant requires a preregistered split manifest commitment")
    required_refs = {"base_unchanged", "build", "boot", "playability"}
    if not isinstance(verification_refs, Mapping) or set(verification_refs) != required_refs or any(not isinstance(ref, str) or not ref.strip() for ref in verification_refs.values()):
        raise VariantError("real variant requires references for every independent verification gate")
    return {"schema_version": "pg24-v1", "variant_id": variant_id, "status": "verified_variant",
            "target": "pokemon_game_variant", "backend": backend, "mode": "VISION_ONLY", "simulated": False,
            "base_hash": base_hash, "patch_hash": patch_hash, "semantic_changes": [dict(x) for x in semantic_changes],
            "split_manifest_sha256": split_manifest_sha256, "verification_refs": dict(verification_refs),
            "verification": {"base_unchanged": True, "build": True, "boot": True, "playability": True}}


def agent_variant_view(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Allowlist the agent-facing task; never include semantic changes, split, hash, seed, logs, or target source."""
    if not isinstance(manifest, Mapping) or manifest.get("status") != "verified_variant" or manifest.get("simulated") is not False:
        raise VariantError("agent view requires a verified non-synthetic variant")
    if (manifest.get("backend") != "local_build" or not isinstance(manifest.get("base_hash"), str)
            or not _SHA256.fullmatch(manifest["base_hash"]) or not isinstance(manifest.get("patch_hash"), str)
            or not _SHA256.fullmatch(manifest["patch_hash"]) or not isinstance(manifest.get("verification"), Mapping)
            or not all(manifest["verification"].get(key) is True for key in ("base_unchanged", "build", "boot", "playability"))):
        raise VariantError("agent view requires all verified build gates and immutable-base hashes")
    refs = manifest.get("verification_refs")
    if not isinstance(refs, Mapping) or set(refs) != {"base_unchanged", "build", "boot", "playability"}:
        raise VariantError("agent view requires evidence references for all verification gates")
    if not isinstance(manifest.get("split_manifest_sha256"), str) or not _SHA256.fullmatch(manifest["split_manifest_sha256"]):
        raise VariantError("agent view requires a locked train/dev/test split commitment")
    changes = manifest.get("semantic_changes")
    if not isinstance(changes, list) or not changes or any(not isinstance(item, Mapping) or not _ID.fullmatch(str(item.get("change_id", ""))) for item in changes):
        raise VariantError("private semantic change records are incomplete")
    variant_id = manifest.get("variant_id")
    if not isinstance(variant_id, str) or not _VARIANT_ID.fullmatch(variant_id):
        raise VariantError("variant ID is invalid")
    view = {"schema_version": "pg24-v1", "variant_id": variant_id, "mode": "VISION_ONLY",
            "task": "Explore the current world using visible evidence. Identify unfamiliar outcomes, record uncertainty, and revise beliefs only from reviewed observations."}
    forbidden = ("semantic_changes", "split", "seed", "oracle", "base_hash", "patch_hash")
    serialized = json.dumps(view, ensure_ascii=False).casefold()
    if any(key in view for key in forbidden) or any(str(value).casefold() in serialized for value in manifest.get("semantic_changes", [])):
        raise VariantError("private variant data leaked into agent view")
    return view


def validate_split_manifest(value: Mapping[str, Any]) -> None:
    if not isinstance(value, Mapping):
        raise VariantError("split manifest must be an object")
    body = {key: item for key, item in value.items() if key != "split_manifest_sha256"}
    if hashlib.sha256(_canonical(body)).hexdigest() != value.get("split_manifest_sha256"):
        raise VariantError("split manifest commitment does not match")
    mapping = value.get("split_map")
    ids = value.get("variant_ids")
    if (not isinstance(ids, list) or any(not isinstance(item, str) or not _VARIANT_ID.fullmatch(item) for item in ids)
            or len(set(ids)) != len(ids) or not isinstance(mapping, Mapping) or set(mapping) != set(ids)
            or set(mapping.values()) != set(SPLITS)):
        raise VariantError("split map must contain train, dev, and test")
    if value.get("method") != "HMAC-SHA256 rank; approximate 70/15/15 with minimum 1 per split" or not isinstance(value.get("secret_commitment"), str) or not _SHA256.fullmatch(value["secret_commitment"]):
        raise VariantError("split commitment metadata is invalid")
    if value.get("selection_locked") is not True:
        raise VariantError("split selection must be locked before adaptation evaluation")
