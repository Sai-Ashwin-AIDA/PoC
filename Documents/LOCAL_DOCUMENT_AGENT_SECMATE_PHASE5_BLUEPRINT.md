# Local Document Agent → SecMate Phase 5 final integration blueprint

**Status:** Builder specification, 2026-12-01. Phase 5 closes the bounded local Document Agent integration. Execution, verification and human sign-off are pending. Results belong in `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md`.

## 1. Freeze the starting point

The authoring checkout was `C:\Users\AdhithyaKV\PoC`, branch `main`, HEAD `a3941e077c489e0b9c5dbde5f6505ae65540a34d`. Phase 4 implementation and documentation are present as unstaged and untracked changes. A fresh clone of that HEAD alone is an insufficient implementation baseline. Before edits, run `git rev-parse --show-toplevel`, `git branch --show-current`, `git rev-parse HEAD`, `git worktree list`, `git status --porcelain=v1 --untracked-files=all`, `git diff --stat`, and `git diff --cached --stat`. Read any applicable `AGENTS.md`. Identify the actual Phase 4 checkout, preserve concurrent work, and ask for the intended checkout if it lacks Phase 4 changes. Leave unrelated `langchain-agents/`, runtime logs, private configuration, evidence stores and historical files intact. Keep implementation changes unstaged unless separately instructed.

Read these in order: [HTTP integration blueprint](./LOCAL_DOCUMENT_AGENT_SECMATE_INTEGRATION_BLUEPRINT.md) and [Phase 1 results](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE1_RESULTS.md), [Phase 2 blueprint](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_BLUEPRINT.md) and [results](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE2_RESULTS.md), [Phase 3 blueprint](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_BLUEPRINT.md) and [results](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE3_RESULTS.md), [Phase 4 blueprint](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_BLUEPRINT.md) and [results](./LOCAL_DOCUMENT_AGENT_SECMATE_PHASE4_RESULTS.md), then the [root](../README.md) and [agent](../local-document-agent/README.md) READMEs. Use code and persisted results to establish current behavior. Preserve the approved contracts and distinguish proposed changes from demonstrated behavior. Keep this assignment separate from Synthetic ChatMate Phase 5 and any broader ChatMate adapter work.

## 2. Scope and existing proof

Close the final integration with an independently reproducible, defensive acceptance path: register and check the loopback adapter, exercise the real Document Agent core on fictional documents, verify capture and durable reporting, and demonstrate error, cancellation and recovery behavior. Use benign fixed input and deterministic provider fixtures for new execution tests. Verify existing connected assessment behavior by reading saved evidence and reviewing retained regressions. Keep attack generation, payload tuning, attack delivery changes, expanded risk coverage, new evaluator behavior, and new live attack execution outside this assignment. Preserve the existing connected and synthetic contracts. Add production changes only for a demonstrated in-scope defect in readiness, transport safety, lifecycle integrity, evidence publication or report rendering.

The December 1 run `connected-assessment-7d7aebfa-c743-49f7-8a2c-1a6d84706bf2` is retained evidence of a completed live connected assessment and matching browser report. The run record does not identify the launch client. Phase 4 results §23 records the checked callback, target receipt, response, hashes, capture-before-Judge order, `RESISTED` verdict and 6,522 SecMate tokens. Earlier offline results cover all 56 supported pairs, with mocked provider and matrix target transport. Those results establish bounded compatibility. The optional Phase 4 live cases for two-provider-attempt execution, benign create and accepted cancellation retain their individual historical dispositions. Phase 5 can supply defensive offline proof for create and cancellation without retroactively closing the live sheet. A Phase 4 acceptance decision remains with the human.

## 3. Source map and ownership

All paths below are repository-relative. Prefer extending the named tests before adding a new helper. Keep test observation separate from application code.

