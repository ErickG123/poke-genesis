import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { createLogEnvelope, StructuredLogger } from "../apps/desktop/src/app/core/logging/structured-logger.ts";

const eventSchema = JSON.parse(readFileSync(new URL("../packages/contracts/schemas/v1/event-envelope.schema.json", import.meta.url)));

test("Angular TypeScript adapter emits EventEnvelope v1 and redacts private data", () => {
  const entry = createLogEnvelope({
    source: "desktop-ui",
    logger: "SessionPanel",
    severity: "warning",
    message: "Could not open C:\\Users\\someone\\save.state",
    run_id: "run-test001",
    correlation_id: "corr-test001",
    error: { type: "Error", message: "private path C:\\Users\\someone\\save.state" },
  }, {
    now: () => "2026-12-12T12:00:00.000Z",
    eventId: () => "fixture-event-001",
  });

  assert.equal(entry.event_id, "event-log-fixture-event-001");
  assert.equal(entry.event_type, "application_log");
  assert.equal(entry.schema_version, "1.0.0");
  assert.equal(entry.run_id, "run-test001");
  assert.equal(entry.correlation_id, "corr-test001");
  assert.ok(Object.keys(entry).every((key) => key in eventSchema.properties));
  assert.ok(eventSchema.required.every((key) => key in entry));
  assert.deepEqual(entry.payload, {
    message: "[REDACTED_PATH]",
    error: { type: "Error", message: "[REDACTED_PATH]" },
  });
  assert.equal(JSON.stringify(entry).includes("someone"), false);
});

test("StructuredLogger sends one JSON line to injected local sink", () => {
  const lines = [];
  const logger = new StructuredLogger("desktop-ui", "SessionPanel", (line) => lines.push(line));
  logger.write("info", "session ready", { run_id: "run-test001" });
  assert.equal(lines.length, 1);
  const parsed = JSON.parse(lines[0]);
  assert.equal(parsed.source, "desktop-ui");
  assert.equal(parsed.payload.message, "session ready");
});
