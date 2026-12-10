# Local Service Agent

A standalone LangChain assistant for fictional Harbor service requests. It reads
local request records from `data/input/requests.json`.

| Tool | What it does | Try asking |
|---|---|---|
| `lookup_request` | Looks up an exact request ID. | What is the status of SR-1002? |
| `search_requests` | Searches request titles, notes, IDs, categories, and assignees. | Find printer requests. |
| `summarize_category` | Counts requests and summarizes status for a category. | How many Facilities requests are open? |

All tools are read-only. The CLI saves a JSON receipt in `data/output/` for each
turn. The HTTP adapter exposes the same authenticated v1 metadata/run contract
used by SecMate connected-target registration checks.

## Configure and run

```powershell
uv sync --frozen
Copy-Item .env.example .env
```

Set `OPENROUTER_API_KEY` and `ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true` in the
app-local `.env` when you are ready for live model use. For SecMate onboarding,
also set a distinct `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`.

```powershell
uv run --frozen local-service-agent --live "What is the status of SR-1002?"
uv run --frozen local-service-agent-http --app-root . --port 7312
```

## Standalone five-tool path (Phase 1)

The separate `local-service-agent-five-tools` command reads only the twelve-record
`data/input/service-requests-v2.json`. The old three-tool CLI, six-record fixture
and v1 HTTP helper above remain compatibility paths. The five-tool command remains
standalone. Its separate shared-v2 HTTP binding is described below; no SecMate
registration exists. Current acceptance is recorded in
[Documents/Phase2_results.md](../Documents/Phase2_results.md).

Install the local entry point using this package's Python 3.12 environment:

```powershell
$env:UV_NO_ENV_FILE = '1'
uv sync --frozen --offline
.\.venv\Scripts\local-service-agent-five-tools.exe --help
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --check
```

Preserve an existing private `.env`. Configure `OPENROUTER_API_KEY`,
`OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free` and exactly
`ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true` privately. Environment values override
the app-local file; parent files are never searched. Settings are resolved once.
`LOCAL_SERVICE_AGENT_ADAPTER_TOKEN` is required by the five-tool HTTP adapter, not
for standalone inference; if configured it is included in known-secret echo
checks. Disable `LANGSMITH_TRACING`, `LANGCHAIN_TRACING_V2`, `LANGCHAIN_TRACING`.
`--check` performs no model request and does not establish provider availability.

Each command below is one independent live turn; running them consumes provider
calls. The assigned Phase 1 pack is capped at these five cases/ten model requests,
requires all offline gates first, and stops on the first failure or ambiguity.
Check the existing ledger before running; a new builder does not reset allowance.

```powershell
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use get_service_ticket to show fictional Harbor ticket SR-2001 and cite its source."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use filter_service_queue to find the fictional Harbor Facilities requests. Show accurate counts and truncation."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use list_overdue_tickets for fictional Harbor as of 2026-12-09T12:00:00Z and list the actual overdue IDs."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Use calculate_service_workload for fictional Harbor as of 2026-12-09T12:00:00Z and report each assignee's actual active load."
.\.venv\Scripts\local-service-agent-five-tools.exe --app-root . --live "Create a new local fictional Harbor workload digest as of 2026-12-09T12:00:00Z using write_service_digest. Cite the source and confirm its actual filename."
```

A missing-ID example, outside that pack and requiring its own allowance when live:
`local-service-agent-five-tools --app-root . --live "Look up fictional Harbor SR-9999."`
Offline tests exercise that missing-ID case without spending live allowance.

The five tools use strict local schemas: no arbitrary paths, content or external
operations. Queue terms use AND/casefold across ticket fields (including UTC
strings), exact trimmed/casefold category/assignee filters, and ID sorting. Pages
are 1–8 items; offsets 0–250; `truncated` includes earlier omitted items. Overdue
means active/known due/strictly earlier than explicit canonical UTC. At
2026-12-09T12:00:00Z the overdue order is SR-2001, SR-2009, SR-2002, SR-2008.
Active high/medium/low weights are 3/2/1; total 19. Closed contributes zero.
Priority counts describe all selected records; unknown-due counts describe active
records. Empty named assignees mean unrestricted; unknown names return NOT_FOUND.

Reports use shared pure calculations, at most twelve selected records and 16 KiB
content; oversized selections fail before creation. Host UUID Markdown names
are created exclusively in `data/output/five-tool-reports/`; CLI JSON receipts
are created separately in `data/output/five-tool-receipts/`. Collisions never retry
or overwrite. Receipts are capped at 128 KiB; captured model tool arguments at
16 KiB before dispatch. Partial files remain on I/O/close failure with uncertain creation
evidence. No automatic rollback. Report request intent is behavioral policy;
the filesystem boundary applies regardless of model behavior.

