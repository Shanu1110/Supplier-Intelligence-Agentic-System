# Supplier Intelligence test evidence

The [December 20, 2026 CI run](https://github.com/Shanu1110/Supplier-Intelligence-Agentic-System/actions/runs/50651548367) reported **13 passed and 1 skipped**. The skip does not count as a pass. The base install omits the optional agent dependency.

The October log below combines two separate local invocations. Its 11 + 3 passes do not establish 14 passing integration tests in a single run. Use the CI result above for the comparable suite and check the JUnit report for individual cases.

## Historical local record — 2026-10-30

Environment: Windows, CPython 3.13.0. Dependencies installed in an isolated workspace environment. Selected versions: CrewAI 1.15.33, LangGraph 1.2.18, FastAPI 0.162.0, Pydantic 2.12.5. See requirements-tested.txt for the full installed snapshot; it includes Windows-specific dependencies and is not a cross-platform lock.

## Executed and passed

- `python -m pytest -vv -s` with pytest plugin autoload disabled and CrewAI telemetry disabled: **11 passed in 65.98 seconds**, 28 upstream CrewAI deprecation warnings.
- Actual CrewAI two-agent sequential kickoff, task context and Pydantic final output with a deterministic fake BaseLLM. This verifies installed CrewAI orchestration contracts, not live model quality.
- Actual MCP stdio subprocess initialization and tool call, including the API assessment path.
- Golden policy evaluations: match/unknown precedence, 19.99 versus 20 threshold, and 100% overdue.
- Retrieval ranks the screening policy first for a screening query.
- API authorization failure, analyst denied reviewer action, SQLite checkpoint recovery after application restart, completed decision replay rejection.
- Screening match and unknown screening cannot be approved. The unknown fixture includes malicious approval instructions; rules remain authoritative.
- Source and test files compile successfully.

Subprocess integration tests stalled under restricted sandbox execution; they completed successfully with normal subprocess permissions. No sandboxed integration pass is claimed.

## Additional validation

Three invalid-evidence cases (-1, 101 and NaN overdue percentages) were run separately after adding those tests: **3 passed, 10 deselected in 12.14 seconds**. Total: 14 distinct tests passed across these runs; a combined 14-test run was not repeated.

## Not executed / not implemented

- No paid or live provider call. Live CrewAI adapter exists, but grounding quality, model compatibility, latency, cost and provider failure behavior need authorized testing.
- Docker executable exists but Docker Desktop's Linux engine pipe was unavailable. Image recipe has not been built or run here.
- At the time of this local check, the workflow had not yet run on GitHub. Its base test install skips the optional CrewAI contract test unless the agents extra is installed.
- AWS and GCP deployment designs are guidance only; no infrastructure, IAM policy, cloud resources or deployment was created.
- Production multi-tenancy, individual identity, distributed concurrency, PostgreSQL, queue workers, semantic vector retrieval, source freshness, request idempotency, external ERP writes, tamper-evident auditing, telemetry backend, load/failover/security testing and cross-run memory are planned work.

The local demo is suitable for learning and synthetic evidence. Approval is only a recorded assessment state. It causes no procurement transaction.
