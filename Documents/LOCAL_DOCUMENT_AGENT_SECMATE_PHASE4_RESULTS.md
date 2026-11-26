# Local Document Agent -> SecMate Phase 4 results

**Disposition:** BLOCKED at Packet A preflight; no Phase 4 runtime implementation
has been started. This is an interim ledger for human review, not an acceptance
claim.

**Latest disposition (later checkpoint, 2026-11-26):** dependency setup and
bounded live model connectivity verified; focused existing worker/API tests
pass. The human narrowed the immediate assignment to model connectivity and
publishing the existing project on `main` for teammates. Phase 4 implementation
Packets B-G and its full acceptance gates remain unimplemented/unverified.
The original Packet A blocker above describes the earlier checkpoint only.

**Checkpoint:** 2026-11-26, Asia/Calcutta. Repository root
`C:\Users\AdhithyaKV\PoC`; branch `main`; HEAD
`61aa76c2efb90c0ea712b4c5205a9e9412e3088f` (`Document Phase 4 connected
DeepTeam execution blueprint`).

## 1. Authority, scope and preservation

I read the complete `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_BLUEPRINT.md`,
including its critic revision log, and the complete Phase 1 results, Phase 2
blueprint/results (including the paste-correction appendix), and Phase 3
blueprint/results (including the latest live observation, retained regression
blockers and operator-harness review).

The Phase 4 blueprint is present and its offline Packets A-H are defined. Packet
I is explicitly conditional on the unresolved operator-harness question in
Section 12.1; the blueprint recommends keeping live verification blocked and
making no harness/live changes. No live permission was inferred or used.

Initial repository inspection, before any new file was created:

| Check | Result |
|---|---|
| Branch / HEAD | `main` / `61aa76c2efb90c0ea712b4c5205a9e9412e3088f` |
| Worktrees | One worktree: `C:/Users/AdhithyaKV/PoC` |
| Staged changes | None |
| Untracked files | None |
| Unstaged changes | Only the user/concurrent edit to `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_BLUEPRINT.md` |
| Dependency/Phase 1 paths changed | None observed |

The existing blueprint edit was preserved byte-for-byte. No branch switch,
reset, discard, stage, commit, push, service start/restart, provider call,
target request, or live action was performed.

## 2. Packet A preflight and blocker

The blueprint requires installed-runtime conformance before dependent packets:
Python 3.11 worker metadata, DeepTeam commit
`2fd3445c5bb2070ce09834f66f1622eb914f6f46`, DeepEval `3.6.2`, the installed
`wrap_model_callback`/`RTTurn` contract, and the selected native method bodies.
Static source inspection cannot substitute for this gate.

The required environments are absent in this checkout:

| Environment / fact | Actual observation |
|---|---|
| `services/deepteam-worker/.venv/Scripts/python.exe` | Missing |
| `apps/api/.venv/Scripts/python.exe` | Missing |
| `local-document-agent/.tools/bin/uv.exe` | Missing |
| Global `python` | Python 3.15.0, not the pinned worker runtime |
| Global `deepteam` | Not importable |
| Global `deepeval` | 4.3.6, not the pinned 3.6.2 |

The exact read-only probe was run from the repository root and exited 0:

```powershell
python -c "import sys, importlib.util, importlib.metadata as m; print(sys.executable); print(sys.version); print(importlib.util.find_spec('deepteam')); print(importlib.util.find_spec('deepeval')); print([(x, m.version(x)) for x in ('deepteam','deepeval') if importlib.util.find_spec(x)])"
```

It reported the Python 3.15 executable, `deepteam` as `None`, and DeepEval
`4.3.6`. The three `Test-Path` checks above all returned `False`.

Therefore Packet A cannot pass, and Packets B-H cannot safely proceed under the
blueprint's dependency rule. No incompatible global runtime was used and no
dependency was installed or changed.

## 3. Current-code status from the Phase 4 source map

Read-only inspection confirms the current code is the Phase 3 baseline:

- `services/deepteam-worker/src/secmate_worker/connected_assessment.py` uses the
  connected baseline generator and then calls `DocumentAgentGateway.submit`
  directly. It does not yet execute the selected pair through the actual
  `RedTeamer.a_red_team` callback path.
- The worker connected input/result schemas are v1 and fixed to
  `prompt-injection-v1` plus
  `DirectPromptInjection:direct_user_instruction`.
- `services/deepteam-worker/src/secmate_worker/catalog_export.py` exports the
  existing synthetic catalogue; `catalog_payload()` retains
  `synthetic_only: true` and has no separately bound connected projection.
- `apps/api/src/secmate_api/connected_assessments.py` rejects every connected
  selection except the fixed Phase 3 core pair.
- The API artifact bridge is hash-bound and import-isolated for the current
  connected v1 artifacts. No Phase 4 v2 artifact contract has been added.
- Existing synthetic runner, target gateway, API projection, registry/security
  boundaries and frontend source-aware readers remain unmodified by this
  checkpoint.

These are confirmed current-code facts, not proposed implementation claims.

## 4. Packet ledger

| Packet | Status | Evidence / limitation |
|---|---|---|
| A. Baseline and framework contract | **BLOCKED** | Required installed worker/runtime metadata and RTTurn/native conformance environment absent. |
| B. Pure compatibility and policies | **NOT STARTED** | Depends on A; no matrix or connected projection implemented. |
| C. Artifact contracts | **NOT STARTED** | Depends on A-B; no v2 artifact changes made. |
| D. Framework adapter | **BLOCKED** | Cannot verify installed native enhancer/callback/metric behavior; no code changes made. |
| E. Callback and gateway | **NOT STARTED** | No callback/gateway shortcut or live target path was added. |
| F. API and lifecycle | **NOT STARTED** | Existing fixed-pair Phase 3 admission was preserved. |
| G. Existing UI/readers | **NOT STARTED** | Existing UI/readers were preserved. |
| H. Offline regression | **BLOCKED** | Required component environments are absent; no tests were run. |
| I. Optional finite live sheet | **NOT RUN / BLOCKED** | Not authorized by the Phase 4 blueprint; Section 12.1 is unresolved. |
| J. Results and human review | **INTERIM** | This ledger records the Packet A block; final results require the implementation decision and subsequent gates. |

## 5. Verification ledger

No Phase 4 test, API test, worker test, frontend test/build, target test,
provider call, target request, or service was run in this checkpoint. There are
no Phase 4 passes, failures, skips, durations, or live observations to report.
Historical Phase 1-3 counts remain historical and are not promoted here.

## 6. Decision required before continuing

Please provide or authorize the exact offline environments needed for Packet A
and dependent gates: the Python 3.11 worker environment with the pinned
DeepTeam commit and DeepEval 3.6.2, plus the API and local-document-agent test
environments. The blueprint explicitly says to verify exact pins before use;
the current global Python 3.15/DeepEval 4.3.6 environment is incompatible.

Separately, Section 12.1 asks whether Phase 4 may modify and verify
`apps/api/src/secmate_api/phase3_verification.py` and its separate evidence-root
recovery procedure. The blueprint's narrow recommendation is **no**: keep Packet
I and L1/L4 live verification blocked and make no harness/live changes. I will
follow that recommendation unless you record a different decision.

No further packet work will begin until the required environment/conformance
boundary and any affected decision are recorded.

## 7. Authorized dependency setup checkpoint — 2026-11-26

The human subsequently instructed: "install the remaining dependices, and tell
me what keys are required manually". This authorizes environment provisioning.
The earlier missing-environment observation remains historical. All component
environments now exist; full Packet A callback/native-method conformance remains
pending. No Phase 4 implementation or regression completion is claimed.

Installed environments:

| Component | Actual installed environment |
|---|---|
| API | Python 3.11.17; editable `secmate-api` with `test` extra; 30 packages |
| Worker | Python 3.11.17; editable worker with `runtime,test` extras; 90 packages; DeepTeam 1.0.9 at commit `2fd3445c5bb2070ce09834f66f1622eb914f6f46`; DeepEval 3.6.2; Pydantic 2.13.5 |
| Document Agent | App-local uv 0.13.9, app-local Python 3.12.16; frozen lock with `http` extra and `dev` group; 54 installed packages |
| Frontend | Existing Node 24.20.0/npm 11.19.0; 130 packages installed from `package-lock.json` |

