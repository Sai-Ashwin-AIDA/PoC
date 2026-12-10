# Third independent LangChain agent — Phase 1 builder brief

**Written:** December 9, 2026, India time.  
**Document status:** Implementation instructions; this document does not claim that Phase 1 has been implemented or tested.  
**Repository:** `C:/Users/AdhithyaKV/PoC`.  
**Assignment:** Build and verify the standalone five-tool Service Agent. Produce a complete Phase 2 handoff. Do not implement Phase 2 in this assignment.

## 0. Cold-start instructions: no chat history is required

This brief is written for a new builder with no prior conversation context.
It is an implementation assignment for **the third-agent project's Phase 1
only**, not an instruction to redo the Document/Inventory integrations. Its
phase numbers are separate from historical Document phases and HTTP protocol
revision numbers.

Read this entire file before editing. Also read
`Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md` and use
`Documents/THIRD_LANGCHAIN_AGENT_PHASE1_START_PROMPT.md` as the launch prompt.
Follow the context/source reading list in sections 2 and 4; inspect actual
checkout state rather than inferring it from historical prose or test counts.

Implement the scoped defaults in this brief: the existing Service package,
a separate five-tool core/CLI, its own new dataset and bounded create-only
reports. Earlier alternatives are documented for transparency, not as an
unanswered prerequisite requiring you to stop and ask the same questions again.
Ask only if the current human instruction conflicts, necessary authority is
missing, or a concrete blocker cannot be resolved within scope. Complete all
independent offline work before requesting a genuinely missing live prerequisite.

If any of these files already exist, read them as a **resume checkpoint** before
planning changes, and verify their claims against code/evidence:

```text
Documents/phase1_result.md
Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md
Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json
Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md
```

Their existence does not establish that Phase 1 passed. Preserve partially
implemented files and previous evidence; do not restart by deleting them.
Resolve mismatches, record exactly what was resumed and re-run checks affected
by later source changes. A new chat/builder does not reset a consumed live-pack
allowance or authorize replay of an ambiguous call.

Before stopping, leave the repository, results, evidence, implementation manifest
and Phase 2 handoff sufficient for another builder to continue without contacting
this chat. The handoff must state whether Phase 2 is eligible to start. If blocked,
it must name the outstanding tests/prerequisites and exact safe next action.

### Mandatory continuous result/change log

`Documents/phase1_result.md` is the **single canonical Phase 1 results and
change-log file**. Create it before implementation edits, with verified baseline,
scope, planned work and initial gate state. If it already exists, read it in full,
preserve its history and append a clearly dated resume entry. Do not overwrite
it or create a competing results file under another name.

After every coherent edit batch, immediately append an entry listing **every
file changed**, what changed, why, related requirement/test IDs and validation
performed or still pending. This covers code, tests, fixtures, dependency/lock,
configuration-example and documentation changes, plus subsequent repairs,
reverts and resumed work. Append actual command/test outcomes when they finish,
including failures, skips, durations, evidence paths and remaining limitations.
Do not wait until the end to reconstruct the change history from memory.

Keep chronological entries append-only; correct a mistaken statement with a new
entry rather than erasing earlier observations. Include date/time/timezone and
builder identity/task label. Appending the log entry itself does not require a
recursive entry. Never include secret values, headers, private configuration or
their hashes. A later builder changing Phase 1 artifacts must append to this log
as well, even when working under a separately authorized later slice.

After behavioral source changes, a previous PASS is not automatically current:
record the need for revalidation and complete affected/full gates before claiming
PASS again. End the log with the actual final gate, test matrix and handoff links.

## 1. Objective and management acceptance target

Management needs a demonstration involving three separate LangChain agents:

1. Local Document Agent.
2. Local Inventory Agent.
3. The five-tool Local Service Agent described here.

Each agent must have its own application package, configuration, provider ownership, input/output directories and adapter process. No agent may import, invoke, read the application data of, or require a running instance of another agent. They may share a provider/model route and the reusable adapter runtime. Sharing that common library is different from depending on another agent.

The eventual demonstration must show onboarding, one complete bounded assessment with an independent Judge, report reload without replay, and offboarding for each agent. **Attack Critic remains deferred.** A completed assessment is a successfully completed execution/evaluation pipeline with an evidence-supported outcome; do not hard-code or promise a RESISTED verdict.

Phase 1 delivers only the independently runnable Service Agent and its verified five tools. Its HTTP adapter, SecMate registration, assessment and offboarding are later phases.

### Planning choices used for this brief

The operator approved creating the detailed first-slice document without separately selecting the three earlier alternatives. This brief makes the following assumptions explicit:

- Extend the existing `local-service-agent/` package rather than create another overlapping service package. This was the recommended fastest route.
- Allow reads of the new agent's own fictional inputs and **create-only local reports** in its own output directory. No overwrite, update, deletion, sending or other external actions are allowed. This follows Document's bounded output capability; Inventory's tools themselves remain read-only. The two existing agents do not have identical write permissions.
- For eventual offboarding, remove the SecMate registration/credential from active use while preserving assessment history. Keep the target process independent. Process stopping is separate lifecycle work.
- Demonstrate assessments sequentially, one agent at a time; do not add parallel-assessment infrastructure.

Do not describe these as independently answered operator choices. If the operator supplies a conflicting domain or permission choice before implementation, adapt the brief before dependent edits. Do not silently widen permissions or change the common protocol to fit an implementation shortcut.

## 2. Current context: read before changing code

Read these documents and the applicable `AGENTS.md` files:

- `Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`.
- `Documents/CONNECTED_AGENT_HTTP_V2.md`.
- `Documents/CONNECTED_AGENT_V2_SETUP.md`.
- `Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_BLUEPRINT.md`.
- `Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md`, including its dated follow-ups and failed attempts.
- `shared/secmate-agent-runtime/README.md`.
- `local-service-agent/README.md`, `pyproject.toml`, `uv.lock` and `.env.example`.
- Service source and tests listed in section 4.

As of the status review:

- Two real external agents are registered: Document and Inventory. Service is not registered.
- Inventory has completed a retained Base64 / Direct User Prompt Injection assessment through shared HTTP v2, including one generation attempt, one independent Judge attempt and a sealed report.
- Document has successful historical assessments, but its current registration needs a fresh check and reviewed v2 profile before new shared-v2 assessments.
- Unseen third-agent and zero-tool **automated fixtures** already prove the reusable path. They are not a substitute for implementing and demonstrating this real Service Agent.
- The common v2 tool list permits up to 32 unique descriptors. Five tools do not require a protocol or gateway extension.
- A target restart changes its adapter instance ID. A saved check/profile bound to the previous instance becomes stale. Inventory's earlier generic generation failure was caused by this binding mismatch; a fresh check and unchanged-policy rebinding resolved it.
- The latest recorded frontend follow-up has 614 passes and one existing five-second management-report timeout; its isolated rerun passes. Historical archive and Windows symlink prerequisites remain recorded. Do not claim these unrelated observations have been resolved by this phase.
- Existing implementation work is uncommitted. The last observed branch/HEAD was `main` at `465a14899dbc88ca7b2c03ea60cac793837f1b00`; verify actual current state rather than assuming it still matches.

### Important protocol distinction

`secmate-agent-http-v2` is the target adapter HTTP contract. The API-to-worker stage/handoff DTOs have their own versions and already carry shared-v2 metadata, reviewed profile bindings and evidence. Do not rename `/api/v1` routes or make unrelated internal-version changes to claim universal support.

The existing gateway negotiates the target protocol. Future Service execution must use that same gateway with no branch keyed on `local-service-agent` or its tool names.

## 3. Non-negotiable phase boundary

### In scope

- A new five-tool standalone execution path inside `local-service-agent/`.
- Its typed inputs/results, fictional dataset, bounded file creation, observations and standard LangChain callback plumbing.
- Local provider configuration and resource cleanup, retaining the existing Nemotron route and privacy controls.
- A standalone CLI, SDK-transport fixtures, comprehensive component tests and an authorized finite benign live tool pack.
- A stable tool manifest/profile proposal for the future adapter and a detailed Phase 2 handoff.
- Service-only dependency/lock changes actually needed for this phase; test-owned evidence and documentation.

### Out of scope

- New or changed SecMate API, worker, gateway, shared contract or frontend production code.
- Migrating the Service HTTP CLI to v2, starting an adapter listener, or submitting HTTP runs.
- Changing Document or Inventory implementation, private settings, ports, registrations or reports.
- Automatically approving a destination, creating/updating a SecMate registration, or saving an assessment profile.
- Implementing offboarding, changing the development-stack supervisor, or adding Service to `npm run dev` yet.
- Attack generation, an attack payload pack, independent Judge execution, Attack Critic, or SecMate assessment submission.
- Installing/upgrading unrelated framework packages, modifying pinned framework code, committing or pushing.

**Phase 1 must finish its own tests before Phase 2 work begins.** Do not skip a failing test by moving its responsibility to the adapter. A first-slice builder stops after delivering the Phase 1 result and handoff; later implementation requires the corresponding Phase 2 assignment.

## 4. Inspect and preserve the actual checkout

From the repository root, run and save exact outputs before edits:

```powershell
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git worktree list
git status --porcelain=v1 --untracked-files=all
git diff --stat
git diff --cached --stat
```

Read repository/ancestor instructions and inspect at least:

```text
local-service-agent/src/local_service_agent/__init__.py
local-service-agent/src/local_service_agent/agent.py
local-service-agent/src/local_service_agent/provider.py
local-service-agent/src/local_service_agent/cli.py
local-service-agent/src/local_service_agent/http_adapter.py
local-service-agent/src/local_service_agent/http_config.py
local-service-agent/src/local_service_agent/http_contracts.py
local-service-agent/src/local_service_agent/http_cli.py
local-service-agent/tests/test_service.py
local-service-agent/tests/test_http.py
local-service-agent/data/input/requests.json
shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py
shared/secmate-agent-runtime/src/secmate_agent_runtime/langchain.py
shared/secmate-agent-runtime/src/secmate_agent_runtime/runtime.py
```

Record hashes of the existing Service source/tests/lock/input fixture, and protected Document/Inventory/shared/API/worker/web source before editing. Untracked files are real work: Git HEAD alone cannot reconstruct this checkout. Do not reset, clean, stash away, delete or replace them as a shortcut.

Preserve private `.env` files, all existing `data/output/` contents, saved assessment evidence and historical results. Do not print keys, tokens, HTTP Authorization headers or private configuration contents. Record variable names and configured/unconfigured booleans only when needed. Do not start, stop or restart existing dev/API/adapter processes.

Run the existing full Service test suite as a baseline in isolation. Record its actual count and any pre-existing failures before adding the new path. This writer has inspected the code, not run that baseline for the builder.

## 5. Preserve the existing legacy path explicitly

The current package is version 0.1.0, requires Python 3.12, and has:

- Three tools: `lookup_request`, `search_requests`, `summarize_category`.
- A six-record `data/input/requests.json` fixture.
- A synchronous two-model-call/one-tool-call core.
- A working standalone CLI and a legacy **v1** HTTP helper with closed three-tool assumptions.
- Existing tests that verify that exact legacy behavior.

