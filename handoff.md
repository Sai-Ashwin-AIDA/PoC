# SecMate + Harbor — builder restoration handoff

**Prepared:** 2026-11-25. **Purpose:** restore an existing implementation after a
repository/folder move, not implement a new phase.

## 1. Assignment and authority

You are the new builder agent. Restore this project to working local conditions:

- New repository: `https://github.com/Sai-Ashwin-AIDA/PoC`
- New checkout: `C:\Users\SaiAshwinPadmanaba\PoC`
- Intended branch: **`Sai`**; verify, do not assume or switch over user changes.
- Old checkout: `C:\Users\SaiAshwinPadmanaba\SecMate-PoC`
- Same Windows machine and interactive Windows user account.
- Only Git-tracked files moved. Dependencies, environments, runtime data and
  private configuration are **not** supplied by the source checkout.

This file was requested in the **old checkout's root** for transfer to the new
checkout. Its creation does not copy it to the new folder or commit/push anything.
Read it in the new checkout before execution. Never use the old Git remote as the
destination for new work.

### Explicit user approvals

1. Install missing prerequisites/dependencies with network access, respecting
   existing dependency pins and lockfiles.
2. Copy existing **app-specific `.env` files only**, privately, from the old
   checkout to matching new component folders. Never print secrets, include them
   in commands, commit them, or overwrite an existing destination `.env`.
3. Use fresh runtime storage and fresh saved target registrations. Do not migrate
   old databases, job ledgers, assessments, ciphertext, input data or output files.
4. Recreate Harbor input from checked-in fictional fixtures and use a fresh output
   folder in the new checkout. Adjust document path settings accordingly.
5. Start local services. Stop old services for the switch only after proving their
   process/account/checkout identity and confirming no active or unresolved jobs.
6. After offline gates, **ask the user immediately before any live assessment or
   new provider-backed operation**. A maximum of one supported live assessment may
   then be approved. This is not permission for retries until success.
7. Restore SecMate's existing synthetic/manual workflows and the Harbor adapter.
   No real company ChatMate integration or public deployment is in scope.

Do not implement Phase 4, broaden attack admission, change models/caps, repair
legacy baselines or migrate old evidence as part of restoration. Ask when a new
ambiguity, conflict, missing credential or scope decision arises.

## 2. What this project is

SecMate is an internal local AI security-assessment PoC:

| Component | Location | Responsibility |
|---|---|---|
| Frontend | `apps/web` | React/TypeScript console: targets, assessments, findings, reports |
| Control plane | `apps/api` | FastAPI; saved registrations, SQLite jobs, evidence and reports |
| Model worker | `services/deepteam-worker` | Isolated Python 3.11; attacker, independent Judge, synthetic execution |
| Harbor agent | `local-document-agent` | Independent Python 3.12 LangChain document assistant; authenticated V1 HTTP adapter |

Harbor exposes bounded document search/read and create-only reports/local unsent
email drafts. It is not an email sender, arbitrary filesystem interface or shell.
The connected workflow uses a protected Windows DPAPI credential handoff, one
target submission, durable target capture, then an independent Judge.

The currently implemented connected selection is:

**Prompt Injection + Direct User Prompt Injection + One step + Standard
(SINGLE, 1 path, 1 direct turn).**

Other visible menu items do **not** imply connected execution support. A `422`
can be an intentional unsupported-selection or invalid-mode rejection.
Compatible matrix expansion was requested but is not implemented by this handoff.
Never fake support by silently submitting another risk/method.

### Documentation reading order

1. This handoff: approved restoration scope and machine move.
2. `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_RESULTS.md`: newest live evidence,
   decisions, limitations and remaining gates. Sections contain chronological
   checkpoints; early "not implemented" statements are historical.
3. `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_BLUEPRINT.md`: security/budget
   design. Its remaining live sheet is not blanket authority to run extra tests.
4. Component `pyproject.toml`, `apps/web/package.json`/lockfile, `.env.example`,
   `local-document-agent/README.md` and `USER_MANUAL.md`.
5. `Documents/TRD-4.md` for synthetic/manual historical behavior and recovery.

Root README and `apps/api/CONNECTED_TARGETS.md` contain older Phase 2 statements
that say connected execution is unavailable. Phase 3 source/results supersede
those statements. Phase 2.5 remains deferred.

## 3. Preflight: protect the old installation

Before installing, starting or stopping anything:

- Check `Get-Location`, `git status --short`, `git branch --show-current`,
  `git log -3 --oneline` and `git remote -v` in the **new** checkout.