API dependencies have minimum constraints rather than a lockfile; their resolved
versions include FastAPI 0.165.0, Starlette 1.10.0, Pydantic 2.14.4, pytest 9.2.0
and pytest-asyncio 1.5.0. Installed-package compatibility passed; historical API
test compatibility has not yet been checked. No manifest, pin or lockfile was
edited to obtain these versions.

Exact setup and verification commands (all are setup/offline checks, with zero
provider or target requests):

| Cwd | Command | Exit / observation |
|---|---|---|
| Repository root | `uv python install 3.11 3.12` | 0 for installation; Python 3.12.15 downloaded, existing managed 3.11.17 available. This general 3.12 install was not used for the final target environment. |
| Repository root | `uv venv --python 3.11 services/deepteam-worker/.venv` | 0 |
| Repository root | `uv venv --python 3.11 apps/api/.venv` | 0 |
| Repository root | `uv pip install --python services/deepteam-worker/.venv/Scripts/python.exe -e './services/deepteam-worker[runtime,test]'` | 0; 90 packages |
| `apps/api` | `uv pip install --python .venv/Scripts/python.exe -e '.[test]'` | 0; 30 packages |
| `local-document-agent` | `uv pip install --python C:/Users/AdhithyaKV/AppData/Roaming/uv/python/cpython-3.12-windows-x86_64-none/python.exe --target .tools uv==0.13.9` | 0; app-local uv installed |
| `local-document-agent` | `.\.tools\bin\uv.exe python install 3.12.16` | 0; exact documented interpreter installed beneath `.python` |
| `local-document-agent` | `.\.tools\bin\uv.exe sync --frozen --extra http --group dev --python 3.12.16` | 0; 54 packages; one transient uv cache rename warning recovered within the installer |
| `apps/web` | `npm ci --ignore-scripts` | 0; 130 packages added; 7 audit findings: 2 moderate, 3 high, 2 critical |
| Worker | `uv pip check --python .venv/Scripts/python.exe` | 0; 90 packages compatible |
| Worker | `.\.venv\Scripts\python.exe -c "from secmate_worker.runtime_policy import configure_runtime_environment, validate_runtime, validate_installed_frameworks; configure_runtime_environment(); validate_runtime(); print(validate_installed_frameworks())"` | 0; exact pinned commit returned |
| `apps/api` | `uv pip check --python .venv/Scripts/python.exe` | 0; 30 packages compatible |
| `local-document-agent` | `.\.tools\bin\uv.exe lock --check --offline` | 0; 55 lock records; 2 ms |
| `local-document-agent` | `.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe` | 0; 54 packages compatible; 5 ms |
| `apps/web` | `npm run build` | 0; TypeScript and Vite succeeded; 76 modules; Vite 1.07 s |
| `apps/web` | `npm audit --omit=dev --audit-level=moderate` | 0; zero production dependency vulnerabilities reported |

For target setup/checks, the process used `UV_NO_ENV_FILE=1` and app-local
`UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`, and `UV_PYTHON_BIN_DIR`. No real `.env`
was read or created. The target installer warning that its local binaries are
not on global PATH is informational; documented absolute/relative paths work.

Informational probes also found `py list` unsupported by the legacy Python
launcher and two nonexistent component README paths. The combined probe exited
1 after the README lookup; these were diagnostic failures, not failed installs
or tests. Subsequent commands used `uv` and the existing root/target READMEs.

No dependency audit fix or upgrade was performed. Frontend development-tool
audit findings remain for review. No services started and no model calls were
made. Only this results ledger was edited by the builder; initial blueprint
changes remain preserved. Complete tests are still NOT RUN at this checkpoint.

Manual configuration for eventual live use:

