import test from "node:test";
import assert from "node:assert/strict";
import { contentHash } from "../site/api/aibpe-hash.mjs";

test("content hash is stable across object key order", () => {
  const left = {
    run_id: "r1", sequence: 1, event_type: "run.started",
    payload: { b: 2, a: 1 }, producer: "aibpe",
    schema_version: "aibpe.event.v1", previous_hash: null,
  };
  const right = {
    previous_hash: null, schema_version: "aibpe.event.v1",
    producer: "aibpe", payload: { a: 1, b: 2 },
    event_type: "run.started", sequence: 1, run_id: "r1",
  };
  assert.equal(contentHash(left), contentHash(right));
});

test("content hash changes when event payload changes", () => {
  const event = {
    run_id: "r1", sequence: 1, event_type: "run.started",
    payload: { order: "synthetic-1" }, producer: "aibpe",
    schema_version: "aibpe.event.v1", previous_hash: null,
  };
  const original = contentHash(event);
  const modified = contentHash({ ...event, payload: { order: "synthetic-2" } });
  assert.notEqual(original, modified);
  assert.match(original, /^[a-f0-9]{64}$/);
});

test("previous hash participates in the next event hash", () => {
  const event = {
    run_id: "r1", sequence: 2, event_type: "run.completed",
    payload: { status: "ok" }, producer: "aibpe",
    schema_version: "aibpe.event.v1", previous_hash: "a".repeat(64),
  };
  assert.notEqual(contentHash(event), contentHash({ ...event, previous_hash: "b".repeat(64) }));
});
