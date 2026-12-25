import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aibpe.boundaries import RuntimeBoundary
from aibpe.recorder import Recorder
from examples.governed_refund_demo import (
    Approval,
    ApprovalRequired,
    FakePaymentProvider,
    RefundPolicy,
    RefundProposal,
    RefundService,
)


class GovernedRefundDemoTests(unittest.TestCase):
    def setUp(self):
        self.policy = RefundPolicy()
        self.proposal = RefundProposal("ORDER-SYN-TEST", 12_500, "USD", "synthetic test")
        self.now = datetime.now(UTC)

    def test_high_value_requires_human_approval(self):
        with self.assertRaises(ApprovalRequired):
            self.policy.authorize(self.proposal, now=self.now)

    def test_approval_is_bound_to_exact_action(self):
        approval = Approval(
            "different-action",
            "synthetic-approver",
            self.now + timedelta(minutes=5),
        )
        with self.assertRaises(PermissionError):
            self.policy.authorize(self.proposal, approval, now=self.now)

    def test_expired_approval_is_rejected(self):
        approval = Approval(
            self.proposal.action_hash(),
            "synthetic-approver",
            self.now - timedelta(seconds=1),
        )
        with self.assertRaises(PermissionError):
            self.policy.authorize(self.proposal, approval, now=self.now)

    def test_idempotent_execution_calls_provider_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder = Recorder("test", Path(tmp), capture_raw=False)
            provider = FakePaymentProvider()
            service = RefundService(provider, RuntimeBoundary(recorder))
            approval = Approval(
                self.proposal.action_hash(),
                "synthetic-approver",
                self.now + timedelta(minutes=5),
            )
            grant = self.policy.authorize(self.proposal, approval, now=self.now)
            first = service.execute(self.proposal, grant, "same-key")
            second = service.execute(self.proposal, grant, "same-key")
            self.assertEqual(first, second)
            self.assertEqual(provider.call_count, 1)

    def test_execution_grant_cannot_be_reused_for_changed_action(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder = Recorder("test", Path(tmp), capture_raw=False)
            service = RefundService(FakePaymentProvider(), RuntimeBoundary(recorder))
            low = RefundProposal("ORDER-SYN-LOW", 1_000, "USD", "synthetic")
            grant = self.policy.authorize(low)
            changed = RefundProposal("ORDER-SYN-LOW", 1_500, "USD", "synthetic")
            with self.assertRaises(PermissionError):
                service.execute(changed, grant, "different-key")


if __name__ == "__main__":
    unittest.main()