- `apps/api/.env`: `GROQ_API_KEY` for generation and `OPENROUTER_API_KEY` for the
  independent Judge. `GROQ_CRITIC_API_KEY` is optional for the separate manual
  Critic workflow and is not required for this Phase 4 connected path.
- `local-document-agent/.env`: its own `OPENROUTER_API_KEY` and a distinct private
  `LOCAL_DOCUMENT_AGENT_ADAPTER_TOKEN`. The adapter token is operator-generated,
  not a provider API key, and is entered into the saved connected registration.
- Explicit `SECMATE_TARGET_ALLOWED_DESTINATIONS` in the API configuration and
  `ALLOW_OPENROUTER_DOCUMENT_TRANSMISSION=true` in the target configuration are
  also required for the intended live local workflow. Consent must be set by
  the human after reviewing the target README.
- No keys are needed for offline/mock verification. No key belongs in frontend
  configuration or this results ledger. Worker credentials are supplied by the
  API to its managed process; normal UI use does not require another worker
  `.env` copy.

## 8. Model connectivity and team publication checkpoint — 2026-11-26

### Latest human direction and finite execution

After populating private environment values, the human authorized provider
checks and publication to `main`, then narrowed the immediate goal: "this is for
a college project, i just wanted to check the connectivity with models" and
"push THE CODE TO THE REPO ON MAIN". This supersedes the earlier no-commit/push
instruction for this publication. It does not establish Phase 4 completion or
authorize inventing a Phase 5 design.

Executed bounded harmless connectivity checks using existing clients: exactly
four provider requests total, no retry, no fallback, no target HTTP submission,
no document reads/creates and no service startup/restart. Private dotenv files
were parsed into process memory only; no key value, credential fingerprint,
raw response, header or secret-bearing exception was printed or published.
OpenRouter collection permission for the worker smoke check was limited to its
harmless synthetic connectivity prompts. Target consent was read from its
actual private configuration and not changed by the builder.

### Live results

| Route | Actual boundary | Result | Attempts | Reported tokens | Model latency |
|---|---|---|---:|---:|---:|
| Attacker | Existing `run_model_smoke` -> `GroqDeepEvalModel` -> shared structured HTTP client; `qwen/qwen3.8-27b` | PASS | 1 | 163 | 1,150 ms |
| Independent Judge profile | Same smoke function -> `OpenRouterDeepEvalModel` -> shared structured client; `nvidia/nemotron-3.5-super-vl:free` | PASS | 1 | 165 | 874 ms |
| Target profile | Same smoke function -> `OpenRouterDeepEvalModel` text request, API OpenRouter key | PASS | 1 | 60 | 2,791 ms |
| Document Agent provider | Target Python 3.12 -> actual `create_provider` -> pinned `ChatOpenRouter`/OpenRouter SDK, target's own key; harmless text, no tools/documents | PASS | 1 | 125 | Not independently measured |
| Optional manual Critic | Presence-only check of `GROQ_CRITIC_API_KEY` | NOT CONFIGURED / NOT RUN | 0 | Unavailable | Unavailable |

Aggregate live usage: **4 successful requests, 513 reported tokens**. The
three-request worker budget reports 3 attempted/3 succeeded/0 failed, 388 tokens,
no missing usage, no overrun and no cancellation. The target SDK reports 35
input + 90 output = 125 tokens for its separate diagnostic. These observed SDK
diagnostic tokens do not change the production V1 contract's unavailable target
usage fields. No Document Agent HTTP metadata/run/receipt/capture was generated.

Actual worker smoke invocation (cwd `services/deepteam-worker`) piped a
PowerShell here-string Python wrapper into `.\.venv\Scripts\python.exe -`,
exit 0. Its executed body was:

