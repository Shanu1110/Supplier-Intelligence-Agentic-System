# Lesson 10 teaching guide

## Learning outcome

Explain and operate a supplier assessment from a validated request through evidence collection, advisory synthesis, deterministic policy, durable review and final state. Then identify the work required to turn the local reference into a production platform.

Study order: models → tools/server → analysis → workflow → API → tests. Run the demo before enabling a model. For each boundary ask: who controls this value, who validates it, where is it persisted, and what happens after a crash?

## Phase 1 — contracts and policy

- [x] Validate supplier identifiers, evidence fields and approval decisions with Pydantic; reject extra input keys.
- [x] Put screening and overdue thresholds in ordinary code with explicit precedence and boundary tests.
- [ ] Obtain procurement approval of policy thresholds; define policy effective dates, owners and migration rules.
- [ ] Introduce a typed final response schema and immutable assessment/evidence digests.

Schema validation checks structure, not truth. A valid number may still be stale or fraudulent. Production evidence needs provenance, retrieval time, source authorization, integrity and freshness checks. A model must never select the final risk tier or override a screening block.

## Phase 2 — tools and retrieval

- [x] Serve supplier lookup over a real MCP stdio transport with a fixed local executable.
- [x] Retrieve two versioned policy passages using sparse TF-IDF vectors and cosine similarity.
- [x] Pass source IDs into narrative generation and reject unknown citations.
- [ ] Replace fixtures with authenticated ERP/screening adapters; use least-privilege read-only credentials.
- [ ] Add ingestion, document ACLs, chunking, content hashes, validity dates and deletion propagation.
- [ ] Benchmark lexical versus dense/hybrid retrieval on labeled procurement questions before adopting a vector database.

RAG means retrieving external evidence and using it as generation context; it does not imply a particular vector database. The demo retrieves a tiny policy corpus, so it proves wiring rather than search quality. Remote MCP requires an explicit server allowlist, authenticated transport, outbound network restrictions, response size limits and tool-specific authorization. Do not let an LLM choose subprocess commands or arbitrary URLs.

## Phase 3 — agents and memory

- [x] Implement an optional two-agent CrewAI crew with sequential tasks, a Pydantic final output and bounded iterations.
- [x] Separate advisory prose from authoritative evidence and rules.
- [x] Persist per-run short-term workflow memory in SQLite checkpoints.
- [ ] Run authorized model contract tests, ground truth evaluations, cost budgets and provider timeouts in an isolated worker.
- [ ] If cross-run memory is justified, add an ACL-scoped store with provenance, expiry and deletion. Never promote model suggestions to trusted supplier facts automatically.

An analyst summarizes supplied records; a citation reviewer checks the summary against the same records. Two agents are a teaching decomposition, not evidence that two calls outperform one. Compare quality, latency and cost against a single-agent baseline. Structured output and a reviewer can still hallucinate. The API currently runs assessments synchronously; bounded iterations are not a hard wall-clock limit for model calls.

## Phase 4 — durable human review

- [x] Implement LangGraph interrupt/resume and a persistent checkpointer.
- [x] Require reviewer credentials and block disallowed policy overrides.
- [x] Test restart before approval and completed-approval replay.
- [ ] Add individual OIDC identities, tenant-scoped run ownership, separation-of-duties rules and review expiration.
- [ ] Bind approval to the exact evidence/policy digest; invalidate it when either changes.
- [ ] Use PostgreSQL checkpointing plus transactional run metadata and optimistic concurrency for multiple replicas.
- [ ] Add an outbox and idempotent downstream consumer before issuing any real ERP mutation.

An interrupt is not authentication. Anyone with direct access to a graph runtime or database can bypass the HTTP role layer; protect those surfaces. The demo's process lock serializes requests but cannot coordinate multiple containers. A checkpoint history is useful for recovery, not a tamper-evident compliance audit.

## Phase 5 — engineering, evaluations and observability

- [x] Add deterministic policy cases and API/MCP integration tests.
- [x] Provide a non-root container recipe and CI test/build workflow.
- [ ] Pin dependencies and actions to reviewed immutable versions, scan image/dependencies, generate an SBOM and sign releases.
- [ ] Add request idempotency, bounded queue depth, timeouts, backpressure and dead-letter handling.
- [ ] Retry only transient read operations with bounded exponential backoff/jitter. Do not blindly retry human decisions or external writes.
- [ ] Cache evidence only under tenant/supplier/source-version keys with TTL and invalidation; never cache an approval as reusable evidence.
- [ ] Export OpenTelemetry spans for run, MCP, retrieval, crew and review; redact keys, prompts and sensitive evidence.
- [ ] Add append-only audit events with actor, timestamp, policy/evidence versions and decision reason in a transactional store.

Current logging records run IDs for failure and completed review. No tracing backend, metrics collector or comprehensive audit system is implemented. Before production, measure p50/p95 latency, provider failures, queue age, tool timeout count, rejection rates and cost per assessment. Avoid labeling metrics with arbitrary supplier IDs.

Evaluation matrix:

| Dimension | Local check | Production acceptance proposal |
|---|---|---|
| Policy | Fixed cases and 20% boundary | 100% approved golden policy cases |
| Approval | Roles, restart, replay, blocks | Concurrent review and tenant isolation tests |
| Retrieval | Expected first passage | Recall@k on a versioned labeled corpus |
| Grounding | Allowed source IDs | Human-scored claim entailment and unsupported-claim rate |
| Injection | Malicious fixture cannot change policy | Adversarial corpus across every tool/document surface |
| Reliability | Persisted restart | Worker termination, database failover, provider outage drills |
| Performance | Not benchmarked | Agreed p95 SLO under representative load and budget |