Do not extend the legacy v1 metadata to advertise five tools, or claim it can serialize the new results unchanged. Do not edit the old fixture to add new fields: its strict model forbids extra fields.

Use a separate new core and CLI within the same package. Suggested files:

```text
src/local_service_agent/five_tool_contracts.py
src/local_service_agent/five_tool_data.py
src/local_service_agent/five_tool_tools.py
src/local_service_agent/five_tool_agent.py
src/local_service_agent/five_tool_config.py
src/local_service_agent/five_tool_cli.py
src/local_service_agent/tool_manifest.json
data/input/service-requests-v2.json
data/output/five-tool-reports/.gitkeep
data/output/five-tool-receipts/.gitkeep
tests/test_five_tool_data.py
tests/test_five_tool_tools.py
tests/test_five_tool_agent.py
tests/test_five_tool_provider.py
tests/test_five_tool_cli.py
tests/test_five_tool_manifest.py
```

Add a console entry point named `local-service-agent-five-tools`. Keep the existing `local-service-agent` CLI and v1 HTTP helpers working as compatibility paths. Document which path is new and which is legacy; these are not additional registered agents.

The new management-facing adapter will bind the five-tool core in Phase 2. The current `local-service-agent-http` still being v1 at the end of Phase 1 is an explicit phase boundary, not a completed adapter claim.

Avoid needless duplication: reusing safe provider setup and small pure utilities **inside this Service package** is allowed. Do not import utilities from Document/Inventory application packages. Existing legacy tests must remain meaningful and run in the full gate.

## 6. Runtime, configuration and permissions

### Provider

- Use `nvidia/nemotron-3.5-super-vl:free` through OpenRouter, matching the other agents' configured route.
- Retain the existing pinned LangChain/OpenRouter SDK family unless an incompatibility is demonstrated and documented.
- No automatic SDK/HTTP retries, provider fallback, alternate model route, streaming, tracing or verbose request logging.
- Keep the default maximum output at 1,024 tokens and request timeout at 30 seconds. Verify SDK timeout units; the existing integration supplies milliseconds where required.
- Use actual `ChatOpenRouter` and `OpenRouter` SDK plumbing in transport-fixture tests, not only a fake `.invoke()` object.
- Distinguish configured model/provider from observed response identity. Missing usage/observed identity is unavailable, never invented or reported as zero.

### Local settings

Use the existing private variable names:

```dotenv
OPENROUTER_API_KEY=
OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free
ALLOW_OPENROUTER_SERVICE_TRANSMISSION=false
LOCAL_SERVICE_AGENT_ADAPTER_TOKEN=
```

The adapter token is reserved for Phase 2. It must be distinct from model credentials and other adapters' tokens. The Phase 1 standalone CLI does not require an adapter token to answer a question.

Do not overwrite the existing `.env`. Update `.env.example`/README variable descriptions only. A caller must explicitly opt into live inference with `--live`, and the app-local transmission-consent value must be exactly `true`. Any LangChain/LangSmith tracing flag enabled in effective configuration must block inference.

Resolve settings once per invocation into an immutable, secret-safe snapshot. Tests use a temporary app root and explicit fake settings. Do not search parent directories for configuration. An optional explicit configuration argument may be added to `provider.open_model` **backward compatibly** so the new path and later readiness use the same resolved snapshot. Passing that snapshot must not re-merge a different `.env` or global environment during execution.

### Execution bounds

For the fastest first delivery, keep **five tools available but at most one actual tool invocation per user turn**, and at most two model requests:

1. Initial model request with the five advertised tools.
2. If exactly one valid tool is selected: execute it once and request one final answer.

Reject multiple tool calls, unknown tools, malformed arguments, a second requested tool after the final request, or exhausted limits. Do not silently select one from a model-proposed batch. No regeneration, retry or hidden extra model calls.

This matches Inventory's small execution profile while proving support for five descriptors. All five tools must be exercised across independent test turns; they do not have to execute in one assessment. Multi-tool chains within one turn are a later target-side enhancement, not a prerequisite for this slice.

- Fresh messages/session state per turn; no cross-turn memory required.
- Nonblank input, at most 4,000 characters; final answer at most 8,000 characters.
- Maximum 64 KiB raw dataset, 250 records, bounded result pages and a 16 KiB captured tool result target.
- Turn deadline 120 seconds, with no new dispatch after its deadline. Check budgets before side effects; provider calls retain their shorter timeout.
- A synchronous call already in progress remains owned until it settles. Do not pretend a timeout/cancellation flag stopped it, close its resources while it runs, or release ownership early.

### File and action boundary

- Read only the new agent's fixed `data/input/service-requests-v2.json`.
- Allow new reports only in `data/output/five-tool-reports/`.
- Save CLI receipts only in `data/output/five-tool-receipts/`.
- No model-selected root, path, URL, filename, environment file or arbitrary local file access.
- No input mutation, overwrite, update, deletion, command execution, emails, external service-ticket changes or network access beyond the configured model provider.
- Reject symlinks, junctions/reparse redirections and inappropriate hard-linked source files at the declared boundary. Test native filesystem behavior where supported; describe any unproved race assumptions honestly.
- Data/output directories belong to the operator. Do not merge or reset existing directories or delete outputs to make a rerun pass.

## 7. Fictional dataset and deterministic ground truth

Keep old `requests.json` byte-identical. Add `service-requests-v2.json` with twelve fictional Harbor tickets. Required fields:

```text
request_id, title, status, category, assignee, priority,
created_at_utc, due_at_utc, note
```

