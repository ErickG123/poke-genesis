"""Deterministic, auditable PG-20 research-cycle orchestration.

This module schedules and records work; it does not control an emulator or train a model.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
import uuid
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STAGES = ("observe", "question", "hypothesize", "plan", "experiment", "analyze", "revise", "publish", "select_next")
TERMINAL = {"complete", "blocked", "stopped"}
LIMITS = ("cycles", "steps", "frames", "branches", "wall_seconds", "journal_bytes")


class ScientistError(ValueError):
    """Invalid or unsafe scientist run operation."""


def _canonical(value: Mapping[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _safe_id(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", value):
        raise ScientistError("run_id must be a safe opaque identifier")
    return value


def _budget(value: Mapping[str, Any]) -> dict[str, float | int]:
    if set(value) != set(LIMITS):
        raise ScientistError(f"budget must define exactly: {', '.join(LIMITS)}")
    result: dict[str, float | int] = {}
    for name in LIMITS:
        item = value[name]
        if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item) or item <= 0:
            raise ScientistError(f"budget.{name} must be finite and positive")
        if name != "wall_seconds" and (not isinstance(item, int) or item < 1):
            raise ScientistError(f"budget.{name} must be a positive integer")
        result[name] = item
    return result


class ScientistRun:
    """Append-only JSONL journal with hash-chain validation and finite budgets."""

    def __init__(self, directory: Path, card: dict[str, Any], events: list[dict[str, Any]]):
        self.directory = directory
        self.card = card
        self.events = events
        self.journal = directory / "journal.jsonl"
        self._active_started = time.monotonic() if card["state"] not in TERMINAL | {"paused"} else None

    @classmethod
    def create(cls, root: Path, run_id: str, budget: Mapping[str, Any], *, mode: str = "VISION_ONLY", simulated: bool = False) -> ScientistRun:
        run_id = _safe_id(run_id)
        limits = _budget(budget)
        if mode != "VISION_ONLY" or not isinstance(simulated, bool):
            raise ScientistError("PG-20 only permits explicit VISION_ONLY runs")
        directory = (Path(root) / run_id).resolve()
        directory.mkdir(parents=True, exist_ok=False)
        card = {
            "schema_version": "pg20-v1", "run_id": run_id, "created_at": datetime.now(timezone.utc).isoformat(),
            "mode": mode, "simulated": simulated, "state": "observe", "cycle": 1,
            "budget": limits, "usage": {**{name: 0 for name in LIMITS}, "cycles": 1}, "last_hash": "0" * 64,
            "active_wall_seconds": 0.0, "paused_from": None,
        }
        run = cls(directory, card, [])
        run._write_card(exclusive=True)
        run._append("created", "observe", {"mode": mode, "simulated": simulated, "budget": limits})
        return run

    @classmethod
    def resume(cls, directory: Path) -> ScientistRun:
        directory = Path(directory).resolve()
        card = json.loads((directory / "run-card.json").read_text(encoding="utf-8"))
        events = []
        previous = "0" * 64
        journal = directory / "journal.jsonl"
        for line_number, line in enumerate(journal.read_text(encoding="utf-8").splitlines(), 1):
            event = json.loads(line)
            digest = event.pop("event_hash", None)
            if event.get("previous_hash") != previous or digest != hashlib.sha256(_canonical(event)).hexdigest():
                raise ScientistError(f"journal hash chain invalid at line {line_number}")
            event["event_hash"] = digest
            previous = digest
            events.append(event)
        if not events or card.get("last_hash") != previous:
            raise ScientistError("run card and journal do not agree")
        last = events[-1]
        if (card.get("state") != last.get("state") or card.get("cycle") != last.get("cycle")
                or card.get("mode") != last.get("mode") or card.get("simulated") != last.get("simulated")
                or card.get("run_id") != last.get("event_id", "").rsplit(":", 1)[0]
                or card.get("usage", {}).get("journal_bytes") != journal.stat().st_size):
            raise ScientistError("run card metadata does not match the journal head")
        if card["state"] in TERMINAL:
            raise ScientistError("terminal runs cannot be resumed")
        return cls(directory, card, events)

    def _write_card(self, *, exclusive: bool = False) -> None:
        path = self.directory / "run-card.json"
        data = json.dumps(self.card, indent=2, ensure_ascii=False) + "\n"
        if exclusive:
            with path.open("x", encoding="utf-8") as stream:
                stream.write(data)
        else:
            temporary = self.directory / f".run-card-{uuid.uuid4().hex}.tmp"
            temporary.write_text(data, encoding="utf-8")
            temporary.replace(path)

    def _append(self, event_type: str, state: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        body = {
            "sequence": len(self.events) + 1, "event_id": f"{self.card['run_id']}:{len(self.events) + 1}",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(), "event_type": event_type,
            "state": state, "cycle": self.card["cycle"], "mode": self.card["mode"],
            "simulated": self.card["simulated"], "payload": dict(payload), "previous_hash": self.card["last_hash"],
        }
        digest = hashlib.sha256(_canonical(body)).hexdigest()
        event = {**body, "event_hash": digest}
        encoded = json.dumps(event, sort_keys=True, ensure_ascii=False) + "\n"
        projected = self.journal.stat().st_size + len(encoded.encode("utf-8")) if self.journal.exists() else len(encoded.encode("utf-8"))
        if projected > self.card["budget"]["journal_bytes"]:
            raise ScientistError("journal byte budget exhausted; event was not appended")
        with self.journal.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
            stream.flush()
        self.events.append(event)
        self.card["last_hash"] = digest
        self.card["usage"]["journal_bytes"] = projected
        self._write_card()
        return event

    def _active_seconds(self) -> float:
        elapsed = self.card["active_wall_seconds"]
        if self._active_started is not None:
            elapsed += time.monotonic() - self._active_started
        return elapsed

    def consume(self, *, steps: int = 0, frames: int = 0, branches: int = 0) -> None:
        if self.card["state"] in TERMINAL | {"paused"}:
            raise ScientistError("run is not active")
        deltas = {"steps": steps, "frames": frames, "branches": branches}
        for name, amount in deltas.items():
            if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
                raise ScientistError(f"{name} consumption must be a non-negative integer")
        projected = dict(self.card["usage"])
        for name, amount in deltas.items():
            projected[name] += amount
        projected["wall_seconds"] = self._active_seconds()
        exceeded = [name for name in LIMITS if projected[name] > self.card["budget"][name]]
        if exceeded:
            self.card["state"] = "stopped"
            self.card["active_wall_seconds"] = self._active_seconds()
            self._active_started = None
            self._append("budget_exhausted", "stopped", {"exceeded": exceeded, "attempted": deltas, "usage": self.card["usage"]})
            self._write_card()
            raise ScientistError(f"budget exhausted: {', '.join(exceeded)}")
        self.card["usage"] = projected
        self._append("budget_consumed", self.card["state"], deltas)

    def transition(self, target: str, payload: Mapping[str, Any] | None = None) -> None:
        current = self.card["state"]
        if current == "paused" and target == "resume":
            target = self.card["paused_from"]
            self.card["paused_from"] = None
            self._active_started = time.monotonic()
            self.card["state"] = target
            self._append("resumed", target, {"from": "paused"})
            return
        if target in {"paused", "stopped", "blocked"}:
            if current in TERMINAL or current == "paused":
                raise ScientistError(f"cannot transition from {current}")
        elif target == "complete":
            if current != "select_next":
                raise ScientistError("only select_next may complete a run")
        else:
            try:
                expected = STAGES[STAGES.index(current) + 1]
            except (ValueError, IndexError) as error:
                raise ScientistError(f"invalid transition from {current}") from error
            if target != expected:
                raise ScientistError(f"transition must follow cycle order: expected {expected}")
        if target == "experiment" and payload and payload.get("execution_requested"):
            self.card["state"] = "blocked"
            self._append("execution_blocked", "blocked", {"reason": "no PG-17 isolated executor is registered"})
            raise ScientistError("no PG-17 isolated executor is registered; real execution is blocked")
        if target == "paused":
            self.card["active_wall_seconds"] = self._active_seconds()
            self._active_started = None
            self.card["paused_from"] = current
        elif target == "stopped":
            self.card["active_wall_seconds"] = self._active_seconds()
            self._active_started = None
        elif target in STAGES and target == "observe" and current == "select_next":
            if self.card["usage"]["cycles"] >= self.card["budget"]["cycles"]:
                target = "complete"
            else:
                self.card["cycle"] += 1
                self.card["usage"]["cycles"] += 1
        self.card["state"] = target
        self._append("transition", target, {"from": current, **dict(payload or {})})

    def resume_after_pause(self) -> None:
        if self.card["state"] != "paused":
            raise ScientistError("run is not paused")
        self.transition("resume")

    def select_question(self, candidates: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
        if self.card["state"] != "question":
            raise ScientistError("questions can only be selected in question state")
        seen = {str(event["payload"].get("normalized")) for event in self.events if event["event_type"] == "question_selected"}
        eligible = []
        for item in candidates:
            text = item.get("question")
            if not isinstance(text, str) or not text.strip() or len(text) > 500:
                raise ScientistError("candidate question must be non-empty text up to 500 chars")
            normalized = " ".join(text.casefold().split())
            if normalized in seen:
                continue
            novelty, feasibility, cost, information = (item.get(k) for k in ("novelty", "feasibility", "estimated_cost", "expected_information_gain_bits"))
            if any(isinstance(v, bool) or not isinstance(v, (float, int)) or not 0 <= v <= 1 for v in (novelty, feasibility)):
                raise ScientistError("novelty and feasibility must be explicit heuristics in [0, 1]")
            if isinstance(cost, bool) or not isinstance(cost, (float, int)) or not math.isfinite(cost) or cost <= 0:
                raise ScientistError("estimated_cost must be finite and positive")
            if information is not None and (isinstance(information, bool) or not isinstance(information, (float, int)) or not math.isfinite(information) or information < 0):
                raise ScientistError("information gain must be non-negative finite or null")
            eligible.append(((information is None, -(information or 0), -feasibility, -novelty, cost, normalized), {**dict(item), "normalized": normalized}))
        selected = min(eligible, key=lambda pair: pair[0])[1] if eligible else None
        self._append("question_selected", self.card["state"], {"selected": selected, "normalized": selected["normalized"] if selected else None, "method": "caller heuristics; not probabilities"})
        return selected

    def record_observation(self, *, evidence_refs: Sequence[str], provenance: str, simulated: bool) -> None:
        if self.card["state"] != "observe":
            raise ScientistError("observation can only be recorded in observe state")
        if simulated != self.card["simulated"]:
            raise ScientistError("observation simulation status must match run card")
        if provenance not in {"visual_observation", "human_annotation", "test_fixture"}:
            raise ScientistError("unsupported observation provenance")
        if any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            raise ScientistError("evidence refs must be non-empty strings")
        if simulated and provenance != "test_fixture":
            raise ScientistError("synthetic observations require test_fixture provenance")
        if not simulated and (provenance == "test_fixture" or not evidence_refs):
            raise ScientistError("real observations require non-fixture evidence refs")
        self._append("observation_recorded", "observe", {"evidence_refs": list(evidence_refs), "provenance": provenance, "evidence_status": "synthetic" if simulated else "observed"})

    def publish_report(self) -> Path:
        if self.card["state"] != "publish":
            raise ScientistError("report may only be published in publish state")
        lines = [f"# Scientist run {self.card['run_id']}", "", f"- Mode: {self.card['mode']}", f"- Simulated: {str(self.card['simulated']).lower()}", f"- Current state: {self.card['state']}", f"- Events: {len(self.events)}", f"- Journal head: `{self.card['last_hash']}`", "", "## Event diary", ""]
        lines.extend(f"- {event['sequence']} `{event['event_type']}` / `{event['state']}` — `{event['event_hash']}`" for event in self.events)
        content = "\n".join(lines) + "\n"
        path = self.directory / "research-report.md"
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
        self._append("report_published", "publish", {"path": path.name, "sha256": hashlib.sha256(content.encode()).hexdigest()})
        return path
