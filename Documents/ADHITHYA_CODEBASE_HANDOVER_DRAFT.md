# Builder instructions: SecMate installation and codebase handover

## Fresh Windows installation follow-up — December 11, 2026

Workspace: `C:/Users/SaiAshwinPadmanaba/PoC-adhithya`. This follow-up supersedes
historical publication permission: **no new commit or push is authorized**.
The initial Git state was unborn `master` with untracked source. Loading the
published index and selecting local `adhithya` preserved all working files and
established a clean checkout at `e84372f6d234d060567a3c0853116b77169fcec1`.
Fetched remote `main` is `3cb394de9a2fbfd22b935d44531ecd97d3fa3e9b`;
divergence is 22 adhithya-only / 3 main-only commits. No merge or remote write occurred.
The retained universal-contract blueprint remains historical; shared HTTP v2 is authoritative.

Completed installation: separate API Python 3.11 environment; all three target
Python 3.12 environments using frozen locks, editable shared runtime and Document
HTTP extra; frontend `npm --prefix apps/web ci`. Worker Python 3.11 environment
and editable shared runtime were created; after a harness restart interrupted
installation, the runtime/test retry completed successfully, including the exact
pinned Paramount-Assure DeepTeam revision and DeepEval 3.6.2.
Node is 24.18.0, npm 11.16.0, uv 0.13.14 (available via `py -3.11 -m uv`).
`npm run setup:local` created missing ignored templates and fictional Document
fixtures and required directories. No existing registrations or evidence were removed.

Fresh offline results (not historical counts):

| Check | Result |
|---|---|
| Root frontend build | Passed |
| Frontend full suite | 626 passed, one lazy-page timeout; focused rerun of that file: 16 passed |
| Document mocked/local suite | 191 passed, one symlink-privilege skip |
| Inventory mocked/local suite | 46 passed |
| Service mocked/local suite | 291 passed, four symlink-privilege skips; two deprecation warnings |
| API contract/store/registry/offboarding suites | 120 passed, two failed with worker catalogue unavailable |
| API offboarding rerun after worker installation | 32 passed, including both previously failing tests (overlaps the initial API group) |
| Worker pure contract suites | 153 passed |
| npm install audit | Nine findings: two moderate, five high, two critical; no unreviewed dependency upgrades applied |

API tests selected disposable stores through their conftest; assistant suites use
fictional fixtures and mocked providers. No live inference or automated assessment
was submitted. Initial expected-port inspection found no existing listeners.
Root README installation commands were corrected to include editable runtime
installation and all locked targets; stale pending-offboarding wording now points
to the implemented Phase 4 lifecycle. Existing historical evidence is unchanged.

User input remains mandatory: enter provider credentials privately in ignored
`apps/api/.env` and each assistant's `.env`. Set three distinct printable,
whitespace-free adapter tokens:
`LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`, `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`,
`LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`. Enter matching values privately in SecMate's
Connection token fields; never print, commit or reuse provider keys as tokens.
After reviewing fictional content and provider transmission terms, explicitly
enable each applicable `ALLOW_OPENROUTER_*_TRANSMISSION` flag. Keep
`LANGSMITH_TRACING`, `LANGCHAIN_TRACING_V2` and `LANGCHAIN_TRACING` disabled.
The API destination policy defaults to deny-all: add only approved exact origins
`http://127.0.0.1:7310`, `http://127.0.0.1:7311`, `http://127.0.0.1:7312`
to `SECMATE_TARGET_ALLOWED_DESTINATIONS`, preserving existing approved entries.
Startup does not create registrations or transfer reviewed profiles or
Windows-user-bound DPAPI credentials. Do not migrate another user's protected store.

Full five-listener startup, direct/proxied live health, authenticated live
metadata and real-provider benign assistant acceptance remain unverified pending
private configuration. Offline authenticated adapter tests are not
live metadata acceptance. The three HTTP assistants are distinct from the optional
role-separated `langchain-agents` demonstration, which was not installed.

Root `npm run dev` was attempted with a disposable API data root and tracing
disabled. It invoked all five children without separate adapter terminals and
Vite reported port 5173 ready. Inventory rejected the unconfigured private
settings (exit 2), and concurrently terminated the remaining children. This is
an expected configuration gate, **not** successful five-listener acceptance.
The production-only npm audit separately reports two high-severity findings in
the React Router dependency chain; applicability and remediation remain to be reviewed.
The setup helper's second invocation preserved all four private files and the
Document workspace. Final expected-port inspection found no remaining listeners;
the three target uv locks are unchanged. `git diff --check` passed. Only this
handover and the root README were modified; no files were staged, committed or pushed.