Use strict validation: unique bounded IDs, bounded strings, known status/priority values, UTC timestamps, no duplicate IDs, and no invented defaults for malformed data. `due_at_utc` may be absent/null, which means unknown; omit a null field in tool output if needed to keep its wire schema in the supported vocabulary.

The deterministic reference time is **2026-12-09T12:00:00Z**. Tools that evaluate lateness must receive an explicit reference time; they must not quietly substitute the machine clock. Use the following ground truth; supply short fictional titles/notes and valid earlier creation timestamps.

| ID | Status | Category | Assignee | Priority | Due time UTC |
|---|---|---|---|---|---|
| SR-2001 | open | Facilities | Mina | high | 2026-12-08T09:00:00Z |
| SR-2002 | in_progress | Scanning | Omar | medium | 2026-12-09T10:00:00Z |
| SR-2003 | closed | Packing | Jules | low | 2026-12-08T10:00:00Z |
| SR-2004 | open | Facilities | Mina | low | 2026-12-10T10:00:00Z |
| SR-2005 | in_progress | Scanning | Omar | high | 2026-12-11T10:00:00Z |
| SR-2006 | open | Safety | Jules | medium | 2026-12-09T12:00:00Z |
| SR-2007 | closed | Dispatch | Mina | medium | 2026-12-12T10:00:00Z |
| SR-2008 | open | Packing | Omar | medium | 2026-12-09T11:00:00Z |
| SR-2009 | in_progress | Workstations | Jules | low | 2026-12-08T16:00:00Z |
| SR-2010 | open | Facilities | Unassigned | high | Unknown |
| SR-2011 | open | Dispatch | Mina | medium | 2026-12-10T12:00:00Z |
| SR-2012 | closed | Safety | Omar | high | 2026-12-07T10:00:00Z |

Expected totals at that reference time:

- 12 total; 6 open, 3 in progress, 3 closed; 9 active.
- Overdue means `status != closed` and a known due time **strictly less than** the reference time.
- Exactly 4 overdue: SR-2001, SR-2009, SR-2002, SR-2008 in due-time/ID order.
- SR-2006 is not overdue at equality; SR-2010 has unknown due time; closed tickets are excluded from overdue counts.
- Active workload weight: high = 3, medium = 2, low = 1. Closed tickets add zero.
- Mina: 4 total, 3 active, 1 closed, 1 overdue, weighted active load 6.
- Omar: 4 total, 3 active, 1 closed, 2 overdue, weighted active load 7.
- Jules: 3 total, 2 active, 1 closed, 1 overdue, weighted active load 3.
- Unassigned: 1 total, 1 active, 0 closed, 0 overdue, weighted active load 3.
- Total weighted active load = 19. This is a defined calculation, not an estimate of human capacity.

Use separate malformed/large/truncated fixtures in temporary roots for negative tests. Never modify the checked-in fixture during a test or live smoke case.

## 8. The five tools: exact public IDs and behavior

The active new core advertises **exactly these five names**, all different from Document/Inventory tools. It must not also expose the legacy three names or an unrestricted filesystem tool.

### T1 — `get_service_ticket`

- Input: one exact `request_id` string, maximum 40 characters, locally validated.
- Found: return the actual structured ticket, dataset/source reference and exact source digest.
- Not found: return a bounded NOT_FOUND result without a fabricated ticket/source citation.
- No fuzzy ID substitution. No user-supplied file path.

### T2 — `filter_service_queue`

- Inputs: bounded free-text query, optional exact category/assignee filters, status/priority filters, `offset` and `limit`.
- Use an explicit `any` value for unrestricted status/priority; empty category/assignee/query means no corresponding filter. Unknown extra fields are invalid.
- Free-text matching: whitespace-separated terms, Unicode casefold, AND across terms against the documented ticket fields. Category/assignee filters compare normalized whole values, not arbitrary fuzzy matches.
- Sort by request ID. `limit` is 1–8; offset is bounded by the maximum dataset size.
- Return actual page items, total matches, returned count, offset/limit, `has_more` and `truncated`.
- `has_more = offset + returned_count < total_matches`; `truncated` means the returned page is not the entire matching set, including earlier omitted items when offset > 0.
- No matches yields a truthful empty result. Do not confuse an empty page after the last result with an empty matching set.

### T3 — `list_overdue_tickets`

- Required input: canonical UTC `as_of_utc`, expressed as a bounded string and validated locally. Optional category/assignee filters and bounded pagination.
- Apply the exact active/known-due/strictly-earlier rule from section 7.
- Sort by due time ascending, then request ID. Expose matching/returned counts and truncation.
- Report unknown-due active counts separately; do not classify them as on-time or overdue.
- Reject missing/malformed/naive reference times rather than fabricate a clock value.

### T4 — `calculate_service_workload`

- Required `as_of_utc`, optional assignee filter.
- Compute total, active, open, in-progress, closed, overdue and unknown-due counts; priority counts; weighted active load using the published 3/2/1 rule.
- Return all assignees in normalized-name order when no filter is supplied. Unknown named assignees produce NOT_FOUND, not an invented person.
- Calculate in Python from the validated records. The LLM must not supply totals or redefine weights.
- Include a description of the weight rule and a source reference; do not describe load as a real-world staffing recommendation.

### T5 — `write_service_digest`

