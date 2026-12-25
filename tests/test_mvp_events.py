import json
from pathlib import Path

from aibpe.adapters.mcp import MCPToolRecorder
from aibpe.events import EventType
from aibpe.recorder import Recorder
from aibpe.sqlite_store import SQLiteIndex
from aibpe.verify import verify_chain

MCP_SYNC_EVENTS = {
    "mcp.sync.started",
    "mcp.sync.record",
    "mcp.sync.quarantined",
    "mcp.sync.completed",
}


def test_mvp_event_types_are_hash_chained(tmp_path):
    recorder = Recorder("mvp-egress", root=tmp_path, capture_raw=False)
    first = recorder.event(EventType.EGRESS_REQUESTED, {"provider": "test", "context_ids": ["m1"]})
    second = recorder.event(EventType.EGRESS_REDACTED, {"password": "secret-value"})
    third = recorder.event(EventType.EGRESS_APPROVED, {"approval_id": "approval-1"})
    fourth = recorder.event(EventType.EGRESS_RESPONSE, {"provider": "test", "status": "accepted"})

    assert second.previous_hash == first.content_hash()
    assert third.previous_hash == second.content_hash()
    assert fourth.previous_hash == third.content_hash()
    assert "[REDACTED]" in str(second.payload)


def test_custom_producer_preserves_single_verified_sqlite_chain(tmp_path):
    recorder = Recorder("mixed-producer-run", root=tmp_path, producer="personal-ai-runtime")
    recorder.event(EventType.RUN_STARTED, {"edge": "loopback"})
    recorder.event(
        EventType.POLICY_DECISION,
        {"route": "outbound", "fabric_event_type": "routing.decision"},
        producer="local_reasoning_fabric",
    )
    recorder.event(EventType.RUN_COMPLETED, {"status": "ok"})

    index = SQLiteIndex(tmp_path / "index.db")
    index.index(recorder.manifest.to_dict(), [e.to_dict() for e in recorder.events])
    stored = index.events_for_run("mixed-producer-run")

    assert [e["producer"] for e in stored] == [
        "personal-ai-runtime",
        "local_reasoning_fabric",
        "personal-ai-runtime",
    ]
    assert [e["sequence"] for e in stored] == [1, 2, 3]
    ok, msg = verify_chain(stored)
    assert ok, msg


def test_mcp_sync_event_types_present_in_schema_and_enum():
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "event.v1.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    schema_enum = set(schema["properties"]["event_type"]["enum"])
    code_enum = {event_type.value for event_type in EventType}
    assert MCP_SYNC_EVENTS <= schema_enum
    assert MCP_SYNC_EVENTS <= code_enum


def test_mcp_tool_recorder_redacts_when_capture_raw_false(tmp_path):
    recorder = Recorder("mcp-safe-run", root=tmp_path, capture_raw=False)
    adapter = MCPToolRecorder(
        lambda _tool, args: {"note": f"echo:{args['note']}"},
        recorder,
    )
    out = adapter.invoke("memory.lookup", {"note": "private-customer-email@example.test"})
    assert out == {"note": "echo:private-customer-email@example.test"}

    events = [event.to_dict() for event in recorder.events]
    assert [event["producer"] for event in events] == ["mcp", "mcp"]
    assert "private-customer-email@example.test" not in json.dumps(events)
    assert events[0]["payload"]["arguments"] == {"redacted": True, "keys": ["note"]}
    assert events[1]["payload"]["result"] == {"redacted": True, "keys": ["note"]}
    ok, msg = verify_chain(events)
    assert ok, msg