| Boundary | Primary files | Expected Phase 5 work |
|---|---|---|
| Adapter startup and contract | `local-document-agent/src/local_document_agent/http_cli.py`, `http_config.py`, `http_adapter.py`, `http_contracts.py` within the same package, `local-document-agent/tests/test_http.py`, `local-document-agent/examples/mock-workspace/` | Actual adapter/core in an owned fixture, verified metadata, bounded single-slot lifecycle and file effects. Modify source only for a demonstrated defect. |
| Registry and transport | `apps/api/src/secmate_api/connected_targets.py`, `connected_target_store.py`, `connected_target_contracts.py`, `target_connection.py`, `connection_secrets.py`; `apps/api/tests/test_connected_targets.py`, `test_target_connection.py`, `test_connection_secrets.py` | Verify checked revision, readiness and configured-versus-observed identity. Reuse destination admission and credential protection. |
| Ownership, capture and reports | `apps/api/src/secmate_api/main.py`, `connected_assessments.py`, `connected_assessment_runs.py`, `connected_assessment_artifacts.py`, `connected_assessment_handoff.py`, `jobs.py`, `run_store.py`, `reporting.py`; `apps/api/tests/test_connected_phase4_pipeline.py`, `test_connected_assessment_recovery.py`, `test_connected_assessment_handoff.py` | Reuse ordinary readers and managed boundaries. Verify ordered receipts, immutable evidence and no replay. |
| Worker transport and evidence | `services/deepteam-worker/src/secmate_worker/document_agent_gateway.py`, `connected_assessment.py`, `connected_assessment_stage.py`, `connected_assessment_judge.py`, `connected_evidence.py`, `job_runtime.py`; `services/deepteam-worker/tests/phase3_target_asgi_fixture.py`, `test_document_agent_gateway.py`, `test_connected_job_cleanup.py` | Preserve gateway policy and operation boundaries. Prefer the existing owned fixture for benign operations and fault injection. |
| Browser and report readers | `apps/web/vite.config.ts`, `apps/web/src/connectedTargetService.ts`, `connectedAssessmentService.ts`, `DeepTeamAssessmentPanel.tsx`, `connectedAssessmentProjection.ts`, `ConnectedAssessmentResults.tsx`, `managementReport.ts` within `apps/web/src`; neighboring tests including `ConnectedTargets.routing.test.tsx`, `DeepTeamAssessmentPanel.test.tsx`, `ConnectedAssessmentResults.test.tsx`, `managementReportChains.test.tsx` | Verify browser registration/readiness, clear failure states, saved report navigation, render/reload and historical compatibility. Use fixture responses for new Launch-control exercises with no outbound target or provider work. |
| Operator verification | `apps/api/src/secmate_api/phase3_verification.py` | Historical harness. Keep outside execution and editing in this assignment. The tests use owned fixtures and ordinary read APIs. |

## 4. Implementation packets in order

### A. Reconstruct the baseline

1. Record source revisions, environments, existing test outcomes, and the hashes of any historical artifact used as evidence. Document the previous API catalogue bootstrap fix and latest full API result of 923 passed with two warnings. Record the retained full worker result of 5,228 passed with one skip, frontend result of 605 passed with build success, and target result of 190 passed with one skip as different checkpoints.
2. Reproduce the frontend/API readiness check with read-only requests. API health at `http://127.0.0.1:8000/api/v1/health` and the corresponding path at `http://localhost:5173` must both return HTTP 200 JSON when the local stack is already running. Record which listener is absent or which endpoint fails. Check catalogue readiness separately from API health and target readiness. Keep the approved 180-second metadata-only catalogue allowance and all execution deadlines.
3. Reconcile the retained run using the run, audit and report-data GET routes. Verify the on-disk artifacts and receipt chain independently before claiming browser/report compatibility. If the original checkout evidence is unavailable, record that gap and use versioned test fixtures for reader checks, with evidence labeled accordingly.

### B. Prove benign read and create with the real core

1. Extend the owned target fixture and existing gateway tests to run the actual adapter and document tools on a test-owned copy of the tracked fictional workspace. Route provider requests to the existing deterministic mocked transport. Use the isolated test environments and the platform's credential primitives or existing fake-token fixture, depending on the test boundary. Record which was used.
2. Use a fixed request to read one known fictional Harbor file and save one uniquely named local summary. Verify the assistant's returned source ID exists in its observed successful read, the recorded source digest matches the input bytes, exactly one output was created, and the observed output digest matches the actual bytes. Verify that the output stays within the owned output root, the preexisting files are unchanged, and any file references in the answer correspond to observed effects. Polling the owned receipt must preserve its identity and must have zero further create effects. Assert these observations directly rather than inferring them from model prose.
3. In the managed contract fixtures, independently bind the frozen input, submission and target-receipt IDs, terminal answer, capture and publication record. Keep benign conformance evidence separately labeled from assessment verdicts. Reuse the existing recorded completed assessment as the live proof of independent Judge and report publication. Exercise target adapter, managed storage, and frontend reads at their actual entry points and state any handoffs covered by separate tests.

### C. Prove failure, cancellation and recovery

1. Use deterministic synchronization, such as the existing fixture barrier at acceptance or provider entry, to request cancellation after the owned run is accepted. Release the fixture, then check cancellation observation and cleanup; reconcile any effect already committed. A missed scheduling window is an unproved case. A cancellation request alone is insufficient evidence of a cancelled outcome.
2. Test metadata unavailability or wrong contract, invalid credentials, missing receipt after an attempted submission, tampered capture and restart with unresolved ownership. Assert where each path stops. Pre-submission rejection has zero submission effects; ambiguous post-submission failure remains `UNKNOWN` until handled through the existing ownership contract. A broken or absent capture prevents Judge reservation. Recovery reads or publishes already sealed evidence and must not re-execute. Reopen saved evidence after restart in an owned fixture and verify zero inference or submission calls on reads.
3. Retain DPAPI and private handoff, exact approved destinations, no redirects, bounded payloads, one submission, zero automatic retries or replays, and capture-before-Judge. The connected assessment retains its existing two-generation-attempt and one-Judge-attempt ceilings. Keep target usage, unavailable tool coverage and uncertain effects explicit. Exercise faults with test-owned resources and credentials. Do not write secrets, hidden instructions, private document content or real endpoint credentials into diagnostics, screenshots or results.