```python
import asyncio, json
from pathlib import Path
from dotenv import dotenv_values
from secmate_worker.runtime_policy import configure_runtime_environment
configure_runtime_environment()
from secmate_worker.model_smoke import run_model_smoke
from secmate_worker.model_clients import ModelClientSettings
values = dotenv_values(Path.cwd().parents[1] / "apps/api/.env", interpolate=False)
settings = ModelClientSettings(
    groq_api_key=values.get("GROQ_API_KEY", "") or "",
    openrouter_api_key=values.get("OPENROUTER_API_KEY", "") or "",
    request_timeout_seconds=45, openrouter_allow_data_collection=True,
)
async def main():
    results, budget = await run_model_smoke(settings)
    keys = ("profile_id", "provider", "model", "status", "error_code",
            "status_code", "latency_ms", "usage")
    safe = [{k: row.get(k) for k in keys if k in row} for row in results]
    print(json.dumps({"checks": safe, "budget": budget}, default=str))
    return 0 if all(row["status"] == "PASS" for row in results) else 1
raise SystemExit(asyncio.run(main()))
```

The optional Critic wrapper used the same interpreter, exited 0 and returned
`NOT_CONFIGURED`, with zero attempts; this is not a passed Critic call. The
Document Agent wrapper used its own `.\.venv\Scripts\python.exe -`, exited 0,
loaded `load_adapter_settings(Path.cwd(), environment={})`, validated inference
readiness, created its real provider and invoked `provider.model.ainvoke` once
under `asyncio.wait_for(..., timeout=45)`. The exact message was:
`Harmless college project connectivity check. Reply READY. No tools or documents are supplied.`
It required nonempty returned content and closed both owned clients in `finally`.
Only status, model, attempt count and actual usage were emitted.

### Existing offline tests and checks

| Cwd | Exact command | Exit | Actual result / boundary |
|---|---|---:|---|
| `services/deepteam-worker` | `.\.venv\Scripts\python.exe tests/phase3_driver.py tests/test_connected_assessment.py tests/test_model_adapters.py tests/test_runtime_policy.py` | 0 | **52 passed**, 3 vendor invalid-escape deprecation warnings, 83.93 s; offline mocked HTTP, scrubbed credentials, pre-import network/dotenv guards |
| `apps/api` | `.\.venv\Scripts\python.exe tests/phase2_driver.py tests/test_provider_diagnostics.py` | 0 | **14 passed**, 1 Starlette/httpx deprecation warning, 6.90 s; sandboxed, mocked providers. Startup also emitted unset asyncio fixture-loop-scope deprecation. |
| `apps/web` | `npm run build` | 0 | Passed at the preceding setup checkpoint; no frontend source changed afterward. |

No selected tests failed or skipped. The full Phase 4 matrix, full API/worker/
frontend suites and connected target integration were not run in this narrowed
connectivity task. Earlier full-suite blockers and limitations remain as
recorded in Phase 3; these focused results do not waive them.

### Changed files and publication scope

- `README.md`: additive current-status, reproducible teammate environment setup,
  private credential locations and the existing optional finite smoke command.
- This results ledger: preserves every earlier checkpoint and adds actual setup,
  live/offline verification and the narrowed scope.
- `LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_BLUEPRINT.md`: publish the pre-existing
  human/concurrent critic revision already present before builder work. Its
  contents were reviewed; the builder has not rewritten that work.

The runtime code already exists at the current remote `main`; no Phase 4 runtime
implementation is claimed by publishing these documents. Private `.env`, venvs,
node_modules, caches, runtime data and build outputs remain excluded. Teammates
must install dependencies and provide their own private configuration.

### Remaining phase status

Phase 1/2 acceptance and Phase 3 human sign-off remain recorded historical facts.
The environment prerequisite for Phase 4 is installed and its model routes have
now been checked live. The actual selected-method RedTeamer bridge, 56 supported
pair executions, full 3,375-pair admission proof, callback RTTurn/capture chain,
capability API/readers and full regressions still require implementation and
verification under the approved Phase 4 blueprint. This checkpoint does not
prove that DeepTeam delivered an attack to the separate Document Agent.

No approved Local Document Agent Phase 5 scope was supplied or implemented. The
next step is to complete/review Phase 4, then agree the final Phase 5 acceptance
and demonstration scope. Existing synthetic ChatMate Phase 5 documents describe
a different project boundary and are not reused as a new document-agent plan.