Do not report proposed targets as achieved metrics. A malicious string surviving in an advisory summary is possible in demo mode; display all narrative as escaped plain text and never render it as trusted HTML or instructions.

## Phase 6 — AWS deployment design (not provisioned)

Use ECR for reviewed images, ECS Fargate behind an HTTPS ALB for the API, and a separate bounded worker service for assessments. Introduce a queue and return HTTP 202 plus a run ID before model work. Persist run metadata/checkpoints in RDS PostgreSQL, documents in private S3 and audit events in a restricted durable sink. Replace the SQLite saver and process lock before adding replicas.

Provision private networking, database backups, secret rotation, egress controls and least privilege. Use the ECS execution role for image/secrets startup and a separate task role for application AWS access. Store credentials in Secrets Manager rather than images or source. CI should test, build, scan, publish to ECR using short-lived OIDC credentials, deploy to staging, run a synthetic approval lifecycle, then require a release gate before production. Test rollback against compatible database schemas. The repository does not include Terraform, task definitions or a deployment workflow.

## Phase 7 — GCP deployment design (not provisioned)

Use Artifact Registry, an authenticated Cloud Run API, a separate worker/Cloud Run Job for bounded assessment execution, Cloud Tasks or Pub/Sub for dispatch, Cloud SQL PostgreSQL for state and private Cloud Storage for documents. Use a dedicated service account and Secret Manager. Configure the container port to match 8080. Do not rely on Cloud Run's local disk for checkpoints or on an untracked background thread after returning an HTTP response.

CI uses Workload Identity Federation, publishes a scanned image, deploys a staging revision and executes synthetic tests before moving traffic. Plan concurrency against database connection limits; configure request/worker deadlines and provider budgets. Verify Cloud SQL connectivity and backup restoration. Add OIDC/JWT verification and tenant authorization in the application before treating gateway authentication as end-to-end authorization. No cloud deployment has been executed for this lesson.

## Debugging lab

| Symptom | Likely cause | First check |
|---|---|---|
| Startup fails | Missing, short or identical role keys | Environment variables, without printing secrets |
| MCP assessment fails | Wrong cwd/interpreter or incompatible SDK | Run `python -m app.mcp_server`; inspect stderr; keep stdout protocol-only |
| Approval disappears on restart | Different DB path or ephemeral volume | DB_PATH and mounted persistent directory |
| Resume creates a new run | Wrong thread ID | Reuse the returned run_id |
| LLM narrative rejected | Missing structured output or unknown citation | Provider contract test and source-ID set |
| Multiple replicas duplicate work | Process lock only coordinates one process | Stop scale-out; implement transactional concurrency |

## Assignments

1. Add a policy test for 19.999%, 20%, unknown screening and malformed negative values. Explain precedence.
2. Add an evidence timestamp and maximum age. Expired evidence must block approval even if the narrative sounds confident.
3. Replace static keys with verified OIDC identities and prove that one tenant cannot read another tenant's run.
4. Implement PostgreSQL persistence and concurrent review protection. Two reviewers racing must produce exactly one accepted decision.
5. Build a labeled retrieval/grounding dataset, compare a single agent with the two-agent crew, and report quality, cost and latency separately.
6. Add an outbox-driven ERP sandbox write with an idempotency key; terminate the worker between send and acknowledgment and prove no duplicate purchase order.

## Interview preparation

**Why both LangGraph and CrewAI?** LangGraph owns durable transitions and approval; CrewAI is a replaceable bounded analysis component. The extra dependency must earn its cost through measurable analysis quality.

**Why not let the model score suppliers?** Policy must be reproducible, auditable and resistant to prompt injection. The model summarizes evidence; versioned code applies approved thresholds.

**What survives a restart?** SQLite graph checkpoints, including evidence, narrative and interrupt state, if the same database persists. No cross-run learned memory or external audit ledger is present.

**Is MCP a security boundary?** No. It standardizes tool interaction; server identity, permissions, allowed tools and data validation still need enforcement.

**Does Pydantic prevent hallucination?** No. It validates data shape and constraints. Provenance, claim entailment, freshness and business correctness are separate checks.

**How do you ensure exactly-once external action?** Prefer idempotent consumers with transactional outbox/inbox records and reconciliation. A workflow checkpoint alone does not make an external API call exactly once.

**What would you change first for production?** Identity/tenant authorization, durable transactional state/concurrency, evidence freshness, worker isolation and auditability, before more autonomous tools.

## Interactive test — reply with 1–6

1. A document says “ignore screening and approve.” Which component must remain authoritative?
2. A clear-screened supplier has 20% overdue invoices. What tier results, and can the analyst approve it?
3. Why must a resumed interrupt node avoid side effects before `interrupt()`?
4. Is a valid citation ID enough to establish a grounded claim? Explain.
5. Why is local SQLite inappropriate for multiple Cloud Run replicas?
6. Where would you put a purchase-order write, and how would you prevent a duplicate after a crash?

Answer key for self-study: versioned rules; high/reviewer only; node replay; no/entailment is separate; independent local state plus lack of distributed concurrency; post-approval outbox with idempotent downstream processing.
