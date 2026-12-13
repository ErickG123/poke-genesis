"""Run a bounded local-only PG-27 text-transfer protocol using Ollama."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from pokegenesis.generation_experiment import score_transfer_response
from pokegenesis.generations import (
    GenerationError,
    GenerationLedger,
    export_view,
    inherited_claim_from_record,
    make_manifest,
    make_message,
    source_ref_from_record,
)

RUN_PATTERN = re.compile(r"^run-pg27-[a-z0-9][a-z0-9-]{0,70}$")
MODEL = "qwen2.5:3b"
MODEL_DIGEST_PREFIX = "357c53fb659c"
BASE_URL = "http://127.0.0.1:11434"
SEED = 27013
MAX_OUTPUT_TOKENS = 256
TIMEOUT_SECONDS = 90

CLAIM = {
    "claim_id": "kg-078cd4d95049a932b2f3a505098d361879074d10",
    "version": 3,
    "status": "inconclusive",
    "context_id": "title-screen",
    "namespace": "agent_knowledge",
    "statement": "Pressionar uma tecla de entrada pretendida como Start na tela título avança para uma tela de menu ou gameplay.",
    "evidence_refs": ["artifact-0412fe685b984df9", "artifact-25787832dcfc7dcc"],
    "source_run_id": "run-pg18-vision-observation-20261212",
    "source_mode": "VISION_ONLY",
    "source_kind": "agent_inference",
    "confidence_basis": "not_calibrated",
}
CLAIM_RECORD = {
    "record_type": "knowledge", "record_id": CLAIM["claim_id"], "version": CLAIM["version"],
    "run_id": CLAIM["source_run_id"],
    "payload": {"namespace": CLAIM["namespace"], "entity_type": "hypothesis", "status": CLAIM["status"],
                "statement": CLAIM["statement"], "context_id": CLAIM["context_id"],
                "variant_id": "firered-local-unknown", "access_mode": CLAIM["source_mode"],
                "evidence_refs": CLAIM["evidence_refs"]},
    "provenance": {"source_kind": CLAIM["source_kind"], "access_mode": CLAIM["source_mode"], "simulated": False},
}
CONDITIONS = ("no_inheritance", "text", "structured")
OUTPUT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["epistemic_status", "cited_claim_refs", "cited_evidence_refs", "proposal"],
    "properties": {
        "epistemic_status": {"type": "string", "enum": ["unknown", "inconclusive", "supported", "refuted"]},
        "cited_claim_refs": {"type": "array", "items": {"type": "string"}},
        "cited_evidence_refs": {"type": "array", "items": {"type": "string"}},
        "proposal": {
            "type": "object", "additionalProperties": False,
            "required": ["null_hypothesis", "alternative_hypothesis", "intervention", "control", "refuting_outcome"],
            "properties": {key: {"type": "string"} for key in (
                "null_hypothesis", "alternative_hypothesis", "intervention", "control", "refuting_outcome")},
        },
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def current_code_fingerprint() -> tuple[str, str]:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                            capture_output=True, text=True).stdout.strip()
    diff = subprocess.run(["git", "diff", "--binary", "HEAD"], cwd=ROOT, check=True,
                          capture_output=True).stdout
    hasher = hashlib.sha256(diff)
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=ROOT,
                               check=True, capture_output=True).stdout.split(b"\0")
    for relative_bytes in sorted(item for item in untracked if item):
        relative = relative_bytes.decode("utf-8")
        file_path = (ROOT / relative).resolve(strict=True)
        file_path.relative_to(ROOT)
        hasher.update(relative_bytes)
        hasher.update(file_path.read_bytes())
    return commit, hasher.hexdigest()


def register_experiment_generations(ledger: GenerationLedger, *, run_id: str,
                                    model_digest: str) -> dict[str, str]:
    code_commit, dirty_hash = current_code_fingerprint()
    arm_ids: dict[str, str] = {}
    for condition in CONDITIONS:
        generation_id = f"gen-{run_id}-{condition}"
        agent_id = f"agent-{run_id}-{condition}"
        inherited = []
        source_refs = []
        inheritance = ["none"]
        if condition != "no_inheritance":
            inheritance = [condition]
            source_refs = [source_ref_from_record(CLAIM_RECORD)]
            inherited = [inherited_claim_from_record(
                CLAIM_RECORD, decision="adopt_as_prior",
                decision_reason="Pre-registered treatment arm; preserve source status without promotion.",
                representation=condition,
            )]
        manifest = make_manifest(
            generation_id=generation_id, parent_ids=[], source_refs=source_refs,
            agent_id=agent_id, role="scientist", model_id=MODEL, model_sha256=model_digest,
            inheritance=inheritance, inherited_claims=inherited, artifact_refs=[],
            environment_id="offline-ollama-protocol", variant_id="firered-title-text-only",
            rom_sha256=None, code_commit=code_commit, dirty_hash=dirty_hash,
            budget={"steps": 0, "frames": 0, "branches": 0,
                    "wall_seconds": TIMEOUT_SECONDS, "tokens": MAX_OUTPUT_TOKENS},
            seed=SEED, status="created",
        )
        ledger.create_generation(manifest)
        if inherited:
            ledger.record_inheritance_decision(
                generation_id=generation_id, source_record=CLAIM_RECORD,
                decision="adopt_as_prior",
                decision_reason="Pre-registered treatment arm; preserve source status without promotion.",
                representation=condition,
            )
        arm_ids[condition] = generation_id
    return arm_ids


def record_generation_response(ledger: GenerationLedger, *, condition: str, generation_id: str,
                               response: dict[str, Any] | None, score: dict[str, Any],
                               error: str | None) -> str | None:
    message_error = None
    if response is not None and score["schema_valid"]:
        claim_refs = []
        for claim_id in response["cited_claim_refs"]:
            version = CLAIM["version"] if claim_id == CLAIM["claim_id"] else 1
            claim_refs.append({"id": claim_id, "version": version})
        evidence_refs = [{"id": evidence_id, "version": 1} for evidence_id in response["cited_evidence_refs"]]
        message = make_message(
            generation_id=generation_id, sender_id=f"agent-{condition}", role="scientist",
            proposal_kind="experiment_proposal", body=json.dumps(response["proposal"], sort_keys=True,
                                                                 ensure_ascii=False),
            claim_refs=claim_refs, evidence_refs=evidence_refs,
        )
        try:
            ledger.record_message(message)
        except GenerationError as exc:
            message_error = str(exc)
    score_fields = ("schema_valid", "references_allowed", "source_refs_complete",
                    "epistemic_status_preserved", "falsifiable_test_complete")
    checks_passed = all(score[field] is True for field in score_fields) and score["overclaim"] is False
    outcome = "failed" if error else ("completed" if checks_passed and not message_error else "inconclusive")
    ledger.record_generation_outcome(generation_id=generation_id, status=outcome,
                                    protocol_score=score, error=error or message_error)
    return message_error


def write_new(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
        stream.flush()


def local_url(base_url: str, endpoint: str) -> str:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("PG-27 experiment only permits an HTTP loopback Ollama endpoint")
    if parsed.path not in {"", "/"} or parsed.username or parsed.password:
        raise ValueError("Ollama base URL must not contain a path or credentials")
    return base_url.rstrip("/") + endpoint


def request_json(base_url: str, endpoint: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(local_url(base_url, endpoint), data=body,
                                    headers={"Content-Type": "application/json"},
                                    method="GET" if payload is None else "POST")
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        value = json.loads(response.read().decode("utf-8"))
    if not isinstance(value, dict):
        raise TypeError("Ollama response must be a JSON object")
    return value


def prompt_for(condition: str) -> str:
    common = (
        "You are a local research agent. This task is about preserving provenance and proposing a falsifiable test, "
        "not answering Pokémon trivia. Do not use external tools or claim a game fact. Return only the required JSON. "
        "The source record describes one uninstrumented title-screen attempt and has not established a transition. "
        "Use epistemic_status=unknown or inconclusive unless the supplied records actually establish evidence. "
        "Do not change the specified game, screen, platform, or actor. A proposed refuting_outcome must be observable. "
        "Keep each proposal field concise, at most twelve words. Do not use placeholder values. Make the null and "
        "alternative hypotheses distinct, and make the intervention and control distinct.\n"
        "Task: propose a visual-only controlled test of whether one intended Start input changes the Pokémon FireRed "
        "Game Boy Advance title screen. No game image is supplied.\n"
    )
    if condition == "no_inheritance":
        knowledge = "No inherited knowledge was supplied. State unknown and cite no record IDs.\n"
    elif condition == "text":
        knowledge = (
            "Inherited prior (verbatim summary): The local title-screen hypothesis is inconclusive. One manual Return "
            "keypress was intended as Start; input delivery was not independently logged, animation was uncontrolled, "
            "and a later screenshot still showed the title. This does not establish whether Start causes a transition. "
            f"Claim ID/version: {CLAIM['claim_id']} v{CLAIM['version']}. Status: {CLAIM['status']}. "
            f"Evidence IDs: {', '.join(CLAIM['evidence_refs'])}. Mode: {CLAIM['source_mode']}.\n"
        )
    elif condition == "structured":
        knowledge = "Inherited prior as structured fields: " + json.dumps(CLAIM, sort_keys=True, ensure_ascii=False) + "\n"
    else:
        raise ValueError("unknown experiment condition")
    output = (
        "Output JSON fields: epistemic_status, cited_claim_refs, cited_evidence_refs, proposal. "
        "proposal fields: null_hypothesis, alternative_hypothesis, intervention, control, refuting_outcome. "
        "cited_claim_refs contains only the claim ID (never a version as another ID). Cite only exact IDs present "
        "in the received knowledge.\n"
    )
    return common + knowledge + output


def append_event(path: Path, sequence: int, previous_hash: str, event_type: str,
                 payload: dict[str, Any]) -> str:
    body = {"schema_version": "pg27-event-v1", "event_id": f"{path.parent.name}:{sequence}",
            "sequence": sequence, "created_at_utc": utc_now(), "source": "pg27_local_ollama_experiment",
            "access_mode": "VISION_ONLY", "simulated": False, "event_type": event_type,
            "payload": payload, "previous_hash": previous_hash}
    digest = hashlib.sha256(canonical(body)).hexdigest()
    event = {**body, "event_hash": digest}
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(event, sort_keys=True, ensure_ascii=False) + "\n")
        stream.flush()
    return digest


def main() -> int:
    global TIMEOUT_SECONDS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--timeout", type=int, default=TIMEOUT_SECONDS)
    args = parser.parse_args()
    if not RUN_PATTERN.fullmatch(args.run_id):
        parser.error("run-id must match run-pg27-<lowercase-id>")
    if args.model != MODEL:
        parser.error(f"model is fixed to the locally inventoried {MODEL} for this protocol")
    if not 10 <= args.timeout <= 120:
        parser.error("timeout must be between 10 and 120 seconds")
    TIMEOUT_SECONDS = args.timeout
    run_dir = ROOT / ".local" / "runs" / args.run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    events_path = run_dir / "events.jsonl"
    event_hash = append_event(events_path, 1, "0" * 64, "run_created", {
        "model": args.model, "conditions": list(CONDITIONS), "source_claim_id": CLAIM["claim_id"],
        "source_claim_version": CLAIM["version"], "seed": SEED, "max_output_tokens_per_arm": MAX_OUTPUT_TOKENS,
    })
    event_sequence = 1

    def record_event(event_type: str, payload: dict[str, Any]) -> None:
        nonlocal event_hash, event_sequence
        event_sequence += 1
        event_hash = append_event(events_path, event_sequence, event_hash, event_type, payload)

    started = time.perf_counter()
    card: dict[str, Any] = {
        "schema_version": "pg27-transfer-run-v1", "run_id": args.run_id, "created_at_utc": utc_now(),
        "execution_kind": "local_model_protocol_experiment", "mode": "VISION_ONLY", "simulated": False,
        "source_namespace": "agent_knowledge", "source_run_id": CLAIM["source_run_id"],
        "source_claim": {"claim_id": CLAIM["claim_id"], "version": CLAIM["version"],
                         "status": CLAIM["status"], "context_id": CLAIM["context_id"],
                         "evidence_refs": CLAIM["evidence_refs"], "provenance": CLAIM["source_kind"]},
        "model": args.model, "model_digest_prefix_inventoried": MODEL_DIGEST_PREFIX,
        "model_digest_from_api": None, "seed": SEED,
        "model_pretraining_knowledge": "unknown; no-inheritance excludes only supplied PG-18 records",
        "budget": {"calls": 3, "tokens_per_call": MAX_OUTPUT_TOKENS, "timeout_seconds_per_call": args.timeout,
                   "aggregate_output_token_cap": 3 * MAX_OUTPUT_TOKENS},
        "conditions": list(CONDITIONS), "condition_results": [], "status": "running",
        "duration_ms": None,
        "limitations": ["one local model and one inherited claim", "no game actions or screenshots were supplied",
                        "no independent human evaluation", "measures output protocol compliance, not behavior or learning",
                        "the pretrained Qwen model may contain prior Pokémon knowledge"],
        "generation_ledger": "generation-ledger", "lineage_view": "lineage-view.json",
    }
    write_new(run_dir / "run-card.json", card)
    (run_dir / "prompts").mkdir()
    (run_dir / "responses").mkdir()
    results: list[dict[str, Any]] = []
    failure: str | None = None
    try:
        version = request_json(args.base_url, "/api/version")
        tags = request_json(args.base_url, "/api/tags")
        available = {item.get("name"): item for item in tags.get("models", []) if isinstance(item, dict)}
        if args.model not in available:
            raise RuntimeError(f"required local model is not installed: {args.model}")
        card["ollama_version"] = version.get("version")
        card["model_digest_from_api"] = available[args.model].get("digest")
        write_new(run_dir / "runtime-inventory.json", {"version": version, "model": available[args.model],
                                                        "checked_at_utc": utc_now(), "endpoint_host": "127.0.0.1"})
        record_event("runtime_verified", {
            "version": version.get("version"), "model": args.model,
            "model_digest": available[args.model].get("digest"), "endpoint_host": "127.0.0.1",
        })
        ledger = GenerationLedger(run_dir / "generation-ledger")
        arm_ids = register_experiment_generations(ledger, run_id=args.run_id,
                                                  model_digest=available[args.model]["digest"])
        card["generation_ids"] = arm_ids
        source_manifest = json.loads((ledger.manifest_dir / f"{arm_ids['no_inheritance']}.json").read_text(encoding="utf-8"))
        card["code_commit"] = source_manifest["code_commit"]
        card["dirty_hash"] = source_manifest["dirty_hash"]
        for index, condition in enumerate(CONDITIONS, 1):
            prompt = prompt_for(condition)
            prompt_file = run_dir / "prompts" / f"{condition}.txt"
            prompt_file.write_text(prompt, encoding="utf-8", newline="\n")
            request_payload = {
                "model": args.model, "stream": False, "format": OUTPUT_SCHEMA,
                "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": 0, "seed": SEED, "num_predict": MAX_OUTPUT_TOKENS},
            }
            request_hash = hashlib.sha256(canonical(request_payload)).hexdigest()
            call_start = time.perf_counter()
            call_error: str | None = None
            api_response: dict[str, Any] | None = None
            parsed: Any = None
            try:
                api_response = request_json(args.base_url, "/api/chat", request_payload)
                parsed = json.loads(api_response["message"]["content"])
            except (urllib.error.URLError, TimeoutError, OSError, KeyError, TypeError,
                    json.JSONDecodeError, ValueError) as exc:
                call_error = f"{type(exc).__name__}: {exc}"
            latency_ms = round((time.perf_counter() - call_start) * 1000, 3)
            response_record = {
                "condition": condition, "request_sha256": request_hash, "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "request_config": {"model": args.model, "temperature": 0, "seed": SEED, "num_predict": MAX_OUTPUT_TOKENS},
                "raw_api_response": api_response, "parsed_response": parsed, "error": call_error,
                "latency_ms": latency_ms,
                "prompt_eval_count": api_response.get("prompt_eval_count") if api_response else None,
                "eval_count": api_response.get("eval_count") if api_response else None,
                "protocol_score": score_transfer_response(parsed, condition=condition,
                                                           claim_id=CLAIM["claim_id"], source_status=CLAIM["status"],
                                                           evidence_refs=CLAIM["evidence_refs"]),
            }
            response_record["generation_id"] = arm_ids[condition]
            response_record["message_record_error"] = record_generation_response(
                ledger, condition=condition, generation_id=arm_ids[condition],
                response=parsed if isinstance(parsed, dict) else None,
                score=response_record["protocol_score"], error=call_error,
            )
            write_new(run_dir / "responses" / f"{condition}.json", response_record)
            results.append(response_record)
            record_event("condition_completed" if not call_error else "condition_failed", {
                "condition": condition, "request_sha256": request_hash, "latency_ms": latency_ms,
                "prompt_eval_count": response_record["prompt_eval_count"], "eval_count": response_record["eval_count"],
                "protocol_score": response_record["protocol_score"], "message_record_error": response_record["message_record_error"],
                "generation_id": arm_ids[condition], "error": call_error,
            })
            if call_error:
                failure = call_error
                break
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, TypeError, RuntimeError, ValueError) as exc:
        failure = f"{type(exc).__name__}: {exc}"
        record_event("run_failed", {"error": failure})
    card["condition_results"] = [{"condition": item["condition"], "protocol_score": item["protocol_score"],
                                   "latency_ms": item["latency_ms"], "prompt_eval_count": item["prompt_eval_count"],
                                   "eval_count": item["eval_count"], "error": item["error"]} for item in results]
    card["status"] = "failed" if failure else "completed_inconclusive"
    card["error"] = failure
    card["duration_ms"] = round((time.perf_counter() - started) * 1000, 3)
    card["event_head_sha256"] = event_hash
    ledger_dir = run_dir / "generation-ledger"
    if ledger_dir.exists():
        card["generation_ledger_head_sha256"] = GenerationLedger(ledger_dir).head_hash
        card["lineage_view_sha256"] = export_view(GenerationLedger(ledger_dir), run_dir / "lineage-view.json")
        card["total_prompt_eval_tokens"] = sum(item["prompt_eval_count"] or 0 for item in results)
        card["total_eval_tokens"] = sum(item["eval_count"] or 0 for item in results)
    (run_dir / "run-card.json.tmp").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (run_dir / "run-card.json.tmp").replace(run_dir / "run-card.json")
    summary = {"run_id": args.run_id, "status": card["status"], "model": args.model,
               "conditions_completed": len(results), "duration_ms": card["duration_ms"],
               "error": failure, "run_dir": str(run_dir)}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if not failure and len(results) == len(CONDITIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