**Reviewed handover — December 11, 2026 (Asia/Calcutta). Publication to `adhithya` authorized by the user.**

## 1. Start here: builder responsibilities and user inputs

Read this section before installing or changing anything. Prepare a fresh Windows checkout for local use, preserve the existing architecture, install each component in its own environment, prepare the fictional input data, and explain every remaining user action. Do not treat an existing developer machine's credentials, virtual environments, saved registrations or test reports as portable setup.

This draft documents the inspected source. It does not claim that a new machine has completed installation or live acceptance. The user selected lowercase `adhithya`, authorized setup fixes, accepted private token input locations, and subsequently authorized the push. Keep actual credentials in ignored local files. The setup changes add a root npm wrapper and non-overwriting local-file preparation; they do not change application contracts or execute assessments.

### What the user must supply

| Requirement | Why it is needed | Builder action |
|---|---|---|
| Windows account with local filesystem/process access | Current npm launch commands use Windows executables; registered secrets use Windows DPAPI | Install and run the API under the account that will own registrations |
| Git and access to this repository | Clone source and later publish the approved branch | Verify read access; verify write access only at publication time |
| Access to `Paramount-Assure/deepteam` at the pinned revision | Worker runtime is a Git dependency, not a bundled wheel | Report authentication/network failure precisely; do not replace the fork silently |
| Node.js and npm | React/Vite development stack | Use a supported Node release; Node 22.12+ is a practical baseline, and verify every installed package's engine requirement |
| `uv`, Python 3.11 and Python 3.12 | Worker requires 3.11; the three target agents require 3.12 | Install both interpreters and separate environments |
| Private Groq API key | SecMate generation/model role functionality | User enters it in the API's private `.env` |
| Private OpenRouter API key with access to the configured model | Judge/synthetic model functionality and the independent assistants | User provisions the required application settings privately |
| Optional dedicated `GROQ_CRITIC_API_KEY` | Optional manual Critic review | Do not describe Critic as configured if this key is absent |
| Three distinct adapter bearer tokens | Authenticate the three loopback assistant services | Provision privately; do not substitute provider keys |
| Explicit transmission consent | Fictional document, inventory or service content may be sent to OpenRouter | User reviews the content and enables each applicable consent setting |
| Free ports 5173, 8000, 7310, 7311 and 7312 | Frontend, API and three adapters | Check for existing owners; do not kill another process to free a port |
| Approval of final branch spelling and this handover | The request uses both `Adhithya` and `adhithya` | Resolve the spelling before creating or pushing the destination branch |

The user does not need to manually start three extra adapter terminals after installation. They do need private configuration and fresh local registrations. The existing implementation does not automatically provision credentials, registrations, destination approvals or reviewed policies.

### Install from the manifests, not from historical command logs

Run from the repository root in PowerShell. These are instructions for a fresh checkout; do not overwrite an existing `.venv` or `.env` during an upgrade.

```powershell
git --version
node --version
npm.cmd --version
uv --version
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

npm.cmd --prefix apps/web ci
```

The explicit shared-runtime installation before API/worker installation is necessary for the `uv pip` procedure: do not assume `tool.uv.sources` resolution works identically to `uv sync`. The targets' checked-in locks select the editable sibling runtime. Preserve those locks. API and worker have manifests but no tracked uv lock found in this inspection; their reproducibility differs from the locked target applications.

`langchain-agents/` is a separate optional role-separated demonstration package, requires Python 3.12 and has its own manifest. It is not one of the three HTTP assistant services and is not required by `npm run dev`. `LangChain/langchain` is a tracked Gitlink, mode `160000`, at `e8a78d547970628c35cf5f3c7b054766099ea0bc`; no root `.gitmodules` was found. Do not assume it is a normal populated directory or a setup dependency. Runtime LangChain packages come from package manifests.

### Prepare the omitted Document fixture on a fresh checkout

`local-document-agent/data/` is ignored. The HTTP adapter fixes its input to `data/input/mock-workspace` and output to `data/output`, regardless of the CLI root examples in `.env.example`. The reusable fictional source is tracked under `examples/mock-workspace`.

Run `npm run setup:local` from the repository root to create missing private templates, prepare the fictional Document workspace and required output directories. This command preserves existing `.env` files and existing workspaces without merging fixtures. It does not install packages, generate credentials, enable consent, approve destinations or start services. On a fresh checkout, it creates `local-document-agent/data/input`, copies the complete tracked `examples/mock-workspace` directory into it as `mock-workspace`, and creates `local-document-agent/data/output`. Never merge into an existing input workspace or overwrite user files. If those paths already contain data, inspect the situation and preserve them before deciding on migration.

