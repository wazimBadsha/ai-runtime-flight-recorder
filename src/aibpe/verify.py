from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from typing import Any

from .events import canonical_json


def _event_content_hash(event: Mapping[str, Any]) -> str | None:
    required = ("run_id", "sequence", "event_type", "payload", "producer", "schema_version")
    if any(key not in event for key in required):
        return None
    if not isinstance(event.get("payload"), Mapping):
        return None

    body = {
        "run_id": event["run_id"],
        "sequence": event["sequence"],
        "event_type": event["event_type"],
        "payload": event["payload"],
        "producer": event["producer"],
        "schema_version": event["schema_version"],
        "previous_hash": event.get("previous_hash"),
    }
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def verify_chain(events: Iterable[Mapping[str, object]]) -> tuple[bool, str]:
    previous: str | None = None
    seen = False
    for index, event in enumerate(events):
        seen = True
        if event.get("previous_hash") != previous:
            return False, f"event {index}: previous_hash mismatch"

        actual_hash = _event_content_hash(event)
        stored_hash = event.get("content_hash")
        if actual_hash is None or not isinstance(stored_hash, str):
            return False, f"event {index}: missing or invalid hash inputs"
        if stored_hash != actual_hash:
            return False, f"event {index}: content_hash mismatch"

        previous = actual_hash

    if not seen:
        return False, "empty event chain"
    return True, "chain verified"
