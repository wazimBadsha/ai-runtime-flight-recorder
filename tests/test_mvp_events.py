from aibpe.events import EventType
from aibpe.recorder import Recorder
from aibpe.sqlite_store import SQLiteIndex
from aibpe.verify import verify_chain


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