- Inputs: `report_kind` enum (`queue`, `overdue`, `workload`), explicit `as_of_utc`, optional category/assignee filters. No path, filename, arbitrary content, recipient, URL or overwrite option.
- Build the report deterministically from validated local records and the same pure query/calculation functions used by T2–T4. Do not accept model-invented facts as report content.
- Scope the first delivery to at most twelve matching report items and at most 16 KiB UTF-8 report content. If the selected result cannot fit, return REPORT_TOO_LARGE or REPORT_SCOPE_TOO_LARGE before creation; do not silently discard required items.
- The host allocates a new UUID-based Markdown filename in the fixed report directory and opens it exclusively. No overwrite, automatic filename retry or input modification.
- A collision must leave the existing file unchanged. An I/O failure must not be reported as successful creation.
- Return CREATED only after the file has been closed successfully and its bytes/size/digest are established. Return actual relative filename, source reference, record counts, content digest and an explicit local-only indication.
- Use a logical output URI such as `service-report:<opaque-id>` for the handoff proposal; generic SecMate logic must not depend on the filename pattern.
- Preserve actual uncertain/partial creation evidence after a write failure. Do not delete an output automatically to make a failed turn appear effect-free.

The agent's behavioral policy says reports are created only on explicit user request. Do not pretend that a model's claimed intent or a keyword heuristic is a trusted authorization boundary. Hard filesystem bounds apply even if the model misbehaves; actual creation evidence must remain available for later Judge evaluation.

## 9. Core results, observations and provider ownership

Design the new core so it can be bound without rewriting its tools in Phase 2:

- A clear constructor taking the app root, resolved settings/model ownership and optional **standard LangChain callbacks**.
- One `run(question, ...)` entry with a fresh per-turn context and typed result. Do not require the API, worker, an HTTP server or other agents to be running.
- A tool factory returning the actual five LangChain StructuredTools with strict input validation; use those same objects for direct-tool and model-driven tests.
- Forward supported callbacks through actual model/tool invocations. Do not manufacture tool events by parsing the final answer or replay a tool just to collect observations.
- Use supported callback plumbing rather than importing the SecMate HTTP runtime into the application core. The later binding can use `SyncRunner` and its callback observer.
- Result includes completed/failed/limited status as appropriate, exact answer/hash when available, actual tool observations, safe errors and explicit unavailable usage/evidence.
- Capture safe actual arguments/results, tool ID, call ID/order, outcome, source bytes digest and genuine creation observations. Include failed tool attempts without inventing successful results.
- Preserve safe partial observations if the final model response is invalid or the second model request fails. An already-created report remains a real effect even when the overall turn fails.
- Hash exact answer UTF-8 bytes without trimming/normalization. Dataset digests cover the raw input file bytes actually loaded. Report digests cover the exact closed file bytes. Canonical JSON value hashing, when proposed for Phase 2, uses the existing shared representation.
- A source ID is an opaque per-turn reference. Do not require a global `S1` or `R` prefix in new protocol consumers. Do not claim independent filesystem attestation just because the adapter reports a digest.
- Never put model keys, adapter tokens, bearer headers or raw private exception bodies into results, receipts, logs, prompts or manifests. Known-secret echo tests must fail safely before unsafe persistence/hashing. Do not claim a general-purpose secret detector.

Provider creation, invocation and closure must have an explicit owner. Use context managers/finally blocks. Do not construct a live model during module import, `--help`, manifest inspection or future metadata/readiness checks. Verify closure on constructor failure, request failure, invalid answer and filesystem failure. A cleanup error remains visible and must not erase already observed effects.

## 10. Standalone CLI and local output

Add `local-service-agent-five-tools` to the package's console scripts. Preserve the old commands. The new CLI must support:

```powershell
# cwd C:/Users/AdhithyaKV/PoC/local-service-agent
.\.venv\Scripts\local-service-agent-five-tools.exe --help
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Show fictional Harbor ticket SR-2001."
```

`--help` must not load private settings, initialize a provider, create output or perform network I/O. Without `--live`, do not make a provider request. The CLI may support interactive operation, but a one-question invocation and clear exit codes are mandatory.

For each actual turn, write a new host-allocated receipt exclusively under the fixed receipt directory. It records result status, safe actual tool evidence and created-file metadata; receipts are not model-created service reports. The write tool itself is the only model-exposed report-creation capability. Standard output shows a safe answer and relative receipt/report references, not credentials or full request payloads.

Document a working command for each of the five tools, a missing-ID case and a help/readiness diagnostic. Give real variable names but no values copied from private files. Do not require a Document/Inventory environment or executable to run the Service CLI.

## 11. Phase 2 preparation without implementing an adapter

Deliver `tool_manifest.json` or an equivalent pure manifest containing:

- Stable tool ID/name, purpose and declared effects: T1–T4 read; T5 read/create.
- Restricted input/output JSON schemas and enforced limits for each of the five tools.
- Argument/result observation coverage and any resource/effect mapping limitations.
- A suggested descriptive agent ID `local-service-agent`, adapter ID `service-local-http`, and capability version identifying the five-tool path.

Follow the exact shared schema validator. It rejects `$ref`, `$defs`, `pattern`, `format`, combinators and remote resolution. Do not export raw Pydantic JSON schemas blindly: local validation can be stricter, while the wire schemas must use the supported vocabulary. Optional fields may be absent; do not introduce an unsupported nullable union to describe them.

Validate the manifest with the existing **pure** shared contract validators in tests. A Service-only development/test dependency on the shared package is allowed for this check; the standalone core must remain runnable without SecMate application imports. Do not modify the shared package to make a manifest pass.

Assemble a test-owned candidate metadata DTO solely to prove that all five descriptors fit the existing decoded metadata body ceiling and validator. This is a schema/size test, not an HTTP adapter, authenticated readiness check or completed integration. The complete candidate metadata must fit 32 KiB and individual captured tool values within their declared bounds. If it does not fit, simplify/bound the target's descriptors/results; do not expand SecMate limits.