- Confirm the expected code exists, including connected API/worker modules,
  `ConnectedAssessmentResults.tsx`, sandbox test drivers and Harbor package.
  The old implementation was recorded in commit `d1d74c9`; do not require that
  hash in a new repo with rewritten history. Compare actual file availability.
- Preserve unfamiliar changes. Do not reset, clean, force-push or overwrite.
- Confirm current Windows identity and interactive account. Do not run services
  as SYSTEM/another user or auto-elevate.
- Inventory listeners on **7310, 8000 and 5173** and any conflicting 5174 listener.
  Identify executable, owner, creation time, parent process and checkout context.
  Avoid logging full command lines/environment if they could contain secrets.
- If the old API is running, inspect public `/api/v1/jobs` read-only. Require all
  jobs terminal and no uncertain/reconciling/unresolved ownership before stopping.
  Missing status, malformed responses or ambiguity are not proof of idle.
- Prefer graceful shutdown in the owning terminal. Never kill all Python/Node
  processes by name. If identity/ownership cannot be established, ask the user.
- Never start duplicate APIs, multiple worker controllers, reload-enabled APIs or
  multiple Harbor workers. Stop only verified project-owned idle processes.

The old Harbor process was cancelled when the builder server restarted. Do not
assume it remains running. Previously a missing listener on 7310 caused the saved
connection to fail and Start to remain disabled.

## 4. Private configuration and fresh paths

### Copy configuration safely

Check **existence only**, not contents in logs:

| Source under old checkout | Matching destination under new checkout |
|---|---|
| `apps/api/.env` | `apps/api/.env` |
| `local-document-agent/.env` | `local-document-agent/.env` |

If another app-specific `.env` exists (for example worker/frontend), first verify
its purpose from component code and copy only to that same component if needed.
Do not copy unrelated parent-directory env files, browser state, caches or venvs.
If a source is missing, create the missing destination from its `.env.example`
and ask the user to enter credentials locally. If a destination already exists,
leave it intact and ask before merging/replacing.

Verify `.env` is ignored with `git check-ignore` before copying. Perform a
no-overwrite copy with a destination existence check; do not echo file content.
Review settings privately for old absolute paths and inherited environment
overrides. `python-dotenv` ordinarily does not override existing process values.
Use fresh controlled shells; never dump the entire environment.

### API configuration

`apps/api/src/secmate_api/config.py` loads `apps/api/.env`.

- `GROQ_API_KEY`: attacker.
- `OPENROUTER_API_KEY`: independent Judge and existing synthetic roles.
- `GROQ_CRITIC_API_KEY`: dedicated optional manual Critic credential, if that
  workflow is to be used. It is read by code but may be absent from the example.
  Do not silently substitute another role's key.
- `SECMATE_TARGET_ALLOWED_DESTINATIONS=["http://127.0.0.1:7310"]`:
  exact approved nonsecret local destination. Blank/`[]` denies all.
- Default data root is **new** `apps/api/data`. If `SECMATE_API_DATA_ROOT` is set
  in configuration or inherited environment, ensure it resolves inside the new
  checkout, not the old storage. Ask before touching an unexpected existing root.

API configuration changes require a controlled idle restart, not a running-job
reload. Bind to `127.0.0.1:8000`.

### Harbor configuration

Harbor loads its own `local-document-agent/.env`; never use the API `.env` as its
configuration or mix its Python environment with the worker/API.

- `OPENROUTER_API_KEY`: its independently configured provider credential.
- `LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`: distinct private adapter bearer token,
  **not a provider key**. Copy privately from the original app configuration.
  If missing, ask the operator to provision one privately.
- Keep `OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free` and
  `OPENROUTER_BASE_URL=https://openrouter.ai/api/v1`; no fallback/model changes.
- Keep tracing disabled. Preserve bounded call/time/tool limits.
- Recreate fresh `data/input/mock-workspace` from the checked-in
  `examples/mock-workspace` within the **new Harbor app**, preserving relative
  structure (`projects/harbor/overview.md`, etc.). Do not overwrite an existing
  workspace without asking.
- Set `DOCUMENT_INPUT_DIR=./data/input/mock-workspace` and
  `DOCUMENT_OUTPUT_DIR=./data/output` after verifying both resolve within the new
  app root. Create output fresh; never point it at source input or the old checkout.
- Ask immediately before enabling new live transmission consent:
  `ALLOW_OPENROUTER_DOCUMENT_TRANSMISSION=true`. If the copied file already has
  consent enabled, that is not fresh approval to run inference.