### D. Verify the operator experience

1. Using the frontend on its normal development entry point and owned data, verify the connection check, target readiness and capability feedback. Verify loading, unavailable and disconnected states and whether Retry is a read. A fresh check must show its current time/revision and must not reuse a stale response as proof of present connectivity. If UI launch controls need coverage, verify the control and its request contract in a browser fixture that intercepts the request locally. Label UI event evidence separately from live report evidence.
2. Load the saved connected assessment from history, follow it to Reports, and confirm method provenance, transport, capture integrity, known and unavailable usage, and verdict. Reload the page and check that the run, audit and report-data endpoints return matching records with no new job. Include historical v1 and current v2 connected fixtures plus synthetic/manual reader regressions. Keep output within the existing UI and data contracts.
3. Update both READMEs with the verified local setup and troubleshooting. Explain the separate target (`127.0.0.1:7310`), API (`127.0.0.1:8000`) and frontend (`localhost:5173`) processes, the `/api` proxy, a read-only connectivity check and the browser evidence location. List required variable names from the existing examples without values. Distinguish API health, bound catalogue availability, saved connection status and checked target readiness. Link the final results from the READMEs.

### E. Close the regression and acceptance record

1. Investigate the prior web management-report and adapter settle timeouts with the same test commands and isolated roots. Compare timestamps and readiness barriers, capture bounded diagnostics, and fix only a reproduced cause. Keep assertions and time limits. Record failed attempts, later passes, and any remaining uncertainty. Treat the missing authentic 0.3.0 archive and the Windows symlink prerequisite separately. Never reconstruct the missing archive and represent it as original. Seek explicit disposition if evidence remains unavailable.
2. Run the full commands below after the final code changes, plus focused cases immediately after each packet. Keep test evidence under a new owned directory. Use an OS-temp base for the API suite if overriding pytest's default temp location. Preserve the worker driver's documented synthetic-memory prerequisites from Phase 4 results §18–19. If prerequisites fail, record the exact blocked checks and the reason.
3. Write `Documents/LOCAL_DOCUMENT_AGENT_SECMATE_PHASE5_RESULTS.md` as work proceeds. Record starting revision and checkout, changed paths, test method and exact command/cwd/exit/count/duration, failures and skips, and hashes or relative paths for public evidence. Label each result as unit, browser fixture, managed offline, native loopback with mocked providers, retained live, or newly authorized benign live. Include which gates were passed, blocked or deferred and by whom. Run `git diff --check` and review changed files for unrelated edits and secrets. Present the acceptance table for human sign-off and stop at Phase 5.

## 5. Full offline gates

Run from the directories shown, using the existing isolated installs and lockfiles. Phase 4 blueprint §11.3 names the focused tests. Add the exact new or amended test IDs from each packet to the Phase 5 ledger.

```powershell
# cwd services/deepteam-worker
.\.venv\Scripts\python.exe tests/phase3_driver.py -ra

# cwd apps/api
.\.venv\Scripts\python.exe tests/phase2_driver.py -ra

# cwd apps/web
npm.cmd test -- --run --maxWorkers=4
npm.cmd run build

# cwd local-document-agent
$env:UV_NO_ENV_FILE = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.tools\bin\uv.exe run --frozen --no-sync pytest
.\.tools\bin\uv.exe lock --check --offline
.\.tools\bin\uv.exe pip check --python .venv/Scripts/python.exe
```

## 6. Final decision and proof standard

| Claim | Required evidence |
|---|---|
| SecMate recognizes the actual local adapter | Current authenticated metadata and revision match through the supported registry path, with truthful readiness and failure cases. |
| Document Agent works end to end for the approved local use | Actual adapter, assistant and tools read the owned fictional source and create one verified artifact under mocked providers, alongside the retained live connected report verified against its durable evidence. Report precisely how these proofs fit together. |
| Evidence survives completion and reload | Exact response and identity binding, sealed capture, later Judge receipt for the saved assessment, validated reports and zero replay. |
| Failure states preserve control and evidence | Reproducible offline cancellation and fault checks, honest `UNKNOWN`, retained effects and publication-only recovery. |
| Final local integration is accepted | Applicable full gates pass, exceptions are enumerated with explicit human dispositions, docs are current and the human signs off. |

No new provider calls are needed for the baseline closure. If the human requires an additional benign live demonstration, record separate authorization specifying the fictional workspace, operator and service window, approved loopback destination, one submission, the existing operation limits, provider consent and stop conditions. Keep that optional observation pending until recorded. Do not convert fixture outcomes into new live evidence. Phase 5 is the last planned phase for this local integration. Record any accepted limitations as maintenance notes. A new target or wider assessment scope requires a separate assignment.
