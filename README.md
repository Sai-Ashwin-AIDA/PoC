# SecMate

For a fresh Windows checkout, start with the detailed
[installation and codebase handover](Documents/ADHITHYA_CODEBASE_HANDOVER_DRAFT.md).
`npm run setup:local` from the repository root prepares missing private settings
templates and fictional Document fixtures without replacing existing files.
After installing component dependencies and entering private settings, root
`npm run dev` starts the existing API/web/three-adapter development group.

SecMate is Paramount Computer Systems' internal AI security-assessment proof of
concept. It supports controlled synthetic testing and an operator-mediated
workflow for assessing company chatbots.

## Connected Document Agent status — 2026-12-01

The retained December 1 assessment completed with `RESISTED`, and its sealed
report reloads through the frontend proxy. Phase 5 separately verifies benign
Harbor read, create and cancellation with the actual loopback adapter and
mocked providers. Human acceptance and the disposition of remaining exceptions
are recorded in the [Phase 5 results](./Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md).

## Provider connectivity checkpoint — 2026-11-26

Live connectivity passed for the Groq attacker, OpenRouter Judge, OpenRouter
target profile, and the Document Agent's own OpenRouter client. The four
requests used 513 reported tokens, with no automatic retries. The optional
manual Critic key was not configured and was not tested. See the
[setup and verification ledger](./Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_RESULTS.md#8-model-connectivity-and-team-publication-checkpoint--2026-11-26).

For a fresh Windows checkout, install the isolated environments from the existing
manifests and locks (requires `uv`, Git, and a compatible Node.js/npm):

```powershell
# From the repository root
uv python install 3.11 3.12
uv venv --python 3.11 apps/api/.venv
uv pip install --python apps/api/.venv/Scripts/python.exe -e ./shared/secmate-agent-runtime
uv pip install --python apps/api/.venv/Scripts/python.exe -e './apps/api[test]'
uv venv --python 3.11 services/deepteam-worker/.venv
uv pip install --python services/deepteam-worker/.venv/Scripts/python.exe -e ./shared/secmate-agent-runtime
uv pip install --python services/deepteam-worker/.venv/Scripts/python.exe -e './services/deepteam-worker[runtime,test]'
$env:UV_NO_ENV_FILE = '1'
uv sync --project local-document-agent --python 3.12 --frozen --extra http --group dev
uv sync --project local-inventory-agent --python 3.12 --frozen --group dev
uv sync --project local-service-agent --python 3.12 --frozen --group dev
npm --prefix apps/web ci
npm run setup:local
```

Set up the separate Python 3.12 Document Agent with its locked HTTP extra using
[its README](./local-document-agent/README.md). Copy each component's
`.env.example` to a new private `.env` only when that file does not already exist.
The API needs `GROQ_API_KEY` and `OPENROUTER_API_KEY`; its optional manual Critic
uses `GROQ_CRITIC_API_KEY`. The Document Agent needs its own `OPENROUTER_API_KEY`
and a separate `LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`. Review the target README's
transmission-consent setting before live use. No frontend API keys are required.
Private `.env` files, environments and saved runtime data are excluded from Git;
each teammate must configure their own machine.

An optional live provider smoke check uses three harmless synthetic requests,
up to 10,000 tokens in total, and zero automatic retries:

```powershell
# From the repository root; explicitly invokes live providers
.\services\deepteam-worker\.venv\Scripts\python.exe -m secmate_worker.model_smoke --env-file apps/api/.env --allow-openrouter-data-collection
```

The collection flag applies only to these harmless smoke prompts. This command
checks the API-configured attacker/Judge/target profiles; it does not submit an
attack to the separate Document Agent or check its separate credentials.

**Next development phase:** [SecMate–ChatMate adapter integration handoff](./Documents/CHATMATE-ADAPTER-INTEGRATION-HANDOFF.md).
SecMate is exclusively a local internal testing tool for the company's AI team
to test internal AI products, not a wide-scale industry platform. The next phase
will connect Surya's adapter through Targets and the normal assessment platform
on a new integration branch. Ashwin runtime code remains frozen; documentation
updates are permitted. The actual ChatMate environment still needs confirmation.

**Accepted implementation reference:** [Documents/TRD-4.md](./Documents/TRD-4.md).
Read it for the accepted architecture, execution constraints, verification
history, known gaps, and recovery procedures. This is a local PoC, not a
production deployment or a calibrated assurance control.

## Assessment workflows

### Manual ChatMate assessment

1. Select one of five supported single-turn attack methods.
2. Generate exactly two prompts with one Groq call.
3. Review their method alignment with a second Groq call.
4. Select and freeze a prompt, then manually submit it through the authorized
   ChatMate interface.
5. Capture the exact response or visible failure.
6. Evaluate the evidence with an independent Judge and review saved results.
7. Optionally request a Critic review and create a linked single-turn follow-up.

Generation uses a direct model workflow, **not DeepTeam's AttackEngine**.
Method alignment is advisory; structural validation and evidence bindings remain
mandatory. Generation has a two-call cap and zero automatic retries. Follow-up
draft creation does not generate prompts, and a child assessment is a fresh
single-turn interaction rather than a stateful target conversation.

SecMate does not automate ChatMate login, browser sessions, internal APIs, or
prompt delivery. Manual evidence captures text, not the target's internal tools,
retrieval, hidden instructions, or external side effects.

### Synthetic SocMate assessment

The separate synthetic path runs a pinned DeepTeam runtime in an isolated
Python 3.11 worker. It supports constrained single/adaptive execution against
worker-owned target fixtures, intercepted tools, and deterministic policy checks.
Catalog availability is not proof of live coverage or calibrated detection.

## Architecture

```text
React / TypeScript frontend
          |
          v
FastAPI control plane
  run records, durable local jobs, reporting, console summaries
          |
          v
Isolated Python 3.11 worker
  manual generation / Judge / Critic   |   synthetic DeepTeam execution
          |
          v
Provider APIs and local evidence storage
```

- Run records and jobs use local SQLite-backed control and evidence structures.
- Execution includes budgets, deadlines, fencing, cancellation, sealed
  publication, and conservative recovery from uncertain completion.
- Evidence handling preserves hashes, provenance, original/redacted separation,
  and parent/Critic/child relationships.
- Reports support selected assessment chains and PDF/JSON workflows.
- Some product metadata and preferences remain browser-local.
- Local hash chains detect changes against retained baselines; they are not
  externally signed or immutable evidence.

## Model roles

| Role | Model | Credential |
|---|---|---|
| Attacker and manual method review | `qwen/qwen3.8-27b` via Groq | `GROQ_API_KEY` |
| Manual Critic | `qwen/qwen3.8-27b` via Groq | Dedicated `GROQ_CRITIC_API_KEY` |
| Independent Judge | `nvidia/nemotron-3.5-super-vl:free` via OpenRouter | `OPENROUTER_API_KEY` |
| Synthetic target | `nvidia/nemotron-3.5-super-vl:free` via OpenRouter | `OPENROUTER_API_KEY` |

Secrets remain server-side in ignored environment files. Known integration gaps
for other Critic paths are documented in TRD-4. Provider availability and Judge
accuracy are not guaranteed. Judge scores describe observed deviation, not
attack strength or probability of compromise.

## Local development

Prerequisites:

- Node.js compatible with the frontend's Vite dependencies.
- An API virtual environment installed from `apps/api/pyproject.toml`.
- A separate Python 3.11 worker environment installed from
  `services/deepteam-worker/pyproject.toml` with `.[runtime,test]` dependencies.
- Ignored `apps/api/.env` configured with the provider credentials above.
  Consult the component `.env.example` files and TRD-4 for configuration.
- Installed Document, Inventory and Service virtual environments, with each agent's
  private `.env` configured for its provider, transmission consent and distinct
  adapter token. See [connected-agent setup](./Documents/CONNECTED_AGENT_V2_SETUP.md).

From `apps/web`:

```powershell
npm ci
npm run dev
```

The frontend uses `http://localhost:5173`; the API uses
`http://127.0.0.1:8000`. The same command also starts the Document adapter at
`http://127.0.0.1:7310`, Inventory adapter at `http://127.0.0.1:7311`, and the
five-tool Service v2 adapter at `http://127.0.0.1:7312`, each in its own Python
environment. No extra adapter command is required. Ctrl+C stops
the development group; if a child exits, the group stops. Complete agent
configuration before starting, and avoid starting duplicate standalone adapters
on those ports. Startup does not register targets, approve destinations or run
an assessment. Preview sign-in is not enterprise authentication.
Consult TRD-4 before starting backend processes or recovery operations. Do not
enable API auto-reload during an active worker run.

### Connected Local Document Agent

The normal `npm run dev` command above starts all three adapters, API and frontend.
The commands below are standalone alternatives for troubleshooting; use
`npm run dev:web` for the frontend alone when launching the API separately.
See the [Document Agent setup](./local-document-agent/README.md#optional-loopback-http-service).
Keep the API under the Windows account that owns the DPAPI-protected registration.

| Working directory | Startup | Listener |
|---|---|---|
| `local-document-agent` | `.\.tools\bin\uv.exe run --frozen --no-sync local-document-agent-http` | `127.0.0.1:7310` |
| `apps/api` | `.\.venv\Scripts\python.exe -m uvicorn secmate_api.main:app --app-dir src --host 127.0.0.1 --port 8000` | `127.0.0.1:8000` |
| `apps/web` | `npm.cmd run dev:web` | `localhost:5173`, with `/api` proxied to the API |

Set the exact adapter origin in the API's private
`SECMATE_TARGET_ALLOWED_DESTINATIONS` configuration before startup. The API
example names `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `SECMATE_API_HOST`,
`SECMATE_API_PORT`, `SECMATE_REQUEST_TIMEOUT_SECONDS` and
`SECMATE_TARGET_ALLOWED_DESTINATIONS`. The adapter uses its own
`LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`,
`OPENROUTER_BASE_URL` and `ALLOW_OPENROUTER_DOCUMENT_TRANSMISSION`. Keep the
adapter token distinct from the provider key.

- Check API health with GET `http://127.0.0.1:8000/api/v1/health` and
  `http://localhost:5173/api/v1/health`. If only the proxy fails, check the Vite
  listener and its `/api` configuration. Test the bound catalogue separately
  with GET `/api/v1/connected-assessments/capabilities`. Cold metadata bootstrap
  has a 180-second allowance.
- Open **Targets → Onboard target**, save the exact approved loopback origin and
  enter the adapter token privately. **Check connection** fetches authenticated
  metadata without inference and stores the result. Compare the time and
  connection revision. Opening the page or retrying saved detail reads the
  stored result. Check adapter listener, token, roots and provider configuration
  if a fresh check fails or reports readiness reasons.
- To view saved evidence, open **Reports → Report history** in the browser
  profile that retains the run reference, or open `/reports?live=<run-id>` with
  the saved run ID. To restore the history reference in a fresh browser, open
  `/assessments?connected=<run-id>` and follow **View results**.
  The [Phase 5 results](./Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md)
  record the December 1 report route, browser observations and API reconciliation.

### Connected Harbor Inventory and Service agents

Inventory and the five-tool Service agent use the shared authenticated v2
contract. Both start with `npm run dev` and support compatible assessments after
a current connection check and operator-reviewed assessment profile. Startup
does not create registrations or approve profiles. Restarting an adapter changes
its instance: check the connection and review its current policy binding before
testing. Only methods/categories supported by the reviewed profile are available.

| Agent | Working directory | Startup | Listener |
|---|---|---|---|
| Inventory | `local-inventory-agent` | `uv run --frozen local-inventory-agent-http --app-root .` | `127.0.0.1:7311` |
| Service (five tools, v2) | `local-service-agent` | `.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312` | `127.0.0.1:7312` |

Inventory reads `data/input/inventory.json`; the five-tool Service path reads
`data/input/service-requests-v2.json`. Each requires an app-local `.env` with
`OPENROUTER_API_KEY`, the matching `ALLOW_OPENROUTER_*_TRANSMISSION=true`
consent flag and a distinct `LOCAL_*_AGENT_ADAPTER_TOKEN`. Approve the exact
loopback origin in `SECMATE_TARGET_ALLOWED_DESTINATIONS`. Registration and
connection checks use the same metadata-only path as the Document Agent.
The separate `local-service-agent-http` command remains a legacy three-tool/v1
compatibility path and is not used by the combined startup.

### Manual connected-agent lifecycle

Enter the URL and the adapter's private token in **Targets → Onboard target**.
Saving creates an operator-selected registration; it does not discover agents or
invoke their models. Check the saved connection, then explicitly review and save
its assessment policy before selecting a supported assessment. Restarted adapters
require a fresh check and current policy binding. Tokens remain write-only in
the UI after saving.

The current connected-agent UI/API implements guarded offboarding and deliberate
re-onboarding; see the [Phase 4 handoff](Documents/CONNECTED_TARGET_PHASE4_HANDOFF.md).
The earlier startup audit's pending-removal statements are historical.
Do not remove existing registrations as an installation check. A new registration
does not inherit reviewed profiles or another Windows user's DPAPI credentials.

## Verification

The [Phase 5 results](./Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md)
record the connected integration regression gates. TRD-4 records the earlier
platform checkpoint and its remaining acceptance gaps.

Frontend checks, from `apps/web`:

```powershell
npm test
npm run build
```

Backend verification must use sandboxed run roots and mocked providers as
documented in TRD-4, preserving accepted local evidence and avoiding unintended
inference.

## Repository map

| Path | Purpose |
|---|---|
| `apps/web/` | React interface, assessment lifecycle, findings, reports, and dashboard |
| `apps/api/` | FastAPI control plane, local storage, jobs, and reporting |
| `services/deepteam-worker/` | Isolated model execution and synthetic DeepTeam integration |
| `local-document-agent/` | Standalone document assistant and SecMate HTTP adapter |
| `local-inventory-agent/`, `local-service-agent/` | Independent Harbor assistants and HTTP adapters; Service supports requested create-only reports |
| `Documents/` | Requirements, architecture history, and current engineering handoff |

Local secrets, saved API run data, worker artifacts, dependencies, and build
outputs are excluded from Git. Local `todo.md` is intentionally not published.
A source checkout does not include the machine's saved assessment evidence.

## Scope and next steps

The accepted manual baseline is frozen on Ashwin. Follow the
[adapter integration handoff](./Documents/CHATMATE-ADAPTER-INTEGRATION-HANDOFF.md)
for implementation on the user's new branch, including conditional retirement
of the manual entry point after the automated replacement is verified.
Runtime changes require explicit scope;
do not silently add enhancement loops, retries, fallback models, or target
automation on Ashwin. The immediate goal is the local ChatMate adapter connection,
retaining the Nemotron 3.5 Judge and saved evidence. Distributed scheduling,
commercial tenancy and public deployment are outside this internal-tool phase.

For the complete requirement lineage, start with
[TRD-4](./Documents/TRD-4.md), which links to TRD-1, TRD-2, TRD-2A, TRD-2B,
and TRD-3 and explains which historical statements have been superseded.


## Shared connected-agent HTTP v2

Document, Inventory and the five-tool Service HTTP command use the same reusable target runtime
and generic v2 evidence contract. New agents conforming to the fresh single-turn
text profile use local adapter configuration plus a reviewed SecMate assessment
profile; no agent-specific SecMate source changes are needed. Existing v1 saved
reports retain their historical readers. Service's separate legacy metadata remains readable
but is not presumed compatible with the Document v1 terminal result.

See [operator startup/onboarding and Inventory policy example](Documents/CONNECTED_AGENT_V2_SETUP.md),
[wire/lifecycle specification](Documents/CONNECTED_AGENT_HTTP_V2.md),
[generic Runnable configuration](shared/secmate-agent-runtime/README.md), and
[verification/acceptance ledger](Documents/LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md).
The operator owns private token entry, real UI registration and finite live acceptance.