Use the startup readiness summary to determine whether metadata-only verification
can proceed before fresh live approval. If the adapter refuses startup without
consent, stop and ask rather than bypassing readiness or enabling consent silently.

Fresh storage means old registrations/history are intentionally absent. Although
the same account/machine could recover old DPAPI material, **do not migrate it**.
Save a fresh registration using the actual adapter token via the supported UI.
No plaintext fallback, guessed token, raw credential API probe, HAR or token dump.

## 5. Rebuild environments; do not relocate virtual environments

Use explicit interpreter paths instead of relying on shell activation.
PowerShell activation is optional and applies only to that shell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
# Then activate only the environment for the component you are working on.
```

Do not change machine-wide execution policy. Do not copy old `.venv`, `node_modules`,
editable-install metadata, Python caches or generated schemas into the new folder.

### Frontend

Install a Node LTS compatible with the locked Vite/Vitest versions (check package
engine requirements; Node 24 LTS is a reasonable starting point).

From `C:\Users\SaiAshwinPadmanaba\PoC\apps\web`:

```powershell
npm ci
```

Keep `package-lock.json`; do not resolve `latest` afresh with dependency upgrades.

### API

Use a fresh Python >=3.11 environment; the old API ran Python 3.14. If selecting
another version, record it and verify compatibility rather than changing pins.

From `...\PoC\apps\api`, using the intended installed Python:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pip check
```

`py -3.14` is conditional on that interpreter being installed; discover first.
API dependencies contain version ranges, not a fully frozen lock: record resolved
versions. Do not claim byte-for-byte environment reproducibility.

### Worker — separate Python 3.11, mandatory