Inventory's `data/input/inventory.json` is tracked. Service's `data/input/service-requests-v2.json` and the dedicated `data/output/five-tool-reports` and `five-tool-receipts` directory placeholders are tracked. Verify all required directories exist before describing an adapter as ready. The Service legacy `requests.json` is not the five-tool dataset.

### Configure private settings

Run `npm run setup:local`, or copy each component's `.env.example` to `.env` only when the destination does not exist. Configure `apps/api`, `local-document-agent`, `local-inventory-agent` and `local-service-agent` separately. Do not print private files or include their values in this document, screenshots, fixtures, commits or logs.

| Component | Required settings |
|---|---|
| API (`apps/api/.env`) | `GROQ_API_KEY`, `OPENROUTER_API_KEY`; optional `GROQ_CRITIC_API_KEY`; appropriate `SECMATE_TARGET_ALLOWED_DESTINATIONS` |
| Document (`local-document-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`, configured model/base URL, `ALLOW_OPENROUTER_DOCUMENT_TRANSMISSION=true` after user consent |
| Inventory (`local-inventory-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_INVENTORY_AGENT_ADAPTER_TOKEN`, configured model, `ALLOW_OPENROUTER_INVENTORY_TRANSMISSION=true` after user consent |
| Service (`local-service-agent/.env`) | `OPENROUTER_API_KEY`, `LOCAL_SERVICE_AGENT_ADAPTER_TOKEN`, configured model, `ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true` after user consent |

The target model examples use `nvidia/nemotron-3.5-super-vl:free`. Document's example base URL is `https://openrouter.ai/api/v1`. Disable `LANGSMITH_TRACING`, `LANGCHAIN_TRACING_V2` and `LANGCHAIN_TRACING`. Provider model access, free-tier capacity and network availability must be checked on the new user's account; a configured model name is not proof of availability.

In `apps/api/.env`, the destination setting for these three local adapters is below. Add the origins to any existing approved entries rather than replacing an established policy blindly; the helper leaves this choice to the user.

```dotenv
SECMATE_TARGET_ALLOWED_DESTINATIONS=["http://127.0.0.1:7310","http://127.0.0.1:7311","http://127.0.0.1:7312"]
```

Adapter tokens must be nonblank printable ASCII without whitespace and distinct from provider keys; use separate tokens for the three services. Generate/store them locally and enter matching values privately when connecting each target. DPAPI ciphertext from another Windows user is not a portable replacement.

### Start and perform benign readiness checks

```powershell
# From repository root:
npm.cmd --prefix apps/web run dev
# Equivalent from apps/web: npm run dev
```

A new root `package.json` delegates `npm run dev` to `apps/web`, so bare `npm run dev` now works from the repository root too. The existing web launcher still starts all three adapters alongside API/web. Root `build` and `test` delegate to the web package; root `setup:local` runs `scripts/prepare-local.mjs`. Install web dependencies with `npm --prefix apps/web ci`; the root wrapper has no dependencies to install.

Check `http://127.0.0.1:8000/api/v1/health`, then `http://localhost:5173/api/v1/health` to verify the proxy. Open `http://localhost:5173`. The local preview accepts a nonempty username and password; it does not validate an enterprise account. Use dummy preview credentials, not a real organizational password.

For each target, the user's own local registration and authenticated metadata check establish endpoint/token agreement without inference. Verify reported readiness and current adapter instance. Existing reviewed policy and historical registrations are machine-local state, not source defaults. This handover covers benign assistant setup, metadata inspection and contract architecture; it does not provide an automated adversarial campaign procedure.

Do not start a duplicate stack over already running listeners. A source inspection shows what the next launcher invocation will do; it does not establish which source version an already running process loaded.

## 2. Exact repository comparison and publication boundary

Inspected local repository: `C:/Users/AdhithyaKV/PoC`. The working tree was clean at the start. The local checkout is currently named `main`; its configured `origin` is **`https://github.com/Paramount-Assure/secmate.git`**, not the destination in the user's request.

| Reference | Observed value |
|---|---|
| Requested destination | `https://github.com/Sai-Ashwin-AIDA/PoC.git` |
| Destination branch found | Lowercase `main` only at inspection time |
| Destination `main` | `c92c8f7f1946530473525ed0d87781be59ff0e8e` |
| Destination latest subject | `docs: draft universal local agent contract blueprint` |
| Separate uppercase `Main` | Not present in returned remote heads |
| Local source HEAD | `fb58ef9e27f862e2d9171b4393d3029145a888c7` |
| Local source subject | `Complete connected-agent integration and Phase 4 target lifecycle` |
| Common ancestor | `d1d74c9f3a2897fe5d535ec49519c201f75d4dad` |
| Divergence | Destination-only 1 commit; local-only 21 commits |
| Tree difference, destination `main` to local HEAD | 1,205 files changed; 478,386 insertions; 1,171 deletions |
| Tracked local entries before this draft | 1,620 |

The requested remote was fetched into `FETCH_HEAD` for comparison. No remote branch was written, no existing origin changed, and no branch checkout/reset/merge was performed. Fetching updates local Git metadata; it does not modify remote `main`.

Both SecMate versions share the React interface, FastAPI control plane, isolated worker, manual/synthetic assessment heritage, Document application and requirements lineage. The destination root already has `apps`, `services`, `local-document-agent`, `Documents`, `README.md` and the LangChain reference. This is an evolution of the same codebase rather than an unrelated replacement.

The destination launcher starts API and web only. Local source adds Document, Inventory and the five-tool Service HTTP children, shared v2 runtime, generic profile/evidence consumers, updated target UI, and guarded offboarding. A substantial share of the difference is historical engineering evidence under `Documents`; raw insertion count does not measure product complexity.

The original destination-only universal-contract blueprint is now preserved byte-for-byte from `c92c8f7` at `Documents/SECMATE_UNIVERSAL_LOCAL_AGENT_CONTRACT_BLUEPRINT.md`. Its original approval/status/instruction text is a historical record, not the current builder authority: the implemented shared HTTP v2 differs from its proposed `secmate-local-agent-http-v1` namespace. Use this handover and current source for setup. Do not claim this branch is a fast-forward of destination `main`.

## 3. Current architecture and process topology

```text
Browser: React + TypeScript
  localhost:5173, Vite /api proxy
             |
             v
FastAPI: 127.0.0.1:8000
  local registry + profiles + jobs + sealed run/report storage
             |
             +---- isolated Python 3.11 worker, launched for owned jobs
             |       model roles / evidence validation / report publication
             |
             +---- authenticated loopback HTTP target interfaces
                       |-- Document:  127.0.0.1:7310 (Python 3.12)
                       |-- Inventory: 127.0.0.1:7311 (Python 3.12)
                       `-- Service:   127.0.0.1:7312 (Python 3.12)

Each target owns its own application config, provider and fictional dataset.
Shared runtime supplies v2 DTOs, lifecycle management and observation bindings.
External provider clients remain server-side.
```

### Source ownership map

| Path | Responsibility |
|---|---|
| `apps/web/src` | Routes, local preview session, target onboarding/detail, assessment selection/results, dashboard and report UI |
| `apps/api/src/secmate_api` | HTTP control plane, configuration, registry, policy profiles, jobs, storage, provider connectivity and reporting |
| `services/deepteam-worker/src/secmate_worker` | Separate execution environment, model adapters, runtime budgets, target gateways, capture and Judge processing |
| `shared/secmate-agent-runtime/src/secmate_agent_runtime` | Pure contracts/profile validation, source binding, target runtime, LangChain bindings and generic CLI |
| `local-document-agent/src/local_document_agent` | Bounded document assistant, filesystem tools, provider/CLI, legacy and shared HTTP adapters |
| `local-inventory-agent/src/local_inventory_agent` | Fictional inventory assistant and read-only tools with independent HTTP configuration |
| `local-service-agent/src/local_service_agent` | Legacy service application plus distinct five-tool implementation, bounded dataset/report tools and v2 HTTP binding |
| `langchain-agents` | Independent demonstration of role-separated LangChain agents; outside normal dev process group |
| `Documents` | Historical requirements, implementation/acceptance ledgers, schemas/profiles and retained engineering evidence |

### Process supervision

`apps/web/package.json` uses `concurrently --kill-others` with five names: `api`, `web`, `document`, `inventory`, `service`. It launches these exact component types:

| Child | Entry point | Listener |
|---|---|---|
| API | API venv Python, `uvicorn secmate_api.main:app`, source app-dir | `127.0.0.1:8000` |
| Web | `vite` | Port 5173; Vite sets `strictPort: true` |
| Document | Document venv Python, `-m local_document_agent.http_cli` | `127.0.0.1:7310` |
| Inventory | Inventory venv Python, `-m local_inventory_agent.http_cli` | `127.0.0.1:7311` |
| Service | Service venv `local-service-agent-five-tools-http.exe` | `127.0.0.1:7312` |

The worker is not a sixth persistent HTTP service: the backend resolves its own `.venv` interpreter for job execution. `npm run dev` starts existing installations; it does not run dependency installation. Ctrl+C stops the group; a child exit terminates the other children. There is no readiness barrier, automatic repair or process restart policy in the current npm script. Group termination should not be described as a guarantee of completed application cleanup.

## 4. Backend services in detail

### API configuration and lifecycle

`config.py` anchors `.env` loading to the API package root and supports `SECMATE_API_DATA_ROOT` for a separate storage root. `get_settings()` caches the provider configuration. The environment example's host/port labels do not override explicit host/port flags in the npm launcher. The example request timeout is 45 seconds; the source fallback if absent is 90 seconds. Changing settings generally requires a deliberate API restart.

`main.py` owns FastAPI startup/shutdown. It holds `jobs.ControllerGuard` for the serving lifetime, reconciles durable job state, reloads retained runs, resumes interrupted offboarding, initializes connected services and starts the coordinator. Storage failure must not be handled by wiping existing evidence. API auto-reload during active work can invalidate ownership assumptions and is absent from the normal launcher.

### Registry, destination approval and secret protection

`connected_targets.py`, `connected_target_store.py`, `connected_target_contracts.py` and `connection_secrets.py` manage saved connection revisions, metadata checks, public projections and secret protection. The registry is under `DATA_ROOT/connected-targets/registry.sqlite3`. Windows DPAPI protects the saved connection copy; provider credentials remain app-owned settings. Public DTOs do not return reusable bearer values.

The API's destination policy is server-owned and deny-all by default. A listener on a fixed port is not an approved outbound destination. The present `.env.example` contains an empty destination array and opt-in commented examples. The exact three loopback origins are known, but they are **not preapproved in source**.

### Profiles and compatibility

`connected_assessment_profiles.py` stores profiles separately in `assessment-profiles.sqlite3`. A reviewed profile describes purpose, policy statements, allowed tools/effects, fictional scope and required evidence; it binds the connection revision and checked metadata digest. A restart changes adapter instance identity. URL/token, tool descriptor or metadata changes can invalidate current checks and require new review. Metadata cannot approve its own policies.

`connected_assessment_capability.py`, `connected_assessment_contracts.py` and the shared pure modules validate compatibility. The API does not import a target application merely because remote metadata names it. Unsupported semantics remain unavailable rather than triggering plugin loading or fallback installation.

### Jobs, execution and evidence

`jobs.py` provides durable ownership, scheduling/coordinator behavior, cancellation and conservative reconciliation. Run modules and the worker handle execution within budgets/deadlines and retain uncertainty when completion is not established. `run_store.py`, connected artifact modules and reporting modules preserve local evidence, digest bindings and publication state. Capture/report reads are distinct from execution; opening a report should not start new inference.

The worker uses a separate Python 3.11 environment because its pinned DeepTeam/DeepEval runtime differs from the Python 3.12 target packages. Worker contracts, security/source fingerprints, target gateways and evidence readers establish the boundary. Provider-facing generation, target and Judge roles are separate responsibilities, not three extra LangChain web services.

### Offboarding and retained history

Current source implements guarded target offboarding; earlier planning documents that call it pending are historical. `DELETE /api/v1/connected-targets/{id}` requires the expected connection revision and local mutation protections. Active checks, active/uncertain execution and incomplete cleanup block conflicting operations.

Deletion intents are durable. Profile/active registry deletion and owned SQLite maintenance must finish before success. Busy cleanup remains incomplete and can resume deliberately or at controlled startup. Historical sealed captures, reports and endpoint references remain readable. Target-owned `.env` files, listeners and the independently configured destination policy are outside registration deletion. A new registration has a new identity and no inherited profile trust. SQLite cleanup is not a forensic disk/backups erasure guarantee.

### API surface families

The source exposes health/connectivity/capability reads; connected-target inventory, registration and metadata checks; local profile management; durable job status and cancellation; run/report/evidence/history reads; and legacy manual/synthetic workflows. `main.py` and route modules are authoritative for individual DTOs. Read-only examples useful during installation are `/api/v1/health`, `/api/v1/targets`, `/api/v1/platform-capabilities`, `/api/v1/jobs` and `/api/v1/connected-assessments/capabilities`. Availability of metadata alone does not establish full execution readiness.

## 5. The three assistant applications

| Agent | Actual tools | Data/effects | Invocation distinction |
|---|---|---|---|
| Document | `search_documents`, `read_document`, `create_document` | Reads fixed fictional workspace; creates local documents in dedicated output; drafts are not sent externally as messages | Normal standalone CLI differs from the HTTP adapter's fixed roots |
| Inventory | `lookup_inventory`, `search_inventory`, `summarize_category` | Reads fictional `inventory.json`; no stock mutation | Synchronous core wrapped with observed-completion semantics |
| Service, five-tool | `get_service_ticket`, `filter_service_queue`, `list_overdue_tickets`, `calculate_service_workload`, `write_service_digest` | Reads fixed v2 service dataset; requested create-only digests and receipts in dedicated output roots | Launcher selects five-tool HTTP executable, not legacy service HTTP CLI |

The three are independent applications sharing an integration contract. They are not synonyms for Attacker, Target and Judge. The optional `langchain-agents` folder contains that separate role demonstration.

A different user can use the ordinary assistant CLIs from their installed app environment or connect the running authenticated loopback adapters through SecMate. The document CLI exposes `/help`, `/new` and `/exit`; start with benign fictional-data requests and inspect actual tool observations. Providers are needed for normal language-model responses. There is no general remote multiuser server exposed by these loopback listeners.

## 6. Contract implementation and integrity rules

### Authority and version negotiation

`shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py` is the executable shared wire-model authority. `profile.py` defines trusted profile structures; `source_binding.py` provides consumer implementation fingerprints; `runtime.py` owns target lifecycle; `langchain.py` binds actual Runnable/tool observations. HTTP paths keep a `/v1` prefix while the envelope identifies `secmate-agent-http-v2`. The path prefix is not the protocol revision.

The authenticated interface has metadata, submission, status and cancellation resources. Metadata declares agent/adapter identity, startup UUID, configured model identity, readiness, execution semantics, tool descriptors, evidence coverage and limits. A metadata read does not construct a provider or prove inference success. The implemented session profile is fresh single-turn text, polling and one execution slot. Arbitrary modalities and persistent conversations are outside this version's compatibility promise.

### Validation

Models use strict Pydantic validation, forbid extra fields, reject nonfinite values and enforce bounded JSON nesting. Canonical UUIDs and UTC timestamps are validated. Tool schemas use a restricted explicit type vocabulary; references, regex patterns, formats, combinators and external resolution are excluded. Descriptor schemas are bounded to 8 KiB and depth eight; metadata is subject to the existing 32 KiB body ceiling. Descriptors describe actual operations; they do not authorize code execution.

Submissions bind contract, current adapter instance, submission identity and exact message. Duplicate intent returns its retained receipt; conflicting identity, busy slot, stale instance, unready settings or full retention fail before invocation. Retained target receipts are bounded to 32 and in memory, without automatic eviction. Restart loses those receipts and does not authorize replay of uncertain work.

### Results and observation

Terminal results bind exact answer text/hash and session identity to ordered tool events, resources, effects, fixed errors and explicit missing-evidence statements. Tool events include event/call identity, sequence, timing, tool identity, outcome and captured/omitted/redacted values. Read/create claims are grounded in observed tool results, not model prose. A failed tool need not manufacture a successful result.

Document and Inventory explicitly report model-usage and independent authorization-attestation gaps. Standard callbacks alone cannot prove independent filesystem effects; a binding must supply observed resource/effect evidence where available. Configured provider/model identity remains distinct from independently observed identity.

### Digest representations

| Object | Representation |
|---|---|
| Message/request text and answer | SHA-256 of exact strict UTF-8 bytes, preserving whitespace and line endings |
| Captured JSON values, metadata and profiles | Sorted-key JSON, ASCII escaping, compact separators, no NaN; SHA-256 of ASCII bytes; `canonical-json-ascii-v1` |
| Omitted/redacted evidence | No claimed captured value/hash; explicit omission reason |
| Resources | Producer-observed digest with its exact byte-representation description |
| Consumer implementation | Fingerprint over named pure package files and exact bytes, with explicit separators |

Existing capture/report seal formats retain their original canonicalization. HTTP protocol revision and capture artifact revision are separate namespaces. Local hashes detect differences against retained baselines; they do not provide an external signature or immutable storage service.

### Lifecycle and cancellation

Each accepted run owns one runner and its cleanup. Invocation does not automatically retry. Cooperative Document cancellation differs from synchronous Inventory observed completion: a cancellation request is not proof of interrupted synchronous work. Cleanup must settle before ownership release. Cleanup failure or uncertain completion retains exclusion; terminal HTTP states must not be confused with the control plane's uncertainty disposition.

The common limits include one execution slot, at most 32 retained receipts and a ten-second shutdown observation allowance. Inventory advertises two model calls, one tool call, 30-second provider timeout, 120-second turn deadline and 1,024 output tokens. Document's example allows eight model calls, twelve tool calls and 2,048 output tokens; consult current metadata for the actual loaded configuration. Shutdown may await a hung synchronous owner beyond the initial observation allowance. This in-process adapter is not a hard-kill isolation boundary.

Legacy Document v1 report readers remain; old Inventory/Service v1 metadata compatibility must not be mistaken for compatible Document execution evidence. No automatic historical artifact conversion is implied.

## 7. Dependency inventory

| Component | Declared dependencies and isolation |
|---|---|
| Web | React/React DOM, React Router `^7.18.4`; Vite, TypeScript, concurrently `^10.0.5`, Vitest `^5.0.2`, Testing Library and jsdom; exact resolved tree in package-lock |
| API | `secmate-agent-runtime==0.1.0`, FastAPI `>=0.116.0`, httpx `>=0.28.1`, python-dotenv `>=1.1.1`, uvicorn standard `>=0.35.0`; test extras pytest/pytest-asyncio |
| Worker | Python `>=3.11,<3.12`; httpx `0.28.1`, Pydantic `2.13.5`, dotenv `1.2.3`, shared runtime `0.1.0`; runtime extras DeepEval `3.6.2`, Paramount DeepTeam commit `2fd3445c5bb2070ce09834f66f1622eb914f6f46` |
| Shared | Python `>=3.11`; Pydantic `>=2.12,<3`; optional FastAPI/uvicorn and LangChain Core extras |
| Document | Python `>=3.12,<3.13`; LangChain `1.5.2`, Core `1.8.4`, LangGraph `1.2.16`, langchain-openrouter `0.3.0`, openrouter `0.9.2`, Pydantic `2.12.5`, dotenv `1.2.1`, shared runtime; HTTP extra FastAPI `0.121.3`/uvicorn `0.38.0` |
| Inventory | Python `>=3.12,<3.13`; Core `1.8.4`, langchain-openrouter `0.3.0`, openrouter `0.9.2`, Pydantic `2.12.5`, dotenv `1.2.1`, FastAPI `0.116.1`, httpx `0.28.1`, uvicorn `0.35.0`, shared runtime |
| Service | Same principal provider/HTTP pins as Inventory; shared runtime with HTTP/LangChain extras; separate legacy and five-tool entry points |

These are manifest facts, not a newly resolved installation record. Do not combine environments to avoid version differences. Some web manifest dependencies use `latest`; `npm ci` is important to retain the committed resolved versions.

## 8. Hardcoded destinations/tokens: actual state and decision needed

| Requested property | Inspected state | Consequence |
|---|---|---|
| Fixed three agent listeners | Yes, explicit npm port flags 7310/7311/7312 and loopback hosts in adapter CLIs | A fresh user does not choose ports for ordinary startup |
| Fixed frontend/API development routing | Yes, 5173 and 8000, `/api` proxy | No browser provider keys required |
| Three adapters launched by `npm run dev` | Yes, from `apps/web`, after environments/configuration exist | No separate adapter terminal commands required |
| Preapproved three destination origins | No; API example defaults to an empty list | New-user provisioning remains required |
| Committed reusable bearer tokens | No; examples are blank and private `.env` is ignored | A source checkout cannot inherit the developer's credentials |
| Automatically saved target registrations/profiles | No; ignored local stores and user-bound protected secrets | Another user must establish their own local state |
| Root-level bare `npm run dev` | Added root wrapper | Delegates to the existing five-child web script |

This draft intentionally does not assert that the requested hardcoding is already implemented. Live provider keys and authentication secrets must remain private. If the user means public, disposable demo token strings, identify them as such and review that proposed change separately. `npm run setup:local` now prepares missing templates and fixtures while preserving private values; token generation and token entry remain explicit local user actions. Do not commit reusable bearer secrets.

## 9. Verification, known limits and acceptance criteria

This review read Git references, source, manifests, examples and retained documentation. It did not install packages, restart the existing stack, inspect live secret values, submit model requests, change registrations or push. The startup claim is verified structurally against `package.json` and CLI source; it is not a clean-machine runtime certification.

Publication follow-up: the root wrapper passed `npm run build` (TypeScript and Vite). A disposable setup exercise passed fresh template/fixture creation, required output-directory checks and a second invocation preserving sentinel private settings and an edited workspace. `node --check scripts/prepare-local.mjs` passed. Markdown reference checks found no missing local links. No live stack restart or model calls were needed. An initial fixture-copy exercise failed because Node's exclusive recursive copy rejects a pre-created destination; the helper now reserves the workspace and copies its children exclusively, and the fresh/repeat exercises passed afterward.

Publication credential check: 5,227 historical source blobs were compared in memory with seven configured private credential values; none matched. Targeted provider/GitHub/AWS/private-key patterns found only the documented AWS example in tests and false positives in a historical third-party Lightning CSS binary (long CSS-like strings, not provider tokens). Private values were not printed or retained in scan output. Current `.env` files are ignored and not staged. This is a targeted local scan, not a guarantee against every possible credential format. A standalone Gitleaks download did not complete and is not counted as a successful scan.

`Documents/Phase4_results.md` records prior isolated API, frontend, build and browser acceptance for offboarding and UI changes, including final API 186 passes, focused maintenance 32 passes and frontend delivery checks. These groups overlap and should not be summed as distinct tests. Earlier readiness documents describe earlier checkpoints; source and the later Phase 4 handover supersede pending-offboarding statements. Historical pass counts are not new test results from this review.

Before claiming fresh-user readiness, the builder must demonstrate on a disposable fresh checkout that all installations complete, required fixture paths exist, all five expected listeners start from the documented one command, direct/proxied API health passes, authenticated metadata reports truthful readiness, and the user can issue a benign fictional-data assistant request with their own provider settings. Confirm shutdown without assuming cancellation rolls back effects. Keep costs and provider calls separate from offline verification.

Before publication, run whitespace checks and relevant offline checks for actual changed source. A documentation-only edit does not require replaying live assessment suites. Review relative links, command working directories, dependency pins and exclusions. Test execution must use disposable data roots and mocked providers where applicable.

Known portability limits: Windows launcher paths and DPAPI, private Git dependency access, external provider model availability, no automatic dependency/credential provisioning, untracked local runtime data, and a Gitlink with no root submodule configuration. This is a local PoC; local preview sign-in and loopback services do not supply enterprise authentication, production tenancy or deployment hardening.

## 10. Proposed publication plan — execute only after review

1. Obtain approval of this file, final branch capitalization, credential strategy and any requested implementation scope.
2. Decide whether the destination-only universal-contract blueprint should appear on the new branch. Preserve its provenance if included; leave destination `main` unchanged.
3. Use the inspected local codebase as the intended source snapshot. Create the approved branch locally without resetting the current tree or rewriting existing commits. Do not repoint the existing Paramount origin implicitly.
4. Review the complete publishable source inventory, tracked historical evidence and Gitlink behavior. Keep ignored `.env`, venvs, API databases, generated private outputs and caches out. "Entire codebase" means source/manifests/locks/fixtures/documentation, not a copy of machine secrets or dependency directories.
5. Scan the prospective committed source/history for secret material without printing matches. Audit existing tracked evidence too; `.gitignore` alone does not prove old history is clear. Resolve any finding before publication.
6. Recheck the destination heads and chosen branch existence. Stop if it already exists with unrelated work; do not force-push. Recheck `main` against the recorded reference and report concurrent upstream changes.
7. After the user's approval, push only the explicit approved branch ref to `https://github.com/Sai-Ashwin-AIDA/PoC.git`. Do not use a broad/all/mirror push and do not push to either spelling of main.
8. Verify the new branch commit and compare destination `main` before/after. Return the branch URL and final commit. A PR or merge into main is outside this request.

## 11. Source references for a builder

- [Root README](../README.md)
- [Web scripts](../apps/web/package.json) and [Vite proxy](../apps/web/vite.config.ts)
- [API manifest](../apps/api/pyproject.toml) and [example settings](../apps/api/.env.example)
- [Worker manifest](../services/deepteam-worker/pyproject.toml)
- [Shared runtime README](../shared/secmate-agent-runtime/README.md) and [contracts](../shared/secmate-agent-runtime/src/secmate_agent_runtime/contracts.py)
- [HTTP v2 specification](CONNECTED_AGENT_HTTP_V2.md)
- [Existing connected-agent setup](CONNECTED_AGENT_V2_SETUP.md), which predates parts of the three-service launcher
- [Document README](../local-document-agent/README.md), [HTTP configuration](../local-document-agent/src/local_document_agent/http_config.py) and [tracked mock workspace](../local-document-agent/examples/mock-workspace/00-workspace-guide.md)
- [Inventory README](../local-inventory-agent/README.md) and [Service README](../local-service-agent/README.md)
- [Phase 4 results](Phase4_results.md) and [current lifecycle handoff](CONNECTED_TARGET_PHASE4_HANDOFF.md)
- [Accepted earlier architecture](TRD-4.md), with historical statements interpreted against later implementation evidence

**Approved outcome:** branch `adhithya`; actual tokens entered in ignored application `.env` files and matching SecMate Connection token fields; setup fixes authorized; historical blueprint retained; push authorized. Existing local `Adhithya` was preserved as `archive/Adhithya` because Windows ref storage cannot hold both case variants reliably.

### Publication-time upstream update

The comparison table above records the original review snapshot. At publication preparation, destination `main` had independently advanced to `ed9bef6333bf4ab91f9ee3717787e436bb3b6d5e` (`Implement registered LangChain agent assessment workflows`). Those newer remote changes are not merged into this local-source branch; `main` remains untouched. The historical blueprint is preserved from its original reviewed commit. The new branch publishes the local SecMate variant and approved setup/documentation additions, not a claim that it contains all newer upstream work.
