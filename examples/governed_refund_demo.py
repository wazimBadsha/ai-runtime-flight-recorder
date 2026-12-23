"""Synthetic refund workflow demonstrating policy/approval/execution boundaries.

This is an offline reference demo. It never calls a real payment provider.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from aibpe.boundaries import RuntimeBoundary
from aibpe.events import EventType, canonical_json
from aibpe.recorder import Recorder


@dataclass(frozen=True)
class RefundProposal:
    order_id: str
    amount_minor: int
    currency: str
    reason: str
    risk_tier: str = "standard"

    def action_hash(self) -> str:
        return hashlib.sha256(canonical_json(asdict(self)).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Approval:
    action_hash: str
    approved_by: str
    expires_at: datetime


@dataclass(frozen=True)
class ExecutionGrant:
    action_hash: str
    authorized_by: str


class ApprovalRequired(PermissionError):
    pass


class RefundPolicy:
    policy_id = "refund-policy-v1"
    auto_approval_limit_minor = 5_000
    maximum_refund_minor = 20_000

    def authorize(
        self,
        proposal: RefundProposal,
        approval: Approval | None = None,
        *,
        now: datetime | None = None,
    ) -> ExecutionGrant:
        if proposal.amount_minor <= 0 or proposal.amount_minor > self.maximum_refund_minor:
            raise PermissionError("refund amount is outside configured policy limits")
        if proposal.risk_tier not in {"standard", "elevated"}:
            raise PermissionError("unsupported risk tier")

        action_hash = proposal.action_hash()
        requires_human = (
            proposal.amount_minor > self.auto_approval_limit_minor
            or proposal.risk_tier == "elevated"
        )
        if not requires_human:
            return ExecutionGrant(action_hash, f"policy:{self.policy_id}")

        if approval is None:
            raise ApprovalRequired("human approval required for this exact refund action")
        current_time = now or datetime.now(timezone.utc)
        if approval.action_hash != action_hash:
            raise PermissionError("approval does not match the proposed refund action")
        if approval.expires_at <= current_time:
            raise PermissionError("approval has expired")
        if not approval.approved_by.strip():
            raise PermissionError("approval identity is required")
        return ExecutionGrant(action_hash, f"human:{approval.approved_by}")


class FakePaymentProvider:
    """In-memory idempotent provider substitute for deterministic tests."""

    def __init__(self) -> None:
        self.operations: dict[str, dict[str, Any]] = {}
        self.call_count = 0

    def refund(self, proposal: RefundProposal, idempotency_key: str) -> dict[str, Any]:
        if idempotency_key in self.operations:
            return self.operations[idempotency_key]
        self.call_count += 1
        result = {
            "status": "refunded",
            "order_id": proposal.order_id,
            "amount_minor": proposal.amount_minor,
            "currency": proposal.currency,
            "provider_reference": f"synthetic-refund-{self.call_count:04d}",
        }
        self.operations[idempotency_key] = result
        return result


class RefundService:
    def __init__(self, provider: FakePaymentProvider, boundary: RuntimeBoundary) -> None:
        self.provider = provider
        self.boundary = boundary

    def execute(
        self,
        proposal: RefundProposal,
        grant: ExecutionGrant,
        idempotency_key: str,
    ) -> dict[str, Any]:
        if grant.action_hash != proposal.action_hash():
            raise PermissionError("execution grant does not match the proposed action")
        if not idempotency_key.strip():
            raise ValueError("idempotency key is required")

        args = {
            "order_id": proposal.order_id,
            "amount_minor": proposal.amount_minor,
            "currency": proposal.currency,
            "idempotency_key": idempotency_key,
            "authorized_by": grant.authorized_by,
        }
        return self.boundary.tool(
            "payments.refund.synthetic",
            args,
            lambda: self.provider.refund(proposal, idempotency_key),
        )


def run_demo(output: Path) -> dict[str, Any]:
    recorder = Recorder(
        "governed-refund-demo",
        output,
        capture_raw=False,
        runtime={"mode": "offline-synthetic", "workflow": "refund"},
    )
    boundary = RuntimeBoundary(recorder)
    policy = RefundPolicy()
    provider = FakePaymentProvider()
    service = RefundService(provider, boundary)

    low_value = RefundProposal("ORDER-SYN-001", 2_500, "USD", "duplicate item")
    recorder.event(EventType.RUN_STARTED, {"workflow": "refund", "scenario": "low-value"})
    recorder.event(EventType.MODEL_FINAL, {
        "proposal": asdict(low_value),
        "note": "synthetic deterministic agent proposal; no live model call",
    })
    boundary.policy("refund.execute", "allow", policy_id=policy.policy_id,
                    reason="within automatic threshold")
    low_grant = policy.authorize(low_value)
    low_result = service.execute(low_value, low_grant, "refund-order-syn-001")
    recorder.event(EventType.RUN_COMPLETED, {"status": low_result["status"]})

    high_value = RefundProposal("ORDER-SYN-002", 12_500, "USD", "item not received")
    recorder.event(EventType.RUN_STARTED, {"workflow": "refund", "scenario": "human-approval"})
    recorder.event(EventType.MODEL_FINAL, {"proposal": asdict(high_value)})
    boundary.policy("refund.execute", "require_human", policy_id=policy.policy_id,
                    reason="amount exceeds automatic threshold")
    try:
        policy.authorize(high_value)
    except ApprovalRequired:
        approval_required = True
    else:
        approval_required = False
    approval = Approval(
        high_value.action_hash(),
        "synthetic-approver",
        datetime.now(timezone.utc) + timedelta(minutes=5),
    )
    grant = policy.authorize(high_value, approval)
    boundary.policy("refund.execute", "approved", policy_id=policy.policy_id,
                    reason="exact-action approval validated")
    high_result = service.execute(high_value, grant, "refund-order-syn-002")
    duplicate_result = service.execute(high_value, grant, "refund-order-syn-002")
    recorder.event(EventType.RUN_COMPLETED, {
        "status": high_result["status"],
        "duplicate_reused": duplicate_result == high_result,
    })

    run_dir = recorder.save()
    return {
        "mode": "offline-synthetic",
        "approval_required": approval_required,
        "low_value_result": low_result,
        "approved_result": high_result,
        "duplicate_reused": duplicate_result == high_result,
        "provider_execution_count": provider.call_count,
        "evidence_directory": str(run_dir),
        "event_count": len(recorder.events),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".aibpe"))
    args = parser.parse_args()
    print(json.dumps(run_demo(args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
