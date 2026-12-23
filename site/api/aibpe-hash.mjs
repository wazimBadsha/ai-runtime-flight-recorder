import { createHash } from "node:crypto";

export function canonicalJSON(value) {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return "[" + value.map(canonicalJSON).join(",") + "]";
  }
  const keys = Object.keys(value).sort();
  return "{" + keys.map((key) => JSON.stringify(key) + ":" + canonicalJSON(value[key])).join(",") + "}";
}

export function contentHash(event) {
  const body = {
    run_id: event.run_id,
    sequence: event.sequence,
    event_type: event.event_type,
    payload: event.payload,
    producer: event.producer,
    schema_version: event.schema_version,
    previous_hash: event.previous_hash ?? null,
  };
  return createHash("sha256").update(canonicalJSON(body), "utf8").digest("hex");
}
