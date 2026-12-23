# Agentic workflow evidence audit

## Scope and revision

This audit reviews AIBPE's `main` implementation and the `feat/governed-refund-workflow-evidence` change set against the six engineering controls described in the portfolio article. It is a source and CI review, not a production security certification.

## Capability matrix

| Article control | Evidence in AIBPE / reference demo | Assessment | Remaining boundary |
|---|---|---|---|
| Agent identity and least privilege | AIBPE manifests and policy boundary events can record declared policy context. The sample policy authorizes a synthetic refund action. | Evidence capture + bounded sample policy | No identity provider, credential issuance, user/agent authentication, or general tool-scope enforcement. |
| Exact human approval | Sample approval is bound to the proposal hash, approver label and expiry; tests reject mismatched and expired approvals. | Demonstrated in synthetic application code | Approver identity is a test fixture, not authenticated human identity or a production approval workflow. |
| Execution observability | Recorder, event envelope, runtime boundaries, OpenAI-compatible and MCP-style adapters, local JSONL store. | Implemented as local reference instrumentation | Not a durable distributed collector; integrations and coverage depend on callers instrumenting boundaries. |
| Decision provenance | Manifests, artifacts, fingerprints, provenance graph, interventions and trajectory comparisons. | Core capability implemented | Provenance is only as complete and accurate as supplied evidence; no guarantee that every external decision is captured. |
| Independent evaluation | Unit tests, deterministic demos, intervention and trajectory comparison; new tests cover tampering, exact-action approval, expiry and idempotency. | Improved reference-level coverage | Not a comprehensive adversarial evaluation suite, third-party assessment or validation against real payment systems. |
| Recovery and cost | Sample provider demonstrates idempotent replay; tool errors can be recorded. | Partial, synthetic demonstration | No generic retry budget, circuit breaker, kill switch, durable queue, payment-provider reconciliation or cost-budget enforcement in AIBPE core. |

## Changes in the governed-workflow branch

- Recompute each event content hash during chain verification, rather than checking only hash-link shape.
- Reject empty chains and add tamper-detection regression tests.
- Make CLI inspection and verification read the same nested event layout written by `Recorder.save()`, with fallback support for `LocalStore` JSONL files.
- Add a deterministic synthetic refund example with exact-action approval, approval expiry, deterministic policy limits and an idempotent fake provider.
- Add automated tests for those boundaries and CI steps to run the example and verify its recorded evidence.
- Replace placeholder hashes in the public showcase fixtures with canonical SHA-256 event hashes and add Node.js tests for key-order stability, payload tampering and previous-hash sensitivity.

## Verified repository facts and caveats

- AIBPE is a vendor-neutral runtime for capturing structured AI runtime evidence and analyzing behavioral changes.
- v0.2 includes event envelopes, hash chaining, manifests, local JSONL storage, content-addressed artifacts, fingerprints, structural diffs, interventions, trajectory comparison, boundary capture, OpenAI-compatible and MCP-style adapters, SQLite indexing and an optional explorer.
- The CI workflow runs unit tests and deterministic examples. It also runs the governed refund example, verifies its generated evidence with the CLI, and tests canonical hashing in the public showcase fixture code. Record the final Actions result for the PR head before making a merge-level CI claim.
- Hash chaining and content-hash verification provide tamper evidence, not cryptographic authenticity. Signed manifests are still required when evidence crosses trust boundaries.
- The sample refund proposal is generated deterministically. No live model, human identity provider, payment processor, customer data or external side effect is involved.
- The public Vercel showcase is backed by two fixed synthetic fixture runs. It is not a live connection to the local recorder, a dynamic collector or a customer deployment.

## Demonstration boundary

The refund example is an application-level reference workflow. It illustrates separation of proposal, policy authorization, approval and execution. The policy and approval checks are enforced by the sample application code; AIBPE records evidence and is not the authorization authority.

The approval actor is synthetic. It does not prove the identity of a real approver. The fake payment provider is in-memory and idempotent only within the demo process. This example must not be represented as a deployed payment product or production-ready commerce control plane.

## Production gaps

AIBPE's own production guidance identifies authentication, encryption, retention/deletion, distributed durability, multi-tenancy and trust-boundary signing as additional work. The recorder currently defaults to raw payload capture unless configured otherwise; deployments must explicitly select redaction and data minimization settings. The optional explorer/API must not be exposed to untrusted users without authentication and tenant isolation.

Public demo data must remain synthetic and read-only.