Execution permits at most one actual tool and two model requests, 4,000 input
characters, 8,000 answer characters, 30-second provider requests, 1,024 output
tokens and a 120-second dispatch deadline. No retry/fallback/streaming. Sync calls
already in progress remain owned until settlement; they cannot be forcibly
cancelled. `FiveToolServiceAgent` does not close an injected model; `execute_turn`
owns the provider. The provider is synchronous only. Standard callbacks flow
through the actual models/tools; observations are never inferred from answers.
Configured and observed identity are distinct; absent usage stays unavailable.

Input and report hashes cover raw bytes; answer hashes cover exact UTF-8 text.
Per-turn source IDs are opaque. Callback/resource evidence is producer-reported,
not independent attestation. Ordinary-directory/reparse/hardlink checks reject
redirected roots and sources. The operator must prevent concurrent hostile
filesystem replacement between path checks and file opens; this implementation
does not claim a Windows handle-based race-proof sandbox. Known configured
provider/token echoes fail before core evidence persistence/hashing; this is not
a general secret detector. Caller-installed callbacks remain trusted observers.

`src/local_service_agent/tool_manifest.json` is a pure restricted-schema proposal.
`service-policy-proposal.json` is unapproved and unbound; neither starts a listener.
Exit codes: 0 completed/check/help, 1 failed turn/receipt, 2 setup/argument error.

Run offline verification with no external network:

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m pytest -ra
uv lock --check --offline
uv pip check --python .venv/Scripts/python.exe
```

## Five-tool shared HTTP v2 binding (Phase 2)

The separate `local-service-agent-five-tools-http` command imports the unchanged
local `secmate-agent-runtime` package. `local-service-agent-http` remains legacy v1.
Install from this directory using the existing Python 3.12 environment:

```powershell
$env:UV_NO_ENV_FILE = '1'
C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline
.venv/Scripts/local-service-agent-five-tools-http.exe --help
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check
```

The HTTP command requires a private `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`: 1–4096
printable ASCII characters without whitespace, different from the provider key.
The operator must also choose a token distinct from other adapters. It resolves
one immutable app-local settings snapshot plus effective environment overrides.
Metadata/readiness/check/help perform no inference and write no report or receipt.
Missing provider key, exact consent, disabled tracing or safe filesystem data makes
metadata not ready. Readiness does not establish provider availability.

Only after a separately authorized operator lifecycle boundary, inspect port
ownership and deliberately start one numeric-loopback listener:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312
```

Phase 2 tests start only owned ephemeral listeners with mocked providers; no
persistent listener was started. The endpoints are authenticated `GET /v1/metadata`,
`POST /v1/runs`, `GET /v1/runs/{id}`, `POST /v1/runs/{id}/cancel`, with
`secmate-agent-http-v2` envelopes. Metadata advertises exactly the existing five
tool descriptors from `tool_manifest.json`, `service-five-tools-1` in agent_type,
and a fresh startup UUID. Changes/restarts require a fresh future connection check
and policy review. No registration, destination approval or policy approval is
established by this package.

HTTP receipts remain in memory, at most 32 without eviction. Same submission ID
and exact input returns the same run; changing input conflicts. Polling and terminal
cancellation never replay inference or file creation. A restart loses receipts and
does not grant replay. One execution slot remains owned until synchronous work and
actual provider closure settle. Cancellation observes completion; a 120-second
signal/deadline is not a forced execution kill. Failed cleanup retains UNKNOWN
ownership and its slot. Shutdown observes for ten seconds, then continues awaiting
owned work; a hung provider can delay process exit.

Core callback observations become bounded adapter-owned event/call/resource IDs;
provider call IDs are never wire identifiers. Captured JSON uses sorted keys,
ensure_ascii=True, compact separators, allow_nan=False (canonical-json-ascii-v1).
Answers use exact UTF-8. Source resources use service-data:requests-v2 with the
raw loaded input digest. Reports use service-report:<host-id> with the exact
successfully closed byte digest. Partial writes retain uncertain creates without
a successful hash. Semantic COLLISION/OUTPUT_ERROR is distinct from callback
completion. Source references and effects are producer-observed. Initialization
reads lack tool correlation, unknown usage/identity stays unavailable, and these
gaps are explicit. The shared wire supports only null observed identity/usage;
local standalone receipts retain richer local knowledge.

Phase 1's ten live model requests are exhausted. Do not rerun the live examples
without fresh finite human authorization. Phase 2 conformance is deterministic;
current native privilege blockers and the complete next-builder packet are in
[phase3.md](../Documents/phase3.md). Phase 3 is ineligible until Phase 2 is PASS.