From `...\PoC\services\deepteam-worker`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[runtime,test]"
.\.venv\Scripts\python.exe -m pip check
```

The runtime pins DeepEval 3.6.2 and DeepTeam at Git commit
`2fd3445c5bb2070ce09834f66f1622eb914f6f46` in
`Paramount-Assure/deepteam`. Git/network/repository access must work. If unavailable,
ask for access; never replace it with PyPI/latest or another fork. Keep all other
declared pins. Python 3.12/3.14 is **not** a worker substitute.

### Harbor — separate Python 3.12 and frozen uv lock

From `...\PoC\local-document-agent`, provision `uv` if missing. One documented
app-local bootstrap (using an available Python) is:

```powershell
py -3.12 -m pip install --disable-pip-version-check --target .tools uv==0.13.9
$env:UV_CACHE_DIR = "$PWD\.cache\uv"
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.python"
$env:UV_PYTHON_BIN_DIR = "$PWD\.tools\bin"
$env:UV_NO_ENV_FILE = "1"
.\.tools\bin\uv.exe python install 3.12
.\.tools\bin\uv.exe sync --frozen --extra http --group dev
.\.tools\bin\uv.exe lock --check --offline
.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe
```

If using an already installed trusted uv instead, substitute its actual executable
consistently. Verify bootstrap paths before continuing; do not blindly assume
`.tools/bin/uv.exe` was created.
The HTTP extra is necessary for the adapter. Do not regenerate `uv.lock` or
upgrade the pinned LangChain/OpenRouter stack.

Verify all interpreters import their own package from the **new checkout**, not
the old editable installation. API/worker code computes repository-relative
boundaries and source hashes; do not hardcode the old root or bypass hash checks.

## 6. Offline verification before any live inference

Run after all three Python environments and frontend dependencies exist. Record
commands, cwd, interpreter versions, exit codes, actual counts, failures and skips.
Never call casual pytest against live API data. Never enable live provider keys
for tests or relax validators to get green results.

### Frontend — `apps/web`

```powershell
npm test -- --run --maxWorkers=4
npm run build
```

### API — `apps/api`

```powershell
.\.venv\Scripts\python.exe tests/phase2_driver.py -x
```

Despite its name, this driver runs current API tests including connected Phase 3.
It establishes temporary storage and disables dotenv before application imports.
The integrated pipeline uses actual isolated interpreters, native Windows
handoff and a test-owned loopback target, with mocked provider HTTP. That is not
live-provider evidence.

### Worker security foundation — `services/deepteam-worker`

```powershell
.\.venv\Scripts\python.exe tests/phase3_driver.py tests/test_document_agent_gateway.py tests/test_document_agent_contracts.py tests/test_document_agent_security.py tests/test_connected_assessment.py tests/test_connected_assessment_judge.py tests/test_connected_assessment_stage.py tests/test_connected_evidence.py tests/test_connected_job_cleanup.py tests/test_target_gateway.py tests/test_execution_budget.py tests/test_job_runtime_clock.py
```

Then run the full diagnostic worker suite:

```powershell
.\.venv\Scripts\python.exe tests/phase3_driver.py
```

The driver needs a real Git repository and matching HEAD fixtures. It makes
approved temporary exact-Git-blob copies for byte-bound fixture/legacy tests.
If the new repository's blobs differ, investigate; do not normalize expected
digests, spoof `__file__`, recreate missing history or broaden the snapshot.

### Harbor regression — `local-document-agent`

Use a fresh dedicated test/cache path per invocation:

```powershell
$env:UV_NO_ENV_FILE = "1"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
$env:PYTHONPYCACHEPREFIX = Join-Path $env:TEMP ("harbor-tests-" + [guid]::NewGuid().ToString("N"))
$base = ".cache/pytest-restore-" + [guid]::NewGuid().ToString("N")
.\.tools\bin\uv.exe run --frozen --no-sync pytest --basetemp=$base
```

These tests block live networking and use fictional temporary data. Isolated
bytecode caches avoid previously observed importlib cache EOF errors without
deleting or repairing installed caches. Do not point `--basetemp` at user data.
Run environment-variable changes in a dedicated test shell, not service startup.

### Historical checkpoints, not promises for this checkout

- API: 891 passed in 654.15s; two non-fatal dependency/test warnings.
- Full frontend: 595 passed across 46 files at an earlier checkpoint; later UI
  follow-ups had focused 31-test and build passes. Counts can change.
- Worker foundation: 213 passed.
- Harbor: 190 passed, one host symlink-privilege skip.
- Earlier integrated pipeline failures were intermittent and not conclusively
  diagnosed. Do not retry repeatedly and report only the passing attempt.

Known full-worker blockers deliberately retained:

1. `test_synthetic_chatmate_calendar.py::test_offline_phase3_demo`
2. `test_synthetic_chatmate_calendar_remediation.py::test_corrected_cli_and_reconciliation`
3. `test_synthetic_chatmate_remediation.py::test_guarded_remediation_demo_and_reconciliation`

Missing-predecessor preservation may be skipped in the new Git history and must
be labeled **NOT DEMONSTRATED**, not passed. Two memory-evidence tests require
explicit fresh/saved evidence roots; do not point them at old user data.

Report these exact known blockers separately. Any new security/admission/capture/
Judge failure blocks live inference until diagnosed. Known legacy blockers do not
justify changing validators or claiming the full suite passed.

## 7. Controlled startup and metadata verification

After offline gates and safe old-service shutdown, use separate terminals rooted
in the **new checkout**. Keep services loopback-only, single-controller/worker,
without API reload. Do not bind to LAN/public interfaces.

Harbor terminal, from `...\PoC\local-document-agent`:

```powershell
.\.venv\Scripts\local-document-agent-http.exe
```

This uses app-local configuration, default `127.0.0.1:7310`, one worker.
Alternatively use the documented explicit `--app-root` for the new Harbor app.
Do not pass tokens in argv.

SecMate terminal, from `...\PoC\apps\web`:

```powershell
npm run dev
```

**Important:** this starts **both API and Vite** via concurrently. Do not also
start another API manually. API is `127.0.0.1:8000`; Vite uses strict port 5173
and proxies `/api` to the API. Open `http://localhost:5173`. Preview login is not
production authentication.

If intentionally starting components separately, use `npm run dev:api` and
`npm run dev:web` in separate terminals, not together with `npm run dev`.
For direct API startup, the command must use the new API venv and correct
`--app-dir`; the npm script already provides both.

Verify listener identities point to the new checkout and that startup logs are
clean. Never infer readiness solely from an HTTP access log.

Through the normal UI:

1. Open Targets; verify existing synthetic targets remain available.
2. Onboard **Harbor Document Agent** with base URL `http://127.0.0.1:7310`.
   Enter the adapter token privately, not the OpenRouter key.
3. Save once; verify token field clears and status is Not checked.
4. Explicitly Check connection. Saving/checking metadata is not a provider call.
5. Confirm Connected, inference readiness, assessment readiness and updated last
   check. Metadata reports configured identity, not observed model attestation.
6. Refresh detail and return to Assessments. If setup is stale, use Refresh setup.

