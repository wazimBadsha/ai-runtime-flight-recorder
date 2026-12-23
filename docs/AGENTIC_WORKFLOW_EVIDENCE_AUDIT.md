# Agentic workflow evidence audit

## Scope and revision

This audit reviews the public AIBPE repository at the `feat/two-track-cloud-showcase` revision, commit `5715b98e42e6253d7c0b78f1ca8b8e2bb4838539`, against the six engineering controls described in the portfolio article. It is a source and CI review, not a production security certification.

## Capability matrix

| Article control | Evidence in AIBPE | Assessment | Remaining boundary |
|---|---|---|---|
| Agent identity and least privilege | Run manifests and policy boundary events can record declared policy context; see `src/aibpe/boundaries.py` and `src/aibpe/models.py`. | Evidence capture only | No identity provider, credential issuance, scope enforcement or per-action authorization engine. |
| Exact human approval | Policy decisions can be recorded as events. | Evidence capture only | No approval lifecycle, approver identity verification, expiry, or binding approval to an immutable action. |
| Execution observability | Recorder, event envelope, runtime boundaries, OpenAI-compatible and MCP-style adapters, local JSONL store. | Implemented as local reference instrumentation | Not a durable distributed collector; integrations and coverage depend on callers instrumenting boundaries. |
| Decision provenance | Manifests, artifacts, fingerprints, provenance graph and intervention comparisons. | Core capability implemented | Provenance is only as complete and accurate as supplied evidence; no guarantee that every external decision is captured. |
| Independent evaluation | Unit tests, deterministic demos, intervention and trajectory comparison. | Partial | Current CI tests core library behavior; no dedicated security/adversarial evaluation suite for a real refund workflow. |
| Recovery and cost | Tool errors can be recorded; replay and local evidence are available. | Partial | No generic retry budget, circuit breaker, kill switch, durable queue, payment idempotency or cost budget enforcement in AIBPE core. |

## Verified repository facts

- AIBPE describes itself as a vendor-neutral runtime for capturing structured AI runtime evidence and analyzing behavioral changes.
- v0.2 includes immutable event envelopes, hash chaining, manifests, local JSONL storage, content-addressed artifacts, fingerprints, structural diffs, interventions, trajectory comparison, boundary capture, OpenAI-compatible and MCP-style adapters, SQLite indexing and an optional explorer.
- The CI workflow runs Python unit tests and the intervention/full-demo scripts.
- The latest observed CI run for the reviewed feature branch completed successfully on 2026-09-23. This is historical CI evidence, not a fresh run performed by this audit.
- The threat model explicitly states that hash chaining is integrity evidence, not cryptographic authenticity. Production guidance lists encryption, tenant isolation, retention, authenticated APIs and signed manifests as deployment requirements.

## Audit finding requiring repair

The existing `verify_chain` implementation checked previous-hash links and the shape of stored hashes, but did not recompute each event's content hash from its payload. A payload could therefore be modified while retaining the old content hash and still pass the verifier, provided the previous-hash links were unchanged. The verifier and regression tests must be updated before describing chain verification as detecting payload tampering.

## Demonstration boundary

A governed refund example in this repository is a synthetic reference workflow, not a payment integration or production refund service. Policy authorization and human approval must be enforced by the application layer. AIBPE records the evidence; it is not the authorization authority.

## Non-goals and production gaps

This audit does not claim production readiness. AIBPE's own production guidance identifies authentication, encryption, retention/deletion, distributed durability, multi-tenancy and trust-boundary signing as additional work. Public demo data must remain synthetic and read-only.