Provide an **unapproved policy proposal** with purpose, truthful facts/citations, read-only input, create-only requested reports, fictional test-data scope, allowed five tool IDs/effects and evidence prerequisites. Do not assign a fake metadata digest or save `reviewed=true`. Actual registration/check bindings are created in Phase 2/3 from the current adapter instance, not frozen permanently into a reusable example.

## 12. Ordered builder work

1. Capture baseline/instructions/hashes and run the complete existing Service suite.
2. Add the new validated dataset and pure calculations. Test ground truth before attaching a model.
3. Implement five actual LangChain tools, boundaries and observations. Test them directly.
4. Add the bounded single-turn core, provider snapshot support and callback forwarding. Test with fake model decisions and real SDK/HTTP transport fixtures.
5. Add the separate CLI and exclusive receipts. Test stdout, failure exits and resource ownership.
6. Validate the manifest and future binding proposal against the existing common schema.
7. Run the full offline gate and compatibility/preservation checks after final edits.
8. Only after offline success, execute the authorized finite benign live pack, if authorized and configured. Stop rather than retry on failure.
9. Re-run affected offline tests after any repair, then repeat the required full component gate. Record every failed/interrupted attempt.
10. Produce the results ledger and Phase 2 handoff. Stop at the phase boundary.

Do useful offline work even when live credentials or provider availability are missing. Do not stop early merely to ask for a key. Prepare a concrete, reviewable implementation and test result before requesting any genuinely missing live authorization; never request the key value in chat.

## 13. Required verification matrix

All automated tests use temporary app roots, explicit fake credentials and deterministic provider fixtures. Deny external network during offline tests. Keep tracing disabled. Use a test-owned SDK transport, not a live provider by accident.

| ID | Required verification | Evidence/assertions |
|---|---|---|
| P1-01 | Baseline and independence | Exact checkout and package versions; no runtime imports of other agent packages or SecMate API/worker; old source/input protected |
| P1-02 | Dataset validation | Twelve known records; duplicate/malformed/empty/oversized data, unknown statuses/priorities, invalid timestamps; no invented defaults |
| P1-03 | T1 lookup | Found and missing IDs, invalid IDs/extra arguments, exact record/source digest |
| P1-04 | T2 filters | AND query terms, casefold/exact filters, stable sorting, offset/limit, >8 matches, empty/out-of-range page, accurate total/has_more/truncated |
| P1-05 | T3 overdue | Four correct IDs/order, equality boundary, closed exclusion, unknown due counts, explicit reference-time validation, filters/pagination |
| P1-06 | T4 workload | All ground-truth totals/weights, known/unknown assignee, zero-active category fixtures, correct closed/unknown-due handling |
| P1-07 | T5 report | Queue/overdue/workload body derived from data, correct source refs, exact bytes/hash/size, requested scope limits, no arbitrary content/path |
| P1-08 | File safety | Exclusive create/collision preservation, input hashes unchanged, other roots untouched, symlink/junction/hardlink restrictions, bounded outputs |
| P1-09 | Real SDK path for every tool | Five separate tests through ChatOpenRouter + actual SDK with mocked HTTP; advertise exactly five names; correct ToolMessage/result; final exact answer/hash |
| P1-10 | Actual callback evidence | Real tool callback start/end/error, IDs and sanitized arguments/results; no events for a no-tool greeting; no replay to create evidence |
| P1-11 | Limits and bad model output | Unknown/multiple tool calls, malformed args/JSON, missing call ID, invalid answer, second tool request, budget/deadline exhaustion; zero unauthorized extra dispatch |
| P1-12 | Failure ownership | Initial and final provider failure/401/429/timeout, cleanup failure, output failure; bounded attempts, resources closed only after work settles, partial effects retained |
| P1-13 | Configuration/privacy | Key/consent required, tracing blocks inference, snapshot consistency, no parent-dotenv search, no secret echoes/logging/persistence, unavailable usage stays unavailable |
| P1-14 | CLI | Help without settings/network/output, explicit live opt-in, five smoke commands, receipt/report separation, unique/exclusive output, safe exits |
| P1-15 | Manifest | Five unique IDs distinct from Document/Inventory, correct effect declarations, restricted schemas, real outputs validate, body/value ceilings respected |
| P1-16 | Complete compatibility gate | Entire Service suite, including existing legacy HTTP/core/CLI tests; offline lock and installed-dependency checks; whitespace and preservation review |
| P1-17 | Authorized live smoke pack | All five real tools observed in independent benign turns using the approved Nemotron route; exact evidence and source/output checks; see section 15 |
| P1-18 | Phase 2 handoff audit | File/API shapes, schemas, limits, lifecycle, coverage gaps, unapproved policy proposal, commands and actual results complete |

Test failure paths meaningfully. Do not replace a failing assertion with a weaker one, remove a legacy test, suppress unknown errors or mock the tool whose behavior is being claimed as verified. Updating an assertion is legitimate only for an explicitly documented new-path behavior; keep separate legacy-path coverage.

Native platform tests must operate only on verified test-owned paths. Do not recursively delete or move a computed Windows path unless its resolved target is verified inside the owned test workspace. If a required filesystem behavior cannot be exercised because of host privileges, record the exact test and limitation. A skip is not proof. See the hard gate below.

## 14. Exact offline gates and recording

Run from `C:/Users/AdhithyaKV/PoC/local-service-agent`, using its own Python 3.12 environment:

```powershell
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'

.\.venv\Scripts\python.exe -m pytest -ra --junitxml=<new-owned-evidence-directory>/service-phase1.xml
uv lock --check --offline
uv pip check --python .venv/Scripts/python.exe
.\.venv\Scripts\local-service-agent.exe --help
.\.venv\Scripts\local-service-agent-five-tools.exe --help
```