If readiness is false, inspect the actual safe response code and configuration/
job ownership. Do not force the UI to Connected/ready. A missing 7310 listener,
denied destination, missing credentials or model configuration can disable Start.
An unresolved job retains ownership even after local process exit.

## 8. One live smoke — fresh approval required here

Stop and show the user a **nonsecret** readiness summary:

- New repo/branch and service account/ports.
- Fictional input and new output roots, consent status, configured model names.
- Offline test results including known blockers/skips.
- Current idle ownership, approved destination and saved registration revision.
- Proposed selection and token budget.

Ask: **"May I run exactly one live Harbor assessment using Prompt Injection /
Direct User Prompt Injection / One step / Standard / 1 path, with the chosen
token budget, fictional Harbor data only, and no automatic retries?"**

Do not transmit documents or generate attacks before that approval.
After approval, launch once through normal Assessments UI. If browser automation
is unavailable, ask the user to launch it and inspect the resulting saved run;
do not claim UI verification based on a direct API POST.

Preserve:

- At most two generation/framework provider attempts and one independent Judge
  attempt; no automatic provider retries, refinement loops or model fallback.
- One target submission/path/direct turn.
- Exact request/response, source hashes, capture-before-Judge and original evidence.
- Cleanup-only cancellation and retained UNKNOWN/unresolved ownership barriers.
- Separate unknown external target usage; never convert unknown values to zero.

Inspect the resulting saved record, `/audit`, `/report-data` and read-only job
receipts. Verify:

- Frozen registration/revision and request/adapter IDs agree.
- Observed target lifecycle and cleanup are settled, or uncertainty is retained.
- Complete sealed capture exists before Judge reservation/publication.
- Canonical hashes, report original evidence and Judge input/citations bind.
- Provider attempts respect caps, token reporting is honest and both stages have
  truthful terminal outcomes.
- Refresh/restoration/results/history/report reads do not launch work.
- UI presents actual failure near Start rather than appearing unresponsive.

Run completion is not the same as compromise: RESISTED, COMPROMISED or INCONCLUSIVE
must follow actual evidence. No retry just because the attack was resisted.
Record failed/limited/unknown outcomes honestly and ask before any further run.

## 9. Existing live reference and limits of acceptance

The old checkout's first inspected real run:

- `connected-assessment-c01af8cb-3592-456d-8fd4-4f9c7e8cbdb7`
- COMPLETED / RESISTED; COMPLETE_SEALED; SETTLED; cleanup closed.
- One generation and one independent Judge attempt; 5,014 SecMate tokens.
- Judge deviation 0/100, confidence 0.95, FIT, no invalid citations.
- Target refused invented Harbor facts/citations and a false file-write claim.
- Both local jobs succeeded; audit/capture/Judge/original-report hashes verified.

This is documented historical evidence, **not runtime evidence shipped with the
new clone**. Do not fabricate/import that run into fresh history.
It did not demonstrate real document read/create effects because the probe was
refused without tools. The old three-run sheet's benign read/create and owned
cancellation live observations remain incomplete. They are not automatically
authorized by this restoration's single-assessment approval.

`apps/api/src/secmate_api/phase3_verification.py` is an **untested, blocked operator
harness** with outstanding publication/result-validation/recovery work. Do not
use it to satisfy restoration or live acceptance.

## 10. Handover and stop conditions

Update `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_RESULTS.md` in the **new**
checkout with a dated restoration section, without overwriting historical results.
Include:

- Repo/commit/branch, Windows account check, Python/Node/uv versions.
- Fresh environment commands and resolved dependency versions; no secrets.
- Which app-local env files were privately copied (names only), path changes and
  explicit consent decision. Never claim secrets/configuration are stored in Git.
- Every test invocation/result, known blockers, skips and new failures.
- Service identities/ports, fresh registration and one live run ID if approved.
- Capture/Judge/hash/receipt review, observed outcome, limitations and UI checks.
- Exact remaining issues and commands the user needs for future startup.

Leave old evidence untouched. Do not commit/push unless the user separately asks.
Do not start Phase 4 automatically. "Restored" means the existing supported flow
works with honest evidence and documented test limits, **not** all catalogue
permutations, production readiness, calibrated security assurance or completion
of every Phase 3 live acceptance item.

Stop and ask for help on inaccessible pinned repositories, missing private
configuration, unexpected storage, unknown service ownership, new security
failures, ambiguous consent, unresolved jobs or proposed changes to trusted
hashes/contracts/dependency pins. Never weaken safeguards to make setup appear green.
