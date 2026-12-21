# Supplier Intelligence

Review synthetic supplier records against policy. The analyst gathers evidence, deterministic rules restrict decisions and a separate reviewer approves or rejects the case.

**[Interactive walkthrough](https://shanu1110.github.io/Portfolio-Shanu/demos/#supplier)** · [Engineering decisions](#engineering-decisions) · [Test evidence](#test-evidence) · [![CI](https://github.com/Shanu1110/Supplier-Intelligence-Agentic-System/actions/workflows/ci.yml/badge.svg)](https://github.com/Shanu1110/Supplier-Intelligence-Agentic-System/actions/workflows/ci.yml)

[![Supplier Intelligence portfolio walkthrough](https://raw.githubusercontent.com/Shanu1110/Shanu1110/565ebdc1edb3c3e1246a00e0241858684d1cdcb6/previews/supplier.png)](https://shanu1110.github.io/Portfolio-Shanu/demos/#supplier)

## Engineering decisions

- **Rules own the decision.** The narrative can explain evidence but cannot clear a screening block. This makes policy changes explicit and requires maintaining versioned rules.
- **Checkpoints preserve review state.** Restart the local API between assessment and approval to exercise recovery. SQLite is convenient for a single host. Distributed deployment needs a shared persistence strategy.
- **Optional CrewAI analysis** adds a second review of the narrative at the cost of provider latency. The default demo runs without a paid model.


## Test evidence

[GitHub Actions run](https://github.com/Shanu1110/Supplier-Intelligence-Agentic-System/actions/runs/50651548367) · **13 tests passed** · 1 skipped · 82% statement coverage of `app`. The run includes a downloadable JUnit report. Coverage applies only to the named code.

The [October local record](VERIFICATION.md) reports 11 passes in one invocation and three more in a separate filtered run. For the default CI suite, count only the 13 passes above. The optional CrewAI test was skipped.

After [local setup](#start-here), run `python -m pytest -q` inside the environment. CI also builds the container. See the [earlier verification record](VERIFICATION.md) for separate MCP and CrewAI checks and their limits.

## Start here

Use Python 3.11–3.13. From this directory:

```powershell
uv venv
uv pip install -e '.[test]'
$env:ANALYST_KEY = 'replace-with-a-random-analyst-secret-32-plus'
$env:REVIEWER_KEY = 'replace-with-a-different-random-reviewer-secret-32-plus'
.venv\Scripts\python -m uvicorn app.api:app --port 8080
```

Open http://localhost:8080/docs. All business endpoints require the `X-API-Key` header. Never use the example secrets outside a private local demo.

1. As analyst, POST `/runs` with `{"supplier_id":"SUP-001"}`. Copy `run_id`. It returns `pending`.
2. GET `/runs/{run_id}` with either role. Inspect evidence, policy citations, narrative and risk rule.
3. As reviewer, POST `/runs/{run_id}/approval` with `{"decision":"approve","reason":"Reviewed ERP evidence and policy applicability"}`.
4. Repeat that approval: expect 409. Stop and restart the server before step 3 to demonstrate durable checkpoints.
5. Try SUP-002 (screening match) and SUP-003 (unknown screening plus malicious text). Approval must return 409; rejection is allowed.

These are fabricated supplier records, not real screening or financial intelligence. A screening match is a demo review block, not a legal determination. “Approved” records a local workflow decision; it does not place an order or update an ERP.

## Architecture and ownership

```mermaid
flowchart TD
    U[Analyst API key] --> API[FastAPI + Pydantic]
    API --> G[LangGraph workflow]
    G --> M[Fixed read-only MCP subprocess]
    M --> E[Versioned fixture ERP evidence]
    G --> R[TF-IDF policy retrieval]
    R --> C[Demo summary or CrewAI analyst + citation reviewer]
    C --> B[Deterministic risk rules]
    B --> I[Persisted human interrupt]
    H[Separate reviewer API key] --> I
    I --> F[Approved or rejected assessment]
    G <--> S[SQLite checkpoint memory]
```

The diagram shows logical responsibility; the analyze node retrieves policies, computes rules, then creates the narrative. LangGraph owns state, transitions, checkpointing and interrupt/resume. CrewAI owns only bounded interpretation in live mode. This avoids two competing top-level workflow engines. CrewAI Flow would be a reasonable single-framework alternative; this exercise deliberately uses LangGraph to make durable approval state explicit. An interrupt node restarts when resumed, so do not put an email, purchase order, or other external side effect before its `interrupt()` call.

## Repository map

```text
app/models.py       strict input/output contracts
app/tools.py        allowlisted fixtures + actual MCP stdio client
app/mcp_server.py   read-only MCP tool server
app/analysis.py     lexical RAG, rules, optional two-agent CrewAI adapter
app/workflow.py     LangGraph transitions and human pause
app/api.py          role checks, lifecycle, persistence, approval guards
tests/              rule evaluations and transport/API integration tests
Dockerfile          non-root local container
.github/workflows/ci.yml   test and image-build gates
docs/LESSON.md      teaching sequence, deployment design, exercises, interview prep
VERIFICATION.md     actual execution results and limitations
requirements-tested.txt   installed dependency snapshot, when generated
```

## Two execution modes

**Demo (default):** no model or paid API; actual LangGraph, Pydantic, MCP transport and local retrieval. It deterministically copies the evidence text into an advisory narrative. It does not simulate autonomous agent reasoning.

**CrewAI:** install `uv pip install -e '.[test,agents]'`, set `ANALYST_MODE=crewai`, `CREW_MODEL` to an authorized provider/model identifier, and set that provider's credential in your environment. Restart the API. Two sequential CrewAI agents analyze evidence and review citations, with Pydantic structured output. No tools, delegation, code execution or CrewAI memory are enabled for those agents. The workflow, evidence retrieval and risk decisions remain application controlled. The live model path may incur cost and transmit evidence to the selected provider; use synthetic records first. See VERIFICATION.md for exactly what was tested.

TF-IDF is a sparse lexical embedding and supplies a small local RAG baseline. It is not semantic embedding retrieval. Source-ID validation catches invented IDs, but cannot prove a statement is entailed by a cited document. Grounding quality still needs evaluation. CrewAI memory is deliberately disabled: SQLite checkpoints retain per-run state; there is no cross-run learning or long-term agent memory. Distinguish workflow state, a knowledge corpus, and learned memory in interviews.

## Rules and trust boundaries

Priority: screening match → blocked; screening unknown → investigate; clear screening with overdue >=20% → high; otherwise low. Every tier waits for human review. Blocked/investigate cannot be approved, even by reviewer. These illustrative thresholds are versioned teaching policy, not a validated procurement model. Missing/invalid fields fail Pydantic validation rather than silently becoming zero.

MCP supplies data, not authority. The executable, module, tool and supplier catalog are application controlled. Retrieved prose and model output cannot write screening fields, risk tiers or approval status. A separate reviewer credential is required, but this is a single-organization demo: keys do not establish real individual identity or tenant authorization. Do not expose it as a public multi-tenant service.

SQLite plus a process lock supports one process, one worker, local persisted runs. There is no distributed lock, request idempotency key, append-only audit store, retention enforcement, approval expiry or evidence refresh. Do not scale this implementation horizontally. Creating the same request twice creates two runs. Only an already completed approval is rejected as a replay.

## Test, container and CI

```powershell
.venv\Scripts\python -m pytest -q
docker build -t supplier-intelligence:local .
docker run --rm -p 8080:8080 --env ANALYST_KEY --env REVIEWER_KEY -v supplier-data:/srv/data supplier-intelligence:local
```

Tests cover an actual MCP subprocess, rule boundaries, retrieval, role denial, checkpoint restart, duplicate approval and policy override refusal. They are executable deterministic evaluations; they do not establish live LLM quality, load capacity or cloud readiness. CI runs these tests and an image build on Linux. Install the repository at its root for the workflow to work. The Docker image defaults to demo mode; add the optional agents extra in a reviewed image if needed. Dependency ranges support exploration; use the tested snapshot for repeatability and generate a reviewed lock plus image digest before release.

## Official documentation consulted (2026-10-30)

- [CrewAI crews](https://docs.crewai.com/en/concepts/crews) and [tasks / structured outputs](https://docs.crewai.com/en/concepts/tasks). Current pages redirected to version 1.15.33 during research; installed versions are recorded separately.
- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) and [persistence](https://docs.langchain.com/oss/python/langgraph/persistence).
- [MCP Python SDK v1 branch](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x). This project explicitly pins `<2`: current main documents a different v2 API, so do not mix its imports into this application.
- [FastAPI security](https://fastapi.tiangolo.com/tutorial/security/).
- [AWS ECS task IAM roles](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html).
- [Google Cloud Run secrets](https://cloud.google.com/run/docs/configuring/services/secrets).