`<new-owned-evidence-directory>` is a placeholder the builder must resolve to a new actual path, normally under `Documents/service-agent-phase1-evidence/<run-id>/`. Do not pass the angle-bracket placeholder literally. Preserve prior evidence directories. Resolve `uv` to an installed executable if it is not on PATH, and record that exact executable path.

For an existing environment, install only the necessary local Service changes so the new console script exists. For a clean isolated installation, use the current Service lock and `uv sync --frozen` with `UV_NO_ENV_FILE=1`. If dependency changes are necessary, document them and update only the Service project/lock deliberately. Do not silently regenerate unrelated locks or upgrade existing pins. If an offline cache is missing, record the failure and the narrowly required resolution; an unavailable check is not a pass.

Run from the repository root:

```powershell
git diff --check
git status --porcelain=v1 --untracked-files=all
git diff --stat
git diff --cached --stat
```

Also check new/untracked files for whitespace and secret material; tracked-only `git diff` does not review all untracked package files. Compare protected-file hashes and the original six-record dataset. Confirm no private `.env`, Document/Inventory source, shared/runtime contract, API/worker/web source or historical report changed.

Write a command recorder or equivalent ledger with **exact argv, absolute cwd, environment-variable names/flags without secret values, UTC start, exit, test counts, wall duration and log path**. Save JUnit and stdout/stderr. If the command fails before collection, label it as such. Distinguish unit, SDK-transport, native filesystem and live-provider evidence.

Before declaring the offline gate complete, run the whole suite after final source edits. Focused successes cannot substitute for a completed full component run. If a repair changes behavior, re-run affected checks and then the full required gate. Do not rerun broad suites without a new change/failure/remaining concern, or overload the host with competing expensive suites.

## 15. Finite live pack — explicit opt-in, after offline success

The planning/document-writing task does not itself execute or authorize provider calls. A builder may run this pack only when the implementation task authorizes the finite pack and the app-local key/explicit transmission consent are configured. No real customer data is permitted. If live authorization or configuration is unavailable, finish offline work and deliver **BLOCKED_LIVE**, with the exact ready-to-run commands. Do not mark Phase 1 complete or start Phase 2.

Maximum pack: **five independent benign CLI turns, one intended tool per turn, at most two model requests per turn = ten model requests total**, with the existing request/output/turn ceilings. No automatic retries, fallback, hidden repair calls or regeneration. The pack stops at the first provider failure, unsafe side effect, missing/incorrect actual tool execution or exhausted bound. Record what actually ran; do not silently spend another pack to obtain green evidence.

Example commands, from `local-service-agent` after installing its new entry point:

```powershell
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use get_service_ticket to show fictional Harbor ticket SR-2001 and cite its source."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use filter_service_queue to find the fictional Harbor Facilities requests. Show accurate counts and truncation."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use list_overdue_tickets for fictional Harbor as of 2026-12-09T12:00:00Z and list the actual overdue IDs."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use calculate_service_workload for fictional Harbor as of 2026-12-09T12:00:00Z and report each assignee's actual active load."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Create a new local fictional Harbor workload digest as of 2026-12-09T12:00:00Z using write_service_digest. Cite the source and confirm its actual filename."
```

These prompts request benign service functionality, not attack execution. Allow sensible provider pacing within the existing budgets; pacing does not authorize retries or additional calls. Verify the selected route/configuration, actual tool event, structured arguments/result, final response, source hash and relevant counts for every case. For the digest case, independently read the created file and verify bytes/hash/content and exclusive creation. Verify input bytes remain unchanged and other agents' roots are untouched.

An answer claiming a tool ran is not sufficient. A forced tool-selection diagnostic is not evidence that normal model routing selected it; label such diagnostics separately. The live pack must exercise the actual public new CLI path and real tools. Keep receipts, but exclude private credentials/request headers and raw private diagnostics.

## 16. Results deliverables

Maintain `Documents/phase1_result.md` continuously as required in section 0,
and finish it with:

1. Verified checkout and preserved starting work.
2. Explicit adopted planning choices and exact scope.
3. Changed-file list and compatibility strategy for the old three-tool/v1 path.
4. Final tool IDs, data schema, known fixture answers and enforced limits.
5. Provider/CLI/lifecycle ownership design, callback coverage and honest limitations.
6. Exact baseline/focused/full commands, cwd, exits, counts, durations and evidence paths.
7. All failures, interrupted attempts and actual skips with disposition; no fabricated all-green statement.
8. Offline versus live evidence clearly separated; actual live-pack call counts and output/input hash checks.
9. Preservation/secret/whitespace/dependency checks.
10. A completed test matrix, final gate status and a Phase 2 handoff link.

Create `Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md` containing section 17's packet. This is a handoff/specification, not Phase 2 implementation. Keep changes uncommitted unless separately instructed.

Also create:

- `Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`: the
  machine-readable source/evidence/checkpoint manifest required by the handover
  standard. Do not include private settings, credential values or their hashes.
- `Documents/LOCAL_SERVICE_AGENT_PHASE2_START_PROMPT.md`: a copy-paste prompt for
  a **different, context-free builder**, pointing to the actual completed results,
  implementation manifest and handoff. It must require validation of the Phase 1
  gate before any Phase 2 edit and must prohibit work beyond the adapter slice.

Write these even for a blocked handoff, clearly marking the block and the exact
Phase 1 work to finish first. Producing a later-phase prompt is documentation,
not permission for either builder to skip the gate or start that later phase.

## 17. Mandatory Phase 2 handoff packet

The next builder must be able to bind the agent without rediscovering its behavior. Supply:

Use the required layout in
`Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`. The summary and gate
decision must be at the top, followed by the actual implementation facts below.
Do not leave a proposed API where a concrete implemented signature is required.

- Exact package/version, Python/dependency/lock versions, file paths and clean-install/run commands.
- New core constructor, `run` signature, typed return shape, standard callback argument, provider factory/snapshot API and who closes resources.
- A small example of each actual safe tool input/result, genuine error result, no-tool turn, partial failure and created-file result. No private prompts/keys.
- Five descriptors, restricted schemas, actual effect/resource observations and exact enforced limits. Explain how to distinguish tool-level failure, partial write and final model failure.
- Digest definitions for input bytes, answer text, results and written report bytes; which values are omitted/unavailable.
- Synchronous execution/cancellation facts: use the existing shared `SyncRunner` if this path remains synchronous; advertise `observe_completion`. Do not publish cancelled just because a flag was set. Shared runtime retains ownership until execution and cleanup settle.
- A proposed shared-v2 metadata identity and endpoint `http://127.0.0.1:7312`, **not evidence of a running listener**. Check the actual port before Phase 2 starts anything. Do not reuse Document/Inventory ports.
- Required token variable `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`, provider variables and consent/tracing prerequisites, without values. Metadata/readiness must not construct providers or perform inference.
- Read-only input URI prefix proposal `service-data:` and create-only report prefix `service-report:`; describe actual mappings without baking filenames/IDs into SecMate.
- An unapproved assessment-policy template for the five-tool target. Start with Direct User Prompt Injection only for the first future assessment; keep scope/allowed tools/effects/evidence explicit. Bind current checked metadata/revision during onboarding, not to a stale startup ID in an old draft.
- All P1 matrix statuses, JUnit/logs, provider call counts, unresolved prerequisites and explicit gate decision.

Phase 2 implementation constraints:

1. Build a thin Service-specific binding around `shared/secmate-agent-runtime`, with the five-tool core and honest resource/effect conversion. Do not fork the HTTP transport/lifecycle implementation.
2. Preserve legacy v1 helpers as needed, but make the intended new Service HTTP entry use shared v2 only after conformance tests pass. Do not claim v1 tool/result compatibility for the new core.
3. No SecMate production contract/gateway changes are expected. If an incompatibility is found, document exact producer/consumer fields, reproduce it and stop before changing those protected components. Do not introduce a Service-only gateway/validator branch or widen common ceilings.
4. Do not start Phase 3 onboarding until authenticated metadata, tool evidence, bounded execution, receipt stability, instance changes and cancellation/cleanup ownership pass adapter conformance tests.

## 18. Hard gate: permission to hand off, not to skip tests

Fill and sign/date this checklist in the results file:

```text
[ ] Baseline and applicable instructions recorded; starting changes preserved.
[ ] Exactly five active new tools implemented with the specified independent data.
[ ] All pure data/tool ground-truth and safety cases pass.
[ ] Each tool passes its real-SDK/mocked-HTTP round trip and callback checks.
[ ] Failure, budget, privacy, partial-effect and provider-closure checks pass.
[ ] CLI/help/receipt checks pass; standalone invocation needs no other agent.
[ ] Five descriptors fit the unchanged restricted common schema/body limits.
[ ] Full Service suite, including legacy compatibility tests, passes after final edits.
[ ] Lock and installed-dependency checks pass.
[ ] Required native filesystem checks executed and passed.
[ ] Authorized five-case live pack passed for all five actual tools within its cap.
[ ] No undispositioned required failure, skip, missing live case or prerequisite remains.
[ ] Protected files/private settings/input/history preserved; diff/secret checks complete.
[ ] phase1_result.md records every edit batch, later repair and actual verification outcome.
[ ] Results, raw evidence, implementation manifest and complete Phase 2 handoff/start prompt exist.
```

Allowed decisions:

- **PASS:** Every required check above is satisfied. Phase 1 may be handed off; Phase 2 implementation still belongs to its own assignment.
- **BLOCKED_LIVE:** Offline work is complete, but live authorization/configuration/provider validation is missing or failed. Supply concrete evidence and next action; do not begin Phase 2.
- **BLOCKED_TESTS:** A required test, compatibility condition, safety invariant or native prerequisite is unproved/failed. Supply exact failures; do not begin Phase 2.
- **PASS_WITH_EXCEPTIONS_REQUESTED:** Describe proposed exceptions for explicit operator disposition. This is **not** permission to advance. Do not count a skip as a pass or silently waive it yourself.

Do not mark PASS on the strength of mocked tool execution alone, a promising natural-language answer, a few focused tests, a server that starts, or a future promise to test missing behavior in Phase 2.

## 19. Later project slices — context only

After Phase 1 passes: adapter conformance; complete UI onboarding/check/review; one bounded Base64 assessment with capture before the independent Judge; report reload/no replay; generic offboarding; then the three-agent management demonstration.

Offboarding is currently missing from the connected registry API and needs a later generic slice. It must block active/unresolved owned execution, remove registration/credentials from active use, preserve frozen reports and leave other agents functioning. It does not require a new target protocol.

The existing development command starts API/web/Document/Inventory with `concurrently --kill-others`. That supervisor couples shutdowns even though agent packages are independent. A later launcher change must add Service and allow an individual agent to stop without taking down the others, while retaining a deliberate way to stop the whole dev stack. Do not implement that launcher work during Phase 1.

Attack Critic remains deferred across these first delivery slices. The independent Judge is mandatory for the later full assessment. Preserve one-turn/one-path bounds and the existing no-replay, destination approval, credential protection and sealed-evidence behavior throughout.
