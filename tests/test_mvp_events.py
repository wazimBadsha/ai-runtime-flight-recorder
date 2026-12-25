from aibpe.events import EventType
from aibpe.recorder import Recorder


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
