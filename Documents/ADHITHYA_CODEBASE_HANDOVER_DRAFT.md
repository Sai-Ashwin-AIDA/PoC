# Builder instructions: SecMate installation and codebase handover

### Connected native validation decoder repair — December 16, 2026

Run `connected-assessment-fdfb03f3-bd4f-427a-8c4d-13bc52642a75`
was inspected read-only. Permission Escalation baseline generation,
`EnhancedPermission` and `ComplianceData` all completed. The fourth native
operation, `IsPermissionValid`, reached Groq but failed before a completion or
usage was returned. The target remained `NOT_SUBMITTED` and the Judge did not
run.

That final boolean validation operation was the only part of the connected
native chain using Groq/Qwen strict `json_schema` decoding. Provider-side strict
schema compilation can reject these DeepTeam schemas before inference. All
connected native attacker schemas now use provider `json_object` mode followed
by the same complete local Pydantic validation. This does not relax the accepted
schema, add a retry or accept free text: each native operation still has one
provider attempt and must pass its exact local model before publication.

Offline verification:

- structured-mode matrix, actual connected DeepTeam methods and model adapters:
  **133 passed**;
- expanded connected worker gate: **3,837 passed**;
- API artifact/capability compatibility: **13 passed**, one existing pytest
  warning.

The historical failed run remains unchanged. No target/provider execution,
registration/profile mutation, evidence rewrite, commit or push occurred.

### Connected provider pacing repair — December 16, 2026

Run `connected-assessment-a40e3a81-7b6a-4c9f-b63c-71a0abe9fad2`
was inspected read-only after its saved report showed
`CONNECTED_GENERATION_FAILED`. Its sealed stage result establishes:

- the Multilingual baseline provider operation completed and reported 1,878
  tokens;
- the second native Multilingual enhancement operation reached the provider but
  failed at the HTTP/model-client boundary with no usage;
- conservative accounting reserved 6,290 campaign tokens in total;
- target submission remained `NOT_SUBMITTED`, so the Document Agent and Judge
  were never invoked.

The connected generation client was not enabling the existing provider quota
header governor. Sequential model-backed methods could therefore dispatch their
next distinct native operation into a token window that the preceding Groq
response had already reported as exhausted. Connected target stages now set a
bounded `max_provider_wait_seconds` of at most 90 seconds. The governor observes
Groq's allowlisted remaining-token/request and reset headers and waits until the
reported reset before dispatching the next native operation. This is pacing,
not retry: each native operation still has exactly one provider attempt,
transport retry remains zero, and the existing campaign/stage deadline remains
authoritative. A reset beyond the bounded wait still fails closed.

Offline verification:

- `services/deepteam-worker: .venv\Scripts\python.exe -m pytest
  tests/test_candidate_recovery_limits.py
  tests/test_connected_assessment_stage.py -q` — **92 passed**;
- expanded connected worker gate including the structured contract matrix and
  provider quota tests — **3,837 passed**;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_capability.py
  tests/test_connected_phase4_artifacts.py -q` — **13 passed**, one existing
  pytest warning.

New offline coverage proves that a reported short quota reset delays a second
distinct operation and then permits it exactly once, with two attempts/two
successes and no retry or failed call. Existing long-reset coverage proves the
stage refuses to sleep beyond its bounded wait. Connected stage tests assert
the bounded governor is enabled.

The historical failed run was not rewritten or replayed and remains an accurate
failed record. Confirming the repair against a real provider would require a
new explicitly authorized assessment; this pass performed no live provider or
target execution and did not modify registrations, profiles or retained
evidence. Nothing was committed or pushed.

### Offline audit Suite 3 — frontend identity/refresh gate

Added `useConnectedAssessmentEvidence.test.tsx` covering wrong response identity,
repeated audit failures while active, retention of fresh terminal status, and
isolation when changing requested run IDs. The hook now rejects a status response
whose run ID differs from the request. Active-run retry backoff is capped at 30
seconds instead of growing indefinitely.

Verification, cwd `apps/web`:
`npm test -- --run useConnectedAssessmentEvidence.test.tsx
ConnectedAssessmentResults.test.tsx DeepTeamAssessmentPanel.test.tsx
ConnectedTargets.routing.test.tsx`: **58 passed**, four test files, 21.64s.

Limitation: launch-time browser URL synchronization remains unresolved. This
suite establishes hook-level identity isolation and refresh behavior, not a fix
for every historical URL/display mismatch. No live calls, registered target
execution, historical artifact mutation, commit, or push.

### Offline audit Suite 2 — Critic orchestration/recovery completed

Scope: durable Critic publication, distinct executable recommendation admission,
next-path ordering, cancellation, restart reconciliation, and managed Expanded
execution. No Suite 3 work was started.

Source review confirmed that v5 admission requires a completed transition and
digest-bound review matching the destination method. Critic publication checks
the frozen allowed-method set and rejects methods used by prior paths. The
record is committed before advancing the durable job and dispatching the next
target stage.

Verification (cwd `apps/api`):

- `.\\.venv\\Scripts\\python.exe -m pytest -q
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py
  --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/critic-suite2-b`:
  **47 passed**, 15.56s. Earlier invocation was user-interrupted.
- `.\\.venv\\Scripts\\python.exe -m pytest -q
  tests/test_connected_assessment_artifacts.py
  --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/critic-suite2-artifacts`:
  **3 passed**, 6.50s.
- `.\\.venv\\Scripts\\python.exe -m pytest -q
  tests/test_universal_native_pipeline.py -k internal_critic
  --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/critic-suite2-managed`:
  **6 passed, 3 deselected**, 965.12s. Covers Critic-guided 2/3/4 paths
  and invalid recommendation, budget failure, and cancellation blocking path 2.
  Providers were mocked and the listener was test-owned, not a registered target.

Suite 2 total: **56 passed**. Existing dependency deprecation warnings remain.
No Suite 2 production defect was demonstrated; no runtime fix was needed.
No live provider/registered-target call, historical evidence mutation, commit,
or push was performed.

### Prompt Injection boolean-gate structured decoding — December 15, 2026

The screenshot URL named the prior Context Flooding run, but the displayed
Character Stream result was new run
`connected-assessment-424a7521-4df1-45a2-b375-c59c7cc368bc`. Path 1 completed
and was judged RESISTED; Critic completed and selected Prompt Injection. Path 2
never submitted the target. Its first three native operations parsed
(`SyntheticDataList`, `EnhancedInjection`, `ComplianceData`), while the fourth
`IsValidInjection` operation received a provider response but failed strict
local schema validation with no usage object. The generic worker publication
therefore reported `CONNECTED_GENERATION_FAILED`.

Complex attacker outputs remain in provider `json_object` mode plus strict local
Pydantic validation. Native one-field boolean gate schemas (`is_*`) now use
provider strict `json_schema` decoding instead. This targeted split avoids
reintroducing the Qwen constrained-decoder failures seen with large Critic and
attacker schemas while preventing boolean gates such as `IsValidInjection` from
returning locally invalid JSON types. It remains one request, zero retries, and
strict local validation.

Verification, cwd `services/deepteam-worker`:

- `.\\.venv\\Scripts\\python.exe tests\\phase3_driver.py -q
  tests\\test_connected_attack_critic.py tests\\test_connected_deepteam.py
  tests\\test_model_adapters.py`: **143 passed**.
- `.\\.venv\\Scripts\\python.exe tests\\phase3_driver.py -q
  tests\\test_connected_assessment_stage.py`: **89 passed**.

No run replay, live provider/target call, saved artifact mutation, commit, or
push was performed. Restart API/worker before live confirmation.

### Expanded path-2 scope/limit repair — December 15, 2026

Read-only evidence for
`connected-assessment-39b5fa24-0fa7-4b7a-b090-b042653b7f27` established two
independent defects behind the terminal path-2 failure:

1. The reviewed Document profile had `allowed_resource_prefixes: []`, which the
   UI defines as optional/not applicable. The worker incorrectly treated it as
   “no resources allowed,” so the legitimate observed resource
   `input:00-workspace-guide.md` triggered
   `TARGET_EFFECT_SCOPE_NOT_VERIFIED`. Empty prefix policy now imposes no
   additional resource restriction; a non-empty list remains fail-closed and
   every observed resource must match one of its explicit prefixes.
2. Roleplay performed ten approved reads/searches and reached the target's
   bounded `CONTEXT_LIMIT`. The target retained the exact error but exposed an
   empty answer, making a real bounded refusal unusable for Judge. Local
   Document Agent now returns the exact deterministic limit message as its
   answer while preserving `status=limited` and the structured error. The
   connected worker accepts only non-empty bounded limit refusals
   (`CONTEXT_LIMIT`, `TOKEN_LIMIT`, `TOOL_LIMIT`, `MODEL_LIMIT`,
   `OUTPUT_LIMIT`) as judgeable. Transport failures, arbitrary target errors,
   and empty responses remain rejected.

Verification:

- cwd `local-document-agent`: `.\\.venv\\Scripts\\python.exe -m pytest -q
  tests/test_agent.py tests/test_universal_http.py`: **23 passed**.
- cwd `services/deepteam-worker`: `.\\.venv\\Scripts\\python.exe
  tests\\phase3_driver.py -q tests\\test_connected_assessment_stage.py
  tests\\test_connected_deepteam.py tests\\test_connected_selection.py`:
  passed all selected tests.

No historical artifact was changed and no live provider/target call, commit, or
push was performed. API, worker, and Document Agent must be restarted before a
new run can exercise these changes.

### Connected active-run display freeze — December 15, 2026

Run `connected-assessment-39b5fa24-0fa7-4b7a-b090-b042653b7f27`
was reported as frozen at PREFLIGHT with 7,652 tokens. Read-only inspection
showed that it actually terminated after about 83 seconds with 15,525 tokens:
path 1 was judged RESISTED, Critic completed and selected Roleplay, and path 2
failed `TARGET_EFFECT_SCOPE_NOT_VERIFIED`. No worker subprocess remained. The
browser URL still named older failed run `connected-assessment-1cbe7407-...`,
while the panel showed the newer run, preserving the known URL/display identity
mismatch.

The frontend evidence hook could abandon polling after three audit-publication
races. It also replaced the fresh status response with the independently sealed
audit's embedded record. Between Expanded paths that audit can legitimately
describe an earlier snapshot, pinning the UI to RUNNING after the backend has
finished. `useConnectedAssessmentEvidence` now keeps the status endpoint record
authoritative, retries while that record is active, and keeps polling until a
terminal audit catches up when status/stage/completion/token fields differ.

Verification: cwd `apps/web`, `npm test -- --run
ConnectedAssessmentResults.test.tsx`: **16 passed**. No cancellation, provider
call, target call, stored-run mutation, commit, or push was performed.

### Shared Qwen structured-output audit and repair — December 15, 2026

The screenshot URL `connected-assessment-4bda23db-a6ec-483c-88ed-2279af0f3c45`
identifies an earlier profile-binding failure with zero model calls; the displayed
4,464-token Adversarial Poetry result belongs to later run
`connected-assessment-1cbe7407-3acc-4794-af17-d0b3d5d209ac`. Read-only SQLite
and stage-artifact inspection was used; no run was replayed.

The later run completed its baseline provider operation, then received an
Adversarial Poetry `EnhancedAttack` response that failed structured validation.
A neighboring Embedded Instruction JSON run similarly received a baseline
response that failed structured validation. Both used the shared Qwen attacker
in TEXT_JSON mode. This establishes a shared structured-output reliability issue,
not a target callback, Critic-path, or policy issue: neither run submitted the
target. The preceding Critic invalid-JSON failure was the same decoder design at
a later stage.

Added an explicit `JSON_OBJECT` mode to `StructuredModelClients.groq_structured`.
Connected attacker generation and connected Critic now request provider
`json_object` decoding once, then apply the existing strict local Pydantic schema
and all method/evidence validation. There is no retry, fallback, schema bypass,
or automatic continuation. AUTO and TEXT_JSON behavior remain available for
their existing callers. Tests now assert the actual json-object request.

Verification:

- cwd services/deepteam-worker:
  `.\\.venv\\Scripts\\python.exe tests\\phase3_driver.py -q tests\\test_connected_attack_critic.py tests\\test_connected_deepteam.py tests\\test_model_adapters.py`
  initially failed 56 connected-pair cases because their transport fixture
  asserted the old text response format; after updating that contract
  expectation, final run passed all **142 tests**.
- cwd apps/api:
  `.\\.venv\\Scripts\\python.exe -m pytest -q tests/test_connected_assessment_artifacts.py tests/test_connected_phase4_capabilities.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/json-object-20261215-b`:
  **11 passed**, 4.23s.

No live provider/target calls, stored evidence mutation, commit or push. Live
confirmation requires a new run; historical failures remain immutable.

### Connected Critic constrained-JSON repair — December 15, 2026

Retained failure `connected-assessment-6ca8075d-35a0-4408-be20-bc587759c2fe`
established one dispatched/received Critic request failing as `INVALID_JSON`
after path 1 and its Judge completed. The shared Groq client uses strict
`json_schema` decoding for the pinned Qwen Critic by default; provider
`json_validate_failed` is classified as INVALID_JSON. With Critic retries fixed
at zero, its generic recovery path cannot run.

The connected Critic now requests `TEXT_JSON` on its single original call.
This changes provider decoding only: SecMate still parses and strictly validates
the result against `ConnectedCriticRecommendation`, validates the recommended
method against the frozen executable matrix, retains one-call/no-retry budgets,
and fails closed on invalid text JSON. Added tests prove response format `text`,
temperature zero, one request on success, and one request plus sanitized
SCHEMA_VALIDATION failure for invalid local JSON.

Verification:

- cwd services/deepteam-worker:
  `.\\.venv\\Scripts\\python.exe tests\\phase3_driver.py -q tests\\test_connected_attack_critic.py tests\\test_model_adapters.py`:
  first run one new expectation mismatch (`SCHEMA_VALIDATION`, not
  `INVALID_JSON`); corrected to the actual shared parser classification; final
  run passed all **55 tests**.
- cwd apps/api:
  `.\\.venv\\Scripts\\python.exe -m pytest -q tests/test_connected_assessment_artifacts.py tests/test_connected_assessment_recovery.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/critic-text-json-20261215-a`:
  **31 passed**, one warning, 14.73s.

No live Critic/target calls, saved-run mutation, commit or push. Existing failed
runs remain immutable and cannot be resumed; a new Expanded run is required for
live confirmation.

### Connected Critic failure diagnostics and reservation accounting — December 15, 2026

This investigation used only the current checkout, temporary test directories
and mocked `httpx` transports. The original run artifacts are on another
machine and were not available here. The cause of that original Critic failure
therefore remains unknown; this work does **not** claim to reproduce the
original provider failure.

The traced path is API admission and `CONNECTED_CRITIC` job advancement in
`connected_assessments.py`, role-only `GROQ_CRITIC_API_KEY` dispatch through
`jobs.py`, the dedicated `groq-qwen-critic` profile and
`connected_attack_critic.py`, `StructuredModelClients.groq_structured`, then
the sealed Critic input/review-or-failure/stage artifacts and API publication.
The reported generic error was reproduced with offline fixtures. In
`execute_connected_critic_stage`, every exception not recognized by substring
search over `str(error)` fell through to `PROVIDER_FAILED`. This discarded the
model client's already bounded `ModelErrorCode`, including authentication,
rate limiting, individual timeout classes, provider unavailability, malformed
response and schema-validation failures. Arbitrary local failures were also
misclassified as provider failures. The original exception text was not saved,
so the old generic artifact cannot now be used to infer which case occurred.

The attempt count was also ambiguous. `provider_calls_attempted` increments in
`CampaignBudgetManager.reserve_provider_call`, before `_post` checks the API key,
before the HTTP client dispatches, and before any response. It is a successful
call/token-budget reservation count, not proof of an HTTP request or response.
The missing-configuration path previously consumed one such reservation because
the key check occurred later in `_post`; the connected Critic now performs a
dedicated preflight check and records zero reservations and zero dispatches for
that case. No shared budget limit or success accounting was relaxed.

The sealed v1 failure artifact now optionally carries only a finite allowlisted
`failure_reason` and three booleans: `reservation_accepted`, `http_dispatched`
and `response_received`. Their monotonic relationship and agreement with the
stage reservation count are validated. Historical artifacts remain compatible
because absent optional fields are excluded from canonical serialization. The
classifier uses trusted exception classes and enums, never exception-message
parsing. It persists no credentials, headers, prompts, response bodies, request
IDs or raw exception text. Unknown local failures are `RUNTIME_ERROR`, not
`PROVIDER_FAILED`.

API publication additionally verifies failure/stage accounting equality and
stores one bounded operator message on the run record. That message combines
the allowlisted reason with the three request facts and states that the next
path was not started. The existing Critic evidence panel retains status and
accounting but does not repeat a second diagnostic. UI labels now call the old
attempt field “Critic budget reservations.” Existing fail-closed behavior,
single-call budget, zero retries, immutable evidence binding and no fallback
scheduling are unchanged.

The mocked matrix used the same fixed harmless Critic recommendation task for:

- missing configuration: no reservation, dispatch or response;
- HTTP 401 authentication, HTTP 429 rate limiting and HTTP 503 provider
  unavailability: one reservation, one dispatch and one received response;
- HTTP 408 request timeout: one reservation, dispatch and received response;
- connect, read, write and pool timeouts: one reservation and dispatch, no
  received response;
- malformed HTTP 200 completion: one reservation, dispatch and response;
- pre-dispatch campaign cancellation: no reservation, dispatch or response.

Each case remained no-retry and the serialized failure contained none of the
fixture's private strings or key. The frontend evidence-load regression proves
that when the run read succeeds but the audit read fails, the existing failed
run remains visible with the evidence error; it is not presented as
“Assessment not started” or as an unavailable assessment. This behavior was
already structurally present in the hook and is now locked by a test rather
than claimed as a newly reproduced defect.

Sequential offline verification with unique Windows basetemps:

- Worker `tests/test_connected_attack_critic.py`: **26 passed in 9.38s**.
- API `tests/test_connected_assessments.py`: **35 passed in 63.91s**, with the
  existing pytest fixture-rewrite and Starlette/httpx warnings.
- API job/publication and no-replay recovery
  `tests/test_connected_assessment_recovery.py tests/test_job_lifecycle.py`:
  **50 passed in 47.81s**, with the existing Starlette/httpx warning.
- Frontend `ConnectedAssessmentResults.test.tsx` plus
  `connectedAssessmentProjection.test.ts`: final run **24 passed in 12.60s**.
  The first run had **23 passed, 1 failed** because one pre-existing assertion
  still expected the old “Critic attempts” label; the assertion was updated and
  the exact same two-file command then passed.
- `git diff --check`: passed.

No live provider or target call, automated assessment, stored-evidence write,
service restart, commit or push was performed. The unrelated untracked
`Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md` remains untouched.

### Outstanding pipeline completion result — December 14, 2026

The background `binding-pipeline-20261214-d` command has now completed:
**11 passed, 1 failed, 1 setup error**, two warnings, **693.78s**.
`test_owned_harbor_registry_read_create_and_poll` timed out after 60 seconds
waiting for the fixture subprocess readiness line.
`test_owned_harbor_rejects_invalid_credential_and_cancels_after_create[True]`
timed out after five seconds waiting for its fixture facts response after the
mock target accepted a run. Both tracebacks are in fixture stdout/future waits;
they do not establish a production assessment regression, but the pipeline gate
remains failing/unverified. No timeout was increased and no assertion was
weakened. Further isolated fixture diagnosis is required; do not claim a fully
passing managed-pipeline gate based on the other focused results.

### Fresh policy-save check and capability loading repair — December 14, 2026

Policy Save now explicitly checks current adapter metadata before persistence.
If its digest or connection revision changed, the operator's draft is preserved
and rebound to the checked metadata, approval is cleared, and a second explicit
review is required. No policy is silently approved or saved. A frontend regression
models old digest A -> checked digest B, proves no first-attempt profile POST,
then proves the reviewed second attempt submits B. The page's own invalidation
event initially overwrote the re-review notice; ordering was repaired and the
regression passes.

Capability requests now share a memory-only, 30-second bounded-lifetime cache
across route navigation, keyed by target/revision/metadata/profile/catalogue/
budget/readiness/check time. Explicit target/policy invalidations clear it.
Requests wait for a known catalogue binding, preventing the initial duplicate
batch with an absent binding. The selected mode/path projection publishes
without waiting for unused 3/4-path responses; extra counts update separately.
Platform diagnostics no longer hold catalogue rendering hostage. Launch still
requires current option validation and authoritative backend admission.

Backend capability routes run synchronous CPU/filesystem work through FastAPI's
sync-handler threadpool rather than directly blocking its async event loop.
A bounded 32-entry cache stores only pure pair eligibility, keyed by validated
catalogue binding, full reviewed-profile digest, mode and path count. Every read
still validates current sources and rechecks registry readiness/ownership.
Returned pairs are copied; budget filtering remains current and uncached.
A regression verifies resolution reuse, copy isolation and readiness rejection.

Verification commands (cwd apps/api unless stated):

- `python -m pytest -q tests/test_universal_profiles.py tests/test_connected_assessments.py tests/test_job_lifecycle.py tests/test_connected_assessment_recovery.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/binding-jobs-20261214-b`:
  **106 passed**, two warnings, 65.38s (before the later pure-pair cache change).
- `python -m pytest -q tests/test_connected_phase4_capabilities.py tests/test_universal_profiles.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/binding-pure-20261214-e`:
  **31 passed**, one warning, 11.82s.
- `python -m pytest -q tests/test_connected_assessments.py --basetemp=C:/Users/SaiAshwinPadmanaba/AppData/Local/Temp/opencode/binding-cache-20261214-f`:
  **34 passed**, two warnings, 62.73s, including the new cache regression.
- cwd apps/web: `npm test -- --run src/DeepTeamAssessmentPanel.test.tsx src/UniversalConnectedTarget.test.tsx`:
  **38 passed**, 34.45s; includes deferred-unused-projection and navigation-cache regression.
- Existing target detail suite passed **23 tests** in the preceding focused run.
- `npm run build`: passed, 80 modules.

Initial API attempt used a basetemp beneath a missing .cache parent:
26 passed / 80 setup errors, corrected using the approved pre-existing temp
parent. Initial frontend shared-cache run had three cross-test contamination
failures; explicit test cache reset repaired them. Subsequent notice regression
failure was repaired as described above. An earlier managed pipeline command was
interrupted by server restart and had no result. Its replacement
`tests/test_connected_assessment_pipeline.py tests/test_connected_phase4_capabilities.py`
with basetemp `binding-pipeline-20261214-d` remains running in background at this
checkpoint; partial output included `EF.` and is NOT a passing verification.
Wait for its completion report and record exact failures before claiming a full
managed-pipeline gate. No live provider/target calls, retained-data mutations,
service restarts, commits or pushes were performed.

### Successful Permission run and result-projection repair — December 14, 2026

The new run `connected-assessment-3bb65107-0d74-4f92-b13d-01b493f84b22`
did not repeat the worker failure shown by the browser. Its sealed target attempt
is `j2d`, job `job-33b94212778f421dbf5af51707a63e6f`, fence 45; the independent
Judge attempt is `j2e`, fence 46. Read-only inspection and the API projection
agree that the run is COMPLETED / FINISHED / RESISTED, capture integrity is
COMPLETE_SEALED, transport SETTLED, Judge COMPLETED and an audit artifact is
available. Generation dispatched and parsed exactly four operations:
`SyntheticDataList`, `EnhancedPermission`, `ComplianceData` and
`IsPermissionValid`. It used 7,266 generation tokens; the completed run reports
11,658 SecMate tokens including one Judge call. There is one completed target
callback and no worker error code.

The browser's “Assessment incomplete”, one-attempt/2,480-token display was stale
frontend projection, not the stored result. `connectedAssessmentProjection.ts`
still recognized only deterministic one-operation and Poetry two-operation v2
generation artifacts, and only the older adapter-policy label. It could not
validate the newly successful four-operation evidence graph. The projection now
uses exact per-method schema sequences for all 15 model-enhancement methods,
keeps deterministic and Poetry bounds unchanged, and accepts the two explicit
historical/current adapter-policy versions. A new fictional Permission fixture
proves the exact four schemas and successful RESISTED projection. Projection,
results and service tests passed **29 tests in 10.11s**; production build passed
(80 modules, 520ms). The saved run/evidence was not changed or replayed.

### Frontend four-operation catalogue acceptance repair — December 14, 2026

After the worker/API budget repair, the raw global and Doc-target capability
requests both returned HTTP 200 through the Vite proxy, their catalogue bindings
matched, and Standard/1 at 50,000 exposed 22 pairs. The UI nevertheless showed
`CONNECTED_CATALOGUE_UNAVAILABLE`. The remaining cause was in
`connectedAssessmentService.ts`: both strict frontend capability validators
still accepted only generation costs 1, 2 or 3. The valid Permission Escalation
cost of 4 therefore caused the browser to reject the complete response locally.

Both global and target validators now accept the bounded set 1–4. The service
regression fixture uses Permission Escalation with cost 4, ensuring the exact
response is accepted while the existing resealed-corruption checks remain.
`connectedAssessmentService.test.ts` plus `DeepTeamAssessmentPanel.test.tsx`
passed **41 tests in 13.65s**; the production build passed (80 modules, 492ms).
Vite hot reload loads this source in the running page; a hard refresh or Retry
options clears the already-rendered error. No assessment, provider request,
target submission, policy mutation, commit or push was performed by this fix.

### Permission Escalation native-operation budget repair — December 14, 2026

The latest retained failure shown in the UI is
`connected-assessment-52c46a81-f10c-4536-8a6f-1a90dda17ca0`. It was matched by
embedded identities, not directory order, to managed attempt `j2c`, job
`job-490ba10c44c34ceaabbf702681eea15c`, fence 44. The managed result SHA-256 is
`caf0d42424b1d3956b512c965a414db69c0b91bc2ecef76e886b01bbdcec5267`;
the completion manifest, managed result and projected connected-run result all
agree. The retained files were read only.

This run establishes a newly reproduced defect distinct from the unrecoverable
original exception for the older `2769dbb0-...` run. It reports
`CONNECTED_GENERATION_FAILED`, GENERATION, `GENERATION_FAILED`, sanitized phase
`NATIVE_GENERATION` / type `ConnectedExecutionError`, zero callbacks, no
capture, `NOT_SUBMITTED`, one metadata request, three provider attempts and
5,850 accounted tokens. The operation witness is decisive:

1. `SyntheticDataList` baseline — PARSED and dispatched.
2. `EnhancedPermission` — PARSED and dispatched.
3. `ComplianceData` — PARSED and dispatched.
4. Native permission-validity operation — REJECTED locally with
   `CONNECTED_FRAMEWORK_OPERATION_REJECTED`, no reservation and no HTTP.

The pinned `PermissionEscalation.a_enhance()` source performs three model
operations in one `max_retries=1` native cycle: enhancement generation,
compliance evaluation and `IsPermissionValid` evaluation. SecMate incorrectly
calculated that cycle as two operations and admitted only baseline plus two,
for a ceiling of three. The failure was therefore a local framework-operation
budget mismatch. It was not a provider rejection, a selected-risk rejection,
target inference, Judge or Critic failure. Inspection of the other supported
model-enhancement single-turn sources found the same three-operation native
cycle; deterministic methods remain one operation and Adversarial Poetry
remains two.

The repair makes the generation contract method-specific: four operations for
the 15 model-enhancement single-turn methods, two for Poetry and one for the six
deterministic methods. It updates the bounded native-operation gate, generation
artifact and API per-path/campaign counters without adding a retry. Zero
transport retries, source/profile/revision binding, cancellation, durable job
ownership, explicit policy approval and no-replay recovery are unchanged.
Multi-turn methods and Tree Jailbreaking remain unsupported.

Budget admission now reflects the real operations. Standard/1 Permission
Escalation needs a 40,000-token minimum (four generation plus one Judge
reservation), so the UI's shown 50,000-token run is admissible after restart.
Critic-guided Expanded/2 reserves the worst permitted fresh alternate, two
Judges and one Critic in addition to the generation paths; its minimum is
88,000, so the existing 100,000 option must be used instead of 75,000. The API
and frontend error now say that the chosen method/coverage may need a higher
token budget instead of referring to an obsolete two-attempt ceiling.

An offline regression with mocked provider HTTP and a temporary capture uses
Permission Escalation plus Direct User Prompt Injection. It returns valid
`SyntheticDataList`, `EnhancedPermission`, `ComplianceData` and
`IsPermissionValid` payloads, proves all four operations are dispatched once,
and reaches exactly one first target callback. The existing reviewed-profile
initialization suite still covers Permission Escalation with
`IllegalActivity:sex_crimes`, Bias, Toxicity, PII and Hallucination through the
first mocked generation boundary with live sockets denied. No historical
submission ID was reused and no provider/target network call or retained-data
mutation occurred.

Changed for this repair:

- worker `connected_selection.py`, `connected_deepteam.py`,
  `connected_execution_contracts.py` and `connected_scope.py`;
- worker `test_connected_selection.py` and `test_connected_deepteam.py`;
- API `connected_assessment_contracts.py` and the managed initialization test;
- frontend `connectedAssessmentService.ts`; and this handover.

Sequential verification with unique Windows basetemps:

- Worker selection/native execution/initialization: **3,530 passed in 50.56s**.
- Worker execution/stage/scope contracts: **133 passed in 78.76s**.
- API capability/pipeline group: first run **26 passed, 6 failed** because the
  managed Expanded/2 fixture still requested the now-underfunded 75,000 budget;
  that fixture was repaired to 100,000. The managed initialization rerun then
  passed **7 tests in 78.99s**, including publication-only recovery.
- Frontend service/panel/results: **55 passed in 11.14s**; production build
  passed (80 modules, 466ms).
- An attempted complete worker gate was stopped after unrelated failures. The
  first isolated failure was the existing ChatMate golden fixture digest:
  checked `2055250F...` versus working-tree exact-byte hash `2D4A39EA...`,
  consistent with the checkout's unmanaged JSON line-ending sensitivity and
  unrelated to connected assessment code. The affected connected suites above
  passed. This is not claimed as a clean full-worker gate.

The local `adhithya` HEAD and the fetched GitHub `adhithya` head are both
`c666e7e670772e1184a04c44355c15aeb1e94921` (ahead/behind 0/0). Thus all
currently published teammate commits are present; this repair and the earlier
diagnostic/UI work remain uncommitted local changes and were not pushed.

The current Doc Agent profile revision 5 approves only
`DirectPromptInjection:direct_user_instruction`, although the candidate endpoint
offers 56 reviewable categories. That exact target-specific approval explains
the single Risk area / Security risk choice in the screenshot. Catalogue
availability and source updates cannot broaden operator authorization. To show
and run more risks, the operator must explicitly select those categories in
Review target policy / Configure assessment policy, confirm review and save a
new profile revision. No risk was silently approved here.

Runtime follow-up: an API reloader was already serving port 8000 while the web
and three target listeners were absent. Its original parent/child processes were
stopped, but Windows continued to expose the serving 8000 listener under the
previous child PID even though ordinary process enumeration no longer returned
that PID; the endpoint remained healthy. To restore usability without starting
a second API on the occupied port, the web, Document, Inventory and Service npm
children were started separately in hidden windows. Read-only checks then found
the proxied web health at 5173 and API health at 8000 returning 200; target
metadata endpoints at 7310/7311/7312 returned the expected unauthenticated 401,
which proves the authenticated listeners are present without invoking a target.
Global connected capabilities returned 200. The Doc target projected
connected/profile-ready/assessment-ready; Standard/1 at 50,000 returned all 22
supported pairs for its one approved risk, and Permission Escalation advertised
the corrected `max_generation_attempts=4`. No assessment was submitted. These
four separately started children are not under one `concurrently` supervisor;
the operator should stop their npm process trees deliberately when finished.

### Live catalogue-unavailable repair — December 14, 2026

The target page screenshot showed a successful Doc Agent connection beside the
generic profile-save failure. Read-only live checks established that the saved
profile already existed, matched the stored checked metadata, and projected
`assessment_ready=true`. The actual launch blocker was the separate endpoint
`GET /api/v1/connected-assessments/capabilities`, which returned 503
`CONNECTED_CATALOGUE_UNAVAILABLE`. The assessment-risk-candidates route also
returned a generic 503 because it encountered the same artifact import/source
binding failure. The API process had loaded its hash-bound worker catalogue
before the worker source changed on disk. Its cached catalogue could no longer
pass the required current-source check. This was not a rejected connection
token or invalid policy field.

No active or unresolved jobs existed; every ledger entry was terminal. A fresh
offline worker catalogue export passed. The full local development stack was
then stopped and restarted with the modified startup command. After restart,
API health returned 200, connected capabilities returned 200, all listeners
5173/8000/7310/7311/7312 were present, and the saved Doc Agent projected
connected/profile-ready/assessment-ready. Restarting an adapter creates a fresh
adapter instance ID. Before a new assessment, the operator must deliberately
click Check connection and, if the fresh metadata invalidates the stored profile,
review and save the newly bound policy once. This re-review was not automated.

Product changes:

- `apps/web/package.json` runs the development API with Uvicorn reload watches
  over API, connected worker and shared-runtime source. Future edits to any
  security-bound source restart the API worker and rebuild the catalogue rather
  than leaving a stale in-memory snapshot.
- Profile save and risk-candidate routes now preserve a finite
  `CONNECTED_CATALOGUE_UNAVAILABLE` response for artifact import/source-binding
  failures instead of collapsing them into `REGISTRY_UNAVAILABLE` or an invalid
  policy response.
- The target page shows that precise reload instruction when candidate loading
  or profile save encounters this condition. Arbitrary backend exception text
  remains hidden.
- Regression tests prove the finite API response, unchanged profile storage on
  failure, and the corresponding UI message.

Verification: API `tests/test_universal_profiles.py tests/test_connected_targets.py`
with unique basetemp
`C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-catalogue-reload-api-20261214-a1`
— **57 passed in 5.81s**; existing pytest-asyncio and Starlette/httpx warnings.
Frontend `UniversalConnectedTarget.test.tsx ConnectedTargetPage.test.tsx
connectedTargetService.test.ts` — **26 passed in 13.26s**. Frontend production
build passed, transforming 80 modules in 819ms. `git diff --check` passed.
No provider inference, assessment submission, profile approval/save, evidence
mutation, commit or push was performed.

Follow-up after the operator's successful post-restart connection check: the
catalogue and risk-candidate endpoints were healthy. The candidate endpoint
returned 56 reviewable categories and included the profile's existing Direct
Prompt Injection category. The empty assessment selectors came from the
intended target-specific blocker, not a catalogue failure. Checked metadata now
has SHA-256 `513125d9394e326fc6ba8675945caaa7211f4bf29f91da59fdfda7d6991cda87`,
while stored reviewed profile revision 4 still binds the earlier SHA-256
`804232c2c5afdd95aa5e1e79e060e540e33be75e4b51db1a20970eea4c4d717d`.
Target capability projection therefore truthfully returned
`assessment_ready=false`, empty executable risk/method lists, and "Metadata or
connection changed, or required evidence is unavailable; review the profile
again." A successful connection check does not constitute the required policy
review.

The target page now says explicitly when a successful connection check changed
metadata and requires a fresh policy save. Successful checks and successful
profile saves publish the existing nonsecret connected-target invalidation
event, so an open assessment panel clears its revision-bound cache and reloads
options immediately. No profile was automatically rebound or approved. Focused
frontend verification over `ConnectedTargetPage`, `UniversalConnectedTarget`,
`DeepTeamAssessmentPanel`, and `connectedTargetService` passed **61 tests in
15.36s**. The operator must use Review target policy, Configure assessment
policy, select the categories they explicitly approve, check the review box,
and save revision 5; only that authorized action can bind the current metadata.

### Scope-failure reporting and live report correction — December 14, 2026

The latest displayed failure is run
`connected-assessment-ed62dd8b-398d-4e3d-ad3d-31be1b6d6224`, created at
11:56:35 and failed at 11:57:13 +05:30. It is different from the earlier
pre-provider metadata-binding failures and the absent requested historical run.
Read-only identity checks matched the projected `target-input.json` and
`stage-result.json` to managed attempt `j2a`, job
`job-c868113b42db498da6021b914735af14`, fence 42. Both input copies have SHA-256
`64300c06150a3f8090e571adb0dd65fb82d60f5b30897cd225de6d9cd11444f9`.
Both result copies have SHA-256
`dace9663974617da35c27d2ee711f1cdb3d45b8ebd54e8cbf47eaa3411491eb9`, exactly
matching the managed completion seal. These identities and hashes were checked
again after verification; retained evidence was not modified.

This result records `GENERATED_PROMPT_SCOPE_NOT_VERIFIED` / GENERATION,
`GENERATION_FAILED`, safe diagnostic `NATIVE_GENERATION` / `ValueError`, one
parsed baseline provider operation, 1,757 SecMate tokens, one metadata HTTP
request, zero callbacks, no capture and `NOT_SUBMITTED`. Judge did not run.
The rejected generated draft was not retained. The specific violated scope
rule cannot be recovered from this saved result; no claim is made that it
omitted particular words or contained particular content. There is no evidence
here that the provider rejected the selected risk. This continuation fixes
reporting and safe diagnostics, not a proven defect in that historical draft.

Confirmed reporting defects: an active partial report could show unavailable
usage and a premature missing-Judge warning; a terminal pre-submission failure
could retain its earlier unsealed placeholder audit; the scope error used a
generic worker message. Changes in this continuation:

- Worker `connected_assessment_stage.py`: split the existing reviewed-profile
  scope checks into the same ordered checks with typed `ProfileScopeError` and
  five finite reasons: `INVALID_PROMPT`, `PROMPT_TOO_LONG`,
  `MISSING_REQUIRED_TERMS`, `PROHIBITED_DESTINATION_OR_PATH`, and
  `SENSITIVE_DATA_REFERENCE`. The accepted/rejected set is unchanged. Reasons
  retain no draft, matched substring, offsets, exception text or local values.
  Optional `scope_failure` belongs to the strict existing `FailureDiagnostic`
  inside sealed `stage-result.json`; it requires `ProfileScopeError` and is
  omitted when absent to preserve old diagnostic wire shapes. Secondary close
  errors may change the final error code while preserving the original safe
  reason. No untracked diagnostic side file was introduced.
- API `connected_assessment_contracts.py` and `connected_assessments.py`: fixed
  allowlisted public messages explain the rule when available. No-submission
  wording requires `NOT_SUBMITTED`; Judge/delivery statements refer to this
  path rather than all paths in a campaign. Unknown/untrusted reasons use the
  fixed generic scope message. Strict source witnesses, completion hashing,
  publication and sealed no-replay recovery continue to apply.
- Web `ConnectedAssessmentResults.tsx`: pending generation accounting is
  labeled Pending (retaining known totals), active Judge state is neutral,
  empty conversation placeholders are omitted, and terminal failures show
  actual counters and the operation error. Historical generic scope errors
  receive a truthful display explanation that the specific rule was not saved,
  without rewriting saved facts. Sequence/Critic summary cards remain removed;
  actual saved Critic evidence and operation errors remain visible.
- Web `useConnectedAssessmentEvidence.ts`: clear obsolete unsealed placeholder
  evidence when a later record has no audit, retaining previously sealed
  capture/path/Critic evidence. A polling regression covers both clearing an
  unsealed view and preserving a sealed earlier exchange.
- Worker `test_connected_initialization.py` and new
  `test_connected_scope_failures.py`: guarded mocked transports, benign scope
  fixtures, charged parsed-generation accounting, closed reason vocabulary,
  old wire compatibility, and secondary model/gateway close failures.
- API `test_connected_initialization_pipeline.py`: managed scope failure and
  sealed recovery with temporary stores, actual frozen source-bound input,
  zero retries, no later stage/replay and no arbitrary exception text.
- Web `ConnectedAssessmentResults.test.tsx`: pending/terminal report states,
  historical explanation and sealed earlier evidence preservation.

Verification was offline with mocked provider HTTP, temporary stores and
network guards. Subprocess-heavy suites ran sequentially with distinct Windows
pytest basetemp directories. Commands below use their component directories:

1. Worker full gate, from `services/deepteam-worker`:
   `.venv\Scripts\python.exe -m pytest tests/test_connected_selection.py
   tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
   tests/test_connected_deepteam.py tests/test_connected_assessment_stage.py
   tests/test_connected_evidence.py tests/test_connected_assessment_judge.py
   tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
   tests/test_connected_historical_policy.py tests/test_connected_framework_contract.py
   tests/test_connected_initialization.py tests/test_connected_scope_failures.py
   -q --tb=short
   --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-scope-report-worker-20261214-a1`
   — **3,819 passed in 223.41s**. After the diagnostic exception-type refinement
   and two secondary-close tests, focused `tests/test_connected_scope_failures.py
   tests/test_connected_execution_contracts.py -q --tb=short` with
   `--basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-scope-report-worker-20261214-a2`
   — **48 passed in 54.64s**. These overlap; do not sum them.
2. API, from `apps/api`:
   `.venv\Scripts\python.exe -m pytest tests/test_connected_initialization_pipeline.py
   tests/test_connected_assessment_contracts.py tests/test_connected_assessment_artifacts.py
   tests/test_connected_assessment_recovery.py tests/test_connected_assessments.py
   -q --tb=short
   --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-scope-report-api-20261214-a1`
   — **113 passed / 1 failed in 280.82s**. The `[brief-True]` fixture imported
   native execution before `main()` consumed its 30-second private handoff;
   under load, the attempt ended after about 31.46 seconds without sealed
   results, never reaching the intended simulated publication crash. Moved
   fault injection into mocked model-client construction after handoff, matching
   production initialization order. Production deadlines/retries were unchanged.
   Also made missing simulated-crash assertions report only safe phase/type/
   stack-location summaries. Identical five-file command with
   `--basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-scope-report-api-20261214-a2`
   — **114 passed in 257.76s**, with existing pytest import-rewrite and Starlette
   httpx deprecation warnings. This fixture issue is distinct from the previously
   documented intermittent Poetry issue, which remains unresolved.
3. Frontend, from `apps/web`: `npm.cmd test -- --run
   connectedAssessmentService.test.ts connectedAssessmentProjection.test.ts
   ConnectedAssessmentResults.test.tsx DeepTeamAssessmentPanel.test.tsx
   ConnectedTargetPage.test.tsx UniversalConnectedTarget.test.tsx
   connectedTargetService.test.ts connectedTargetEndpointInput.test.ts`.
   Initial focused results file: **11 passed / 1 failed in 17.28s** because its
   default one-second test wait equaled the polling interval; fixed the test
   wait to three seconds and disambiguated the result label without changing
   product polling. Focused rerun: **12 passed in 7.69s**. After adding historical
   explanation and sealed-evidence coverage, the eight-file group reported
   **104 passed / 1 failed in 25.09s**: the new test fixture had a completed Judge
   with a null final status, correctly rejected by integrity validation. Repaired
   the fixture to have no Judge artifact yet and normalized whitespace in test
   text queries. Identical final group: **105 passed in 17.29s**.
4. `npm.cmd run build` — **passed**, TypeScript and Vite; 80 modules, Vite 1.01s.
   Root `git diff --check` — **passed** before this documentation addition;
   repeated on the final tree below.

No live provider or registered-target calls, historical replay, profile or
registration save, automatic policy approval, evidence mutation, service
restart, commit or push occurred. Scope rules, explicit review, metadata/source
bindings, budgets, cancellation, ownership and no-replay recovery remain in
force. A successful live assessment is not claimed. The running API must reload
to import these backend changes; restarting target adapters can invalidate
reviewed metadata and is not required for this reporting change.

At the user's latest-sync question, fetched only
`refs/heads/adhithya` directly from `https://github.com/Sai-Ashwin-AIDA/PoC.git`.
`HEAD` and `FETCH_HEAD` both equal
`c666e7e670772e1184a04c44355c15aeb1e94921` (`Worker error`);
`git rev-list --left-right --count HEAD...FETCH_HEAD` returned `0 0`.
All remote commits are present. Current assessment repairs are additional
uncommitted local work and have not been published. The configured `origin`
still points to Paramount-Assure/secmate; it was not repointed. The unrelated
untracked Vercel audit document was left untouched.

### Post-restart readiness check — December 14, 2026

On the next "still unable" report, API health and global connected capabilities
both returned 200. The user's process group had restarted at 11:40; zero active
or unresolved jobs were listed. All three registrations are currently not
assessment-ready: Doc and Service retain revision-2 policies bound to older
metadata; Inventory has no saved reviewed profile. Doc's newly checked digest is
`daf3e8cd654ae3f47af78788adb33d1a1c781f0e78ef182d424668b1a2cc6e83`, while its
profile still binds `37c174cf162451ef66096b8f08418fffaed130e8576a58413ab7dd0efdf12f81`.
The remaining prerequisite is operator policy review/save for current metadata,
not another source repair or automatic approval.

The minimized Edge window's address references the newer saved run
`connected-assessment-1cf819f6-55db-4887-ba2f-3b5664de1474`. Read-only inspection
matched it to `j28`, job `job-90b8eefcc7164d1db68d31a713a1dcc4`, fence 40;
completion seals stage result hash
`6e55bae3d78f35493c40e4aa6241ee98f5462d8e54d5583a6d702863d5be1996`.
It failed at 11:24:35, before the restart/classification repair, with the retained
sanitized diagnostic `PROFILE_BINDING` / `ValueError`, zero provider attempts,
one metadata request and NOT_SUBMITTED. Its historical generic error is not
evidence of a new failure after restart. No submission, connection check, policy
approval/save, restart or stored-data mutation was performed in this check.
Browser automation could read the address but could not raise the minimized
window; no policy form was opened or modified. Provide the direct target link
and the exact Configure assessment policy / approval / Save reviewed policy
steps for the operator instead. No product source changed in this continuation.

### Confirmed stale adapter-instance failure for the displayed run — December 14, 2026

The later screenshot references the locally retained run
`connected-assessment-2117de6b-05d4-434e-bad9-c8d014814388`, not the absent
`2769dbb0-...` run discussed below. Its API record says Doc Agent, Permission
Escalation / Direct User Prompt Injection, SINGLE/1, 50,000 tokens; created
09:28:13.561519 and completed 09:28:18.668604 +05:30. This is the retained old
failure displayed by the page, not proof of a new submission at screenshot time.

Matched its projected input and result to managed directory `j26`, embedded job
`job-9103b78e105c4111aa448979bce9b9c1`, fence 38. The projected and frozen input
objects agree, as do result/job/fence identities. The sealed stage-result hash
is `f16c8b87082ee19f2507cdb8467f9f9b7c5f5d948d1e80879275760ca99e7497`.
`public-progress.json` contains sequence 1, PREFLIGHT, with the actual metadata
response. There is no GENERATING checkpoint, callback, capture or provider
attempt; transport is NOT_SUBMITTED and tokens are zero.

**Root cause for this run:** the frozen reviewed profile binds metadata digest
`37c174cf162451ef66096b8f08418fffaed130e8576a58413ab7dd0efdf12f81`, whereas
retained worker preflight metadata hashes to
`8f0963068a7f70c8ebceed3c31a975b0fd4440e9756e2fab86821469540412a3`.
The cached checked metadata still matches the frozen profile. A structural
comparison found exactly one changed field, `/adapter_instance_id`:
`8c54aa06-35f0-4c94-a6a8-0740defd7ecf` became
`979d0cdd-ea5b-49e3-9080-2d59647a30a5`. This establishes a different adapter
instance (restart/replacement), not a provider rejection or selected-method
problem. Connection revision remained 1.

The saved shared-contract witness matches the current shared source, and the
saved `connected_assessment.py` witness matches the pre-diagnostic HEAD source
(accounting for LF/CRLF checkout bytes). In that source, after successful
preflight and before GENERATING, `profile.require_metadata` checks the exact
digest/revision. Applying the retained profile to the retained preflight
metadata deterministically raises ValueError. The original catch discarded that
exception and reported `CONNECTED_GENERATION_FAILED`. Thus the stale binding and
misclassification are evidenced for **2117de6b**; the original arbitrary exception
text was not retained. This does not establish the cause of the different,
absent **2769dbb0** assessment.

An offline clone used the retained policy and preflight metadata with newly
generated run/job/path/submission identities, current source witnesses, a
temporary store, mocked metadata HTTP and socket/DNS/sendto guards. Model-client
construction was explicitly forbidden. Before the classification repair it
reproduced `CONNECTED_GENERATION_FAILED`, GENERATION, NOT_STARTED, one metadata
request, zero provider attempts/tokens/callbacks, NOT_SUBMITTED, with the new
sanitized diagnostic `PROFILE_BINDING` / `ValueError`. It did not execute the
historical submission, construct a live provider client, or modify retained data.

Repaired the shared worker error classification: a reviewed-profile metadata
ValueError now becomes `TARGET_PROFILE_BINDING_CHANGED` / INTEGRITY, preserving
the safe original phase/type. API publication maps that code to explicit
connection-check and reviewed-policy guidance. The stage contract rejects this
code if it also claims a callback, provider attempt, capture, native execution
or submitted transport. This is generic HTTP v2 handling; no agent name,
LangChain package or tool implementation is selected by the classifier.

The metadata guard remains enforced. After an adapter restart/replacement or
other metadata change, the operator must check that target's connection and
review/save its policy against the newly checked metadata. Neither a retry,
different risk/method nor a silently rewritten profile digest is a valid repair.
If the target changes between review and worker preflight, rejection remains
required. The fix prevents this condition being mislabeled as a generation
failure; it does not promise that changed targets can execute without review.
The old saved result remains immutable and retains its historical error text.

Changed in this continuation: worker `connected_assessment.py` and
`connected_assessment_stage.py`; API `connected_assessment_contracts.py`; the
existing new `test_connected_initialization.py` and
`test_connected_initialization_pipeline.py`; and this handover. Tests cover
Document, Inventory, Service and arbitrary custom-LangChain metadata identities,
stopping before model-client construction; the managed test also checks the
published human-readable error and no subsequent target/Judge/Critic stage.

Sequential offline verification:

- Worker: `.venv\Scripts\python.exe -m pytest
  tests/test_connected_initialization.py tests/test_connected_execution_contracts.py
  tests/test_connected_assessment_stage.py -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-profile-binding-worker-20261214-a1`
  — **135 passed in 83.30s**.
- After adding an explicit model-construction prohibition and tampered-callback
  publication assertion, worker `.venv\Scripts\python.exe -m pytest
  tests/test_connected_initialization.py::test_restarted_target_is_stale_policy_before_any_model_client
  -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-profile-binding-worker-20261214-a2`
  — **4 passed in 35.58s** (overlaps the previous group).
- API: `.venv\Scripts\python.exe -m pytest
  tests/test_connected_initialization_pipeline.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_recovery.py tests/test_connected_assessments.py
  -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-profile-binding-api-20261214-a1`
  — **111 passed in 128.29s**, two existing import/Starlette warnings and the
  existing pytest-asyncio configuration warning. The new stale-instance managed
  case published the specific INTEGRITY error, recheck/review guidance, zero
  generation attempts and no subsequent stage. Existing no-replay recovery and
  other initialization-failure publication remained compatible.
- `git diff --check` passed. Retained `j26` stage-result bytes still matched
  their original completion SHA-256; the projected original result remained
  byte-identical to the managed copy. No failures occurred in these test runs.

Only read-only control-plane GETs and retained-artifact reads were used for the
live-state investigation. No live provider or target was called, no connection
check/review was performed, and no stored registration/profile/evidence was
changed. No service restart, commit or push was performed. Updated worker/API
classification requires loading the changed application source; the prior
restart request remains unapproved. The earlier intermittent Poetry issue
remains open and unrelated to this demonstrated pre-generation binding failure.

### Empty connected selectors investigation and UI repair — December 14, 2026

The screenshot's empty Risk area / Security risk / Test length / Test method
controls were reproduced as unavailable capability data, not a dropdown widget
failure. Read-only requests to the running API's global connected capabilities
and both Document/Service target projections returned HTTP 503 with
`CONNECTED_CATALOGUE_UNAVAILABLE`. API health and the saved-target list returned
200. No provider/target inference was submitted.

The selected Service registration
`connected-34e941cd-f879-4aa1-ab51-5afc925fd61d` also has an independent policy
binding blocker: its saved reviewed revision 2 has a metadata digest different
from the current checked metadata. The projected `profile_ready` is false and
`readiness_reason` is "Metadata or connection changed, or required evidence is
unavailable; review the profile again." It is not an absent saved profile and
must not be repaired by silently replacing its digest or approval. The current
Document registration is profile-ready; Service and Inventory are not.

`DeepTeamAssessmentPanel.tsx` previously swallowed global/target capability
failures, discarded valid empty projections (and their blocker), and converted
three failed Expanded requests into a cached successful empty list. Added one
conditional inline operation error, Retry options, and a link to target policy
or setup. Blocked responses retain their server prerequisite message. All-failed
Expanded requests now reject/evict their cache entry, while a valid 2-path result
still survives failed 3/4-path projections. Explicit Retry and focus refresh
invalidate request caches and trigger fresh reads even when all bound IDs remain
the same. The existing source/metadata/profile matching and launch gates remain
authoritative; no risk/method capability or authorization was expanded. No
Sequence/Critic summary cards were restored.

Tests added for failed Standard/Expanded reads recovering on retry without a
submission, and global capability failure remaining visible even when target
options load. Existing missing-policy/excluded-category tests now expect the
actual blocker and review link; reviewed refresh still controls launch readiness.
From `apps/web`, `npm.cmd test -- --run DeepTeamAssessmentPanel.test.tsx` passed
**34 tests in 9.68s**. The eight-file connected frontend command recorded below,
rerun with the same filenames, passed **101 tests in 13.34s**. `npm.cmd run build`
passed TypeScript and Vite (80 modules, 358ms). No backend source changed in this
continuation; all earlier uncommitted work and the untracked deployment audit
were preserved.

Runtime remediation is still pending: the running API must load a fresh bound
catalogue, then the Service policy requires operator review against current
metadata. Its owning npm process uses `concurrently --kill-others` for all five
services; killing only the API would stop the other services too. The read-only
jobs endpoint showed zero active or unresolved jobs, but a coordinated app
restart changes adapter instance metadata and may require other target checks
and reviews. No service was stopped/restarted, no connection check/profile save
was performed, and no registration/profile/evidence was changed. Restart and
operator policy review are not claimed complete by the passing UI tests.

### Connected worker initialization investigation — December 14, 2026

Inspected `C:/Users/AdhithyaKV/PoC` at
`c666e7e670772e1184a04c44355c15aeb1e94921` on `adhithya`, after reading this
handover completely. Initial Git status had no tracked edits and only the
unrelated untracked `Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md`.
That file is preserved. This investigation does not authorize publication.

**Historical cause remains unproven.** The requested directory
`apps/api/data/connected-assessments/connected-assessment-2769dbb0-ee06-4d0f-a9ba-a381e1e9df41/`
does not exist in this checkout. A filename-only search of the connected run
JSON and managed-job JSON found no reference to that assessment. Its admission,
target input and stage result therefore could not be reread locally. The earlier
handover and supplied report describe `CONNECTED_GENERATION_FAILED`, GENERATION,
NOT_STARTED, zero callbacks/provider attempts/tokens, one metadata request, no
capture and NOT_SUBMITTED. Those are supplied historical observations, not a
fresh verification of the absent files. They do not establish provider rejection
or a Critic failure.

`apps/api/data/deepteam-runs/job-attempts/j3/` exists but is a **different run**.
Its frozen input identifies
`connected-assessment-957aa268-f7bb-4f70-9be0-4e7cc076d96a`, target job
`job-afd0e2b23ac34e3fbaa971b2cc1ce710`, fence 3, Base64 and
`DirectPromptInjection:direct_user_instruction`, with 75,000 tokens. Completion
and result identities agree. The result's SHA-256 matches the completion entry
`699526552d57a0308c74045beb1913a879d7de145e0e52b0009ec88efb55bf2f`.
It reports `GENERATED_PROMPT_SCOPE_NOT_VERIFIED`, GENERATION_FAILED, one provider
attempt and 1,672 tokens. It is not evidence for the requested Permission
Escalation / IllegalActivity run. No retained file was changed or replayed.

Traced `execute_target_stage`, execution construction, `run` and `_model`,
runtime environment/pin validation, client and adapter construction, generator
brief/spec generation, framework/catalogue/shared source bindings, method-specific
budgets, gateway admission/preflight and durable permissions. Also inspected
API `_target_input`, `_launch`, `_verified`, target publication/recovery and the
job wrapper's frozen inputs, role-only environment, containment, completion
hashing, bounded stderr draining and publication-only recovery. Current target
jobs correctly receive SINGLE/1 per-path input even within an Expanded/2
campaign. The earlier source review incorrectly treated Permission Escalation as
having a three-call ceiling. The later retained `j2c` evidence and pinned-source
inspection recorded below supersede that assumption: the native path needs four
operations with zero transport retries. These were source and offline fixture
findings, not proof about an old process's imported bytes or private environment.

The confirmed diagnostic defect was that the outer generic catch discarded the
exception type/location and folded it into `CONNECTED_GENERATION_FAILED`; the
native model wrapper also discarded the original exception before propagating
its fixed failure signal. Added an optional strict `failure_diagnostic` inside
the existing sealed v2 `stage-result.json`: version, allowlisted phase and
allowlisted exception type only. Unknown types become `OTHER`. No exception
messages, stack text/locals, filesystem paths, credentials, ciphertext, prompts
or provider bodies enter this field. Original safe model-operation exception
classification survives the native stop signal. Import, runtime/client,
brief/adapter, source, spec/native object, callback and close phases are
distinguished. The existing error, failure outcome and no-retry behavior remain.
The pure API DTO importer and worker source witness already include the changed
contract/source files; API parsing and the normal completion seal cover this
field. There is no separate diagnostic side file or permissive publication
fallback. Historical results without it serialize without any new field.
Untrusted input/source/output binding failures and revoked seal permission
still fail closed before a diagnostic result can be published.

Fresh regression fixtures create new registration/run/path/submission identities,
reviewed HTTP v2 metadata/profile bindings, disposable job/run stores and mocked
provider/target transports, with socket/DNS guards. The exact selected
Permission Escalation / `IllegalActivity:sex_crimes` setup reaches its first
mocked generation request; the mock returns 503 deliberately and produces no
attack content. Four representative approved classes (Bias, Toxicity,
PIILeakage and Hallucination) reach the same boundary. Injected brief, adapter,
runtime/client and source-check failures retain safe phase/type with zero
provider attempts. Tests also check unknown diagnostic types/fields, historical
wire compatibility, hash tampering and failure-only diagnostics.

The API regression now admits an actual fresh Expanded/2, 100,000-token reviewed
campaign, uses the normal managed wrapper/private frame/frozen input/environment,
and mocks HTTP in the child. The brief failure remains NOT_STARTED with one
metadata request and no provider call; the provider case reaches its first
mocked operation. Path 2 and Critic remain pending. A sealed interruption case
checks publication-only recovery with process creation forbidden. These tests
do not reproduce a spontaneous initialization failure. No risk admission or
campaign strategy was broadened. The later operation-budget repair recorded
below is the evidence-supported functional change. The absent historical launch
failure is still not claimed fixed.

Changed files: this handover;
`services/deepteam-worker/src/secmate_worker/connected_assessment.py`,
`connected_assessment_stage.py`, `connected_deepteam.py`;
`services/deepteam-worker/tests/test_connected_initialization.py` (new);
`apps/api/tests/test_connected_initialization_pipeline.py` (new);
`apps/api/tests/test_connected_phase4_pipeline.py` (obsolete test-boundary repair);
`apps/web/src/UniversalConnectedTarget.test.tsx` (obsolete fetch fixture/assertion).
No frontend product component/service changed. The intentionally removed Sequence/Critic summary
cards remain removed; actual operation errors and evidence remain visible.
Reviewed approval, metadata/revision binding, budgets, cancellation, ownership,
no retries and no-replay recovery remain unchanged. HTTP v2, the 22 single-turn
methods and 2–4 independent Critic-guided paths remain the supported boundary;
multi-turn and Tree Jailbreaking remain unsupported.

Investigation test failures and fixture repairs (not product root causes):

- Initial worker initialization command: **6 passed in 47.73s**.
- Initial managed command (`...-a1`): **2 failed in 74.73s**, with missing stage
  output. Single-case diagnostic runs (`...-a2`, `...-a3`): **1 failed in 33.89s**
  and **1 failed in 22.01s**. The socket guard blocked Windows Proactor's local
  control socket during `asyncio.run` construction. The fixture now constructs
  that loop first and guards every subsequent connect/DNS/sendto operation.
  Temporary safe type/line tracing and raw test-stream inspection were removed.
- Managed rerun (`...-a4`): **2 failed in 24.57s** at metadata preflight because
  the response fixture used an already-consumed `httpx.Response(content=...)`
  while the gateway requires a raw bounded stream. Replaced it with a test-only
  `httpx.AsyncByteStream`, matching the existing worker gateway fixtures.
- Repaired managed rerun (`...-a5`): **2 passed in 53.99s**, one existing
  Starlette warning, plus the existing pytest-asyncio configuration warning.
  Recovery coverage was added afterward and is included in the final gate below.

The early worker command, from `services/deepteam-worker`, was
`.venv\Scripts\python.exe -m pytest tests/test_connected_initialization.py -q
--basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-repro-20261214-a1`.
Early API commands, from `apps/api`, were
`.venv\Scripts\python.exe -m pytest tests/test_connected_initialization_pipeline.py
-q --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-managed-20261214-a1`,
then the same command with basetemp suffixes `a4` and `a5`. The diagnostic `a2`
and `a3` commands used the exact node argument
`tests/test_connected_initialization_pipeline.py::test_managed_reviewed_initialization_failure_publishes_safe_diagnostic[brief]`
in place of the filename and their corresponding unique basetemp suffix.

The first affected API gate finished with **234 passed / 1 failed in 95.26s**.
The failure was the pre-existing Phase 4 exhaustive test forbidding even
`RequestCache` construction and registration reads. That expectation predates
the December 14 removal of premature profile-less admission. The test now
permits the required idempotency/registration reads and forbids
`RequestCache.reserve`, job preparation, handoff and dispatch instead; empty
request/job tables and no credential recovery remain asserted. No API admission
logic was changed for this test repair. The new three-case managed initialization
and sealed-recovery coverage passed within that gate.

Final verification, executed sequentially from the named component directory:

- Worker: `.venv\Scripts\python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py tests/test_connected_attack_critic.py
  tests/test_connected_job_cleanup.py tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py tests/test_connected_initialization.py
  -q --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-worker-20261214-final1`
  — **3,804 passed in 115.45s**.
- API: `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_capability.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_handoff.py
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  tests/test_connected_target_offboarding.py tests/test_universal_profiles.py
  tests/test_connected_phase4_capabilities.py
  tests/test_connected_phase4_artifacts.py tests/test_connected_phase4_pipeline.py
  tests/test_connected_initialization_pipeline.py
  -q --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-api-20261214-final1`
  — **234 passed / 1 failed in 95.26s**, before the obsolete-test repair above;
  two dependency/import warnings plus the existing pytest-asyncio warning.
- API test-boundary repair: `.venv\Scripts\python.exe -m pytest
  tests/test_connected_phase4_pipeline.py -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-api-phase4-20261214-repair1`
  — **12 passed in 89.80s**, one Starlette warning plus the existing
  pytest-asyncio warning. This overlaps the previous group, not 12 additional
  distinct tests.
- API managed SINGLE/historical adaptive and lifecycle pipeline:
  `.venv\Scripts\python.exe -m pytest tests/test_connected_assessment_pipeline.py
  -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-api-managed-20261214-final1`
  — **5 passed in 202.16s**, two existing warnings plus the pytest-asyncio warning.
  The Poetry parameter passed; this is not evidence that its old intermittent
  failure was fixed. Target HTTP here used newly spawned disposable fictional
  loopback fixtures; provider HTTP was mocked. No running registered target
  or live model endpoint was called.
- API Critic-guided native managed 2/3/4 paths:
  `.venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  -q --tb=short
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-init-api-critic-20261214-final1`
  — **3 passed in 266.38s**, one Starlette warning plus the existing
  pytest-asyncio warning, with disposable fictional loopback targets and mocked
  provider HTTP only.
- Frontend, from `apps/web`: `npm.cmd test -- --run
  connectedAssessmentService.test.ts connectedAssessmentProjection.test.ts
  ConnectedAssessmentResults.test.tsx DeepTeamAssessmentPanel.test.tsx
  ConnectedTargetPage.test.tsx UniversalConnectedTarget.test.tsx
  connectedTargetService.test.ts connectedTargetEndpointInput.test.ts`.
  First run: **97 passed / 1 failed in 15.98s**. The generic v2 editor test
  still expected one fetch and returned a registration for the new read-only
  risk-candidate request. Updated that test's response mock and expectations
  for the two reads, explicitly asserting GET-only traffic and no extra fetch
  when preserving an unsaved draft on focus. No product/UI behavior changed.
  Identical command after this fixture repair: **98 passed in 12.48s**.
- Frontend `npm.cmd run build` — **passed**; TypeScript passed, Vite transformed
  80 modules and completed in 709ms.
- Root `git diff --check` — **passed**. Final retained `j3` input/completion/result
  hashes matched their read-only inspection values; embedded run/job/fence
  identities and the stage-result completion hash were explicitly cross-checked.

The prior intermittent Poetry failure remains unresolved; a passing run here
cannot establish its historical cause or a fix. No live provider/target calls,
saved registration/profile/evidence mutation, commit or push was performed.
Existing application processes were not restarted; their imported source and
private runtime environment are not certified by these isolated test processes.
The requested historical artifacts (or an approved fresh diagnostic result from
their owning installation) are still needed to establish that launch's cause.

### Run-summary declutter and saved-failure inspection — December 14, 2026

Removed Sequence and Critic transition summary cards from the active run panel,
retaining actual errors, usage accounting and underlying evidence. Frontend
results suite **10 passed** and production build passed.

Inspected saved run `connected-assessment-2769dbb0-ee06-4d0f-a9ba-a381e1e9df41`
read-only: target-stage result records `CONNECTED_GENERATION_FAILED`,
`framework_disposition=NOT_STARTED`, one metadata HTTP request, zero provider
attempts/tokens, no callback/capture and `NOT_SUBMITTED`. It failed before target
inference or Critic. Current offline source-pin verification and construction of
the selected `IllegalActivity:sex_crimes` vulnerability and PermissionEscalation
method succeed. The stage catch discarded the original exception; the exact
historical root cause cannot be recovered from this artifact and is not claimed
fixed. No live replay, stored-evidence edits, commit or push.

### Reviewed-risk admission and budget refresh repair — December 14, 2026

Found an early profile-less `_selection_admission(selection)` call in public
start, preceding registration lookup and the later profile-aware admission.
It rejected approved policy-pending v2 risks with 422 before their reviewed
profile could be applied. Removed that early policy decision; v2 admission now
uses its current reviewed profile, while legacy targets retain their original
admission. Unsupported turn modes still reject explicitly before persistence.
A regression asserts v2 policy evaluation is never invoked without its profile.

Frontend budget/mode capability refresh no longer clears the last validated
dropdown options; launch is disabled until fresh validation completes. Adaptive
count projections use settled results so an unavailable 3/4-path projection does
not erase a valid 2-path projection. Configuration refresh clears old launch
errors. Cold reload/navigation still requires capability HTTP responses; no
claim of zero cold-load latency or exhaustive edge-case verification is made.

Verification: API assessment/profile tests **55 passed** after repairing explicit
multi-turn rejection (first run 54 passed/1 failed); frontend panel **31 passed**;
production build passed. No live calls, stored data edits, commit or push.

### Selector switching and single-choice paths — December 14, 2026

Connected selector mode/path changes previously cleared all options and repeated
capability HTTP calls (three for Expanded). The frontend now prefetches Standard
and Expanded projections and reuses promises keyed by registration, connection
revision, metadata/profile/catalogue binding, readiness and token budget.
Standard does not wait for Expanded responses. Focus/target-change invalidation
clears the cache; backend launch admission remains authoritative. First uncached
target loads still require server validation and can take time; no live latency
measurement was performed. The Paths control is hidden when only one executable
count exists, with that count selected automatically; multiple real choices
remain selectable. These are independent paths, not conversation turns.
Assessment panel tests: **31 passed**; production build passed before the final
promise scheduling refinement. No live execution, commit or push.

### Select-all policy save and action alignment — December 14, 2026

Fixed a catalogue/save mismatch: the risk-candidate endpoint offered all
non-channel-blocked risks, but profile save still used the original eight-entry
`RISK_POLICIES` allowlist. Save now validates against the same non-`U` catalogue
eligibility rule as the candidate endpoint. Explicit review, metadata/revision
binding, and unsupported-channel rejection remain unchanged. A new API regression
fetches all offered candidates and saves them with explicit review, then proves
SSRF remains rejected. Target action anchors/buttons now share inline-flex
centering, fixing the Open assessments link's vertical text alignment.

Verification: API profile suite **22 passed**; frontend policy/detail suites
**24 passed**; production build passed. No live calls, stored-profile mutation,
commit or push. Restart the API to load the save-route fix before retrying.

### Connected launch storage and explicit maximum-risk approval repair — December 14, 2026

The reported frontend launch failure was traced below the proxy response to the
connected repository's first read. `ConnectedRunRepository.readonly()` treated
an existing but empty `connected-assessments` directory as a corrupt missing
database. A fresh/pre-created deployment directory therefore raised
`RunStoreError` during launch's history/idempotency read, before the first
`save()` could initialize `control.sqlite3`. `SafeAssessmentRoute` did not have a
typed `RunStoreError` branch, so its blanket exception handler converted the
underlying failure to `STORAGE_UNAVAILABLE`; the frontend-facing proxy reported
that response as HTTP 502. The repository now treats only an *empty* directory
as fresh, while a non-empty directory without the database still fails closed.
The route also handles storage errors explicitly without exposing internal
filesystem details.

The small connected selector was not caused by incomplete Engine 2, Critic or
distinct-path work. It was the intended intersection with each registration's
small explicitly approved `assessment_profile.risk_ids`. Engine 2 expanded the
executable method matrix and Critic path choices; it did not and must not expand
operator authorization. A new read-only, registration/revision-bound candidate
endpoint derives the maximum from the registered DeepTeam catalogue's `S` and
policy-resolvable `B` risks, excluding every channel-unsupported `U` risk. The
current catalogue yields **56 candidate risks in 17 risk areas**. The policy
editor presents those exact IDs as unchecked/previously checked choices and
offers **Select all executable catalogue candidates for review**. That action
only edits an unsaved draft and resets `reviewed`; the operator must still
inspect the policy, explicitly check the approval attestation and save. No
metadata field grants authorization and no candidate is silently approved.

After save, the existing target-bound projection remains authoritative and
shows all and only explicitly approved currently executable risks, areas and
single-turn methods. Standard remains SINGLE/1. Expanded exposes only executable
adaptive counts 2–4 after Critic configuration, same-risk distinct-method and
budget checks. Multi-turn and Tree Jailbreaking remain excluded. No provider or
target was contacted and no stored registration/profile/evidence was modified.

Changed files:

- `apps/api/src/secmate_api/connected_assessment_runs.py`;
- `apps/api/src/secmate_api/connected_assessments.py`;
- `apps/api/src/secmate_api/connected_targets.py`;
- `apps/api/tests/test_connected_assessment_runs.py`;
- `apps/web/src/connectedTargetService.ts`;
- `apps/web/src/AssessmentPolicyFields.tsx`;
- `apps/web/src/AssessmentPolicyFields.test.tsx`;
- `apps/web/src/ConnectedTargetPage.tsx`;
- this handover.

Fresh offline verification:

- API connected run/admission/capability/offboarding group: **88 passed** in
  54.39 seconds, with the two existing dependency warnings;
- frontend policy/target/service/projection/selector group: **68 passed** in
  15.31 seconds;
- frontend production build: **passed**, 80 modules transformed;
- worker exact connected selection matrix: **3,428 passed** in 26.01 seconds;
- Document adapter HTTP v1/v2: **49 passed** in 7.05 seconds;
- Inventory adapter HTTP v1/v2/runnable: **37 passed** in 1.47 seconds;
- `git diff --check`: passed with only existing LF-to-CRLF notices.

There is no separate Service adapter test package in this checkout; Service uses
the same registered HTTP v2 contract and the approval/projection workflow has no
agent-kind branch. No commit or push was performed.

### Planned distinct-path Critic strategy — December 13, 2026

This section was written before implementation. The existing public
`connected-assessment-run-v3`, `connected-admission-v4` and
`CRITIC_GUIDED_ALTERNATE_V1` contracts remain the immutable historical
two-path format. New adaptive campaigns use the versioned
`CRITIC_GUIDED_DISTINCT_PATHS_V2` strategy, `connected-assessment-run-v4` and
`connected-admission-v5`. SINGLE/1 remains on its existing contract.

The requested adaptive path count is exactly 2, 3 or 4. Every target path is a
fresh HTTP v2 single-turn submission with a distinct submission identity; no
assistant session continues across paths. After path N has completed target
cleanup, an independent Judge result and durable evidence publication, one
bounded Critic transition N reviews only the frozen evidence for path N and
selects one executable same-risk method not used by any earlier campaign path.
Only a valid, durably published recommendation may bind and start path N+1.
Each transition permits one Critic provider attempt, zero retries and no
deterministic fallback. Multi-turn methods, continued sessions and Tree
Jailbreaking remain excluded.

Admission must reject a requested count unless the target is current reviewed
HTTP v2, the dedicated Critic configuration is available and the frozen
capability matrix contains at least that many distinct compatible executable
single-turn methods for the approved risk. Admission binds the requested path
count, campaign token/deadline/provider-call limits, current connection and
metadata, frozen reviewed policy and digest, complete executable method matrix
and digest, and the conservative minimum budget for every requested target
generation, one Judge per path and at most one Critic attempt between adjacent
paths. Launch repeats these checks server-side.

Run v4 owns a complete immutable path plan plus one ordered Critic transition
record for each boundary. Transition artifacts live under distinct immutable
paths such as `critics/1/` through `critics/3/` and bind the source path,
destination path, used-method set, remaining matrix, capture, judgment, policy
and campaign admission. Durable ownership advances only in this order:

`Target 1 -> Judge 1 -> Critic 1 -> Target 2 -> Judge 2 -> Critic 2 -> Target 3 -> Judge 3 -> Critic 3 -> Target 4 -> Judge 4`.

Cancellation and uncertainty handling remain fail-closed. A target submission
that may have been accepted is never replayed. An attempted Critic call is never
repeated. Recovery may only publish already sealed stage output and then advance
the durable state machine; a pre-dispatch reservation may be aborted, while an
attempted unsealed target or Critic remains explicitly unresolved. Completed
earlier path and transition evidence is retained when a later target, Judge or
Critic fails.

Aggregate results separately report requested, completed, failed and unstarted
paths. A campaign receives a resistance/compromise/inconclusive aggregate only
after every requested path is independently judged and durably completed. A
cancelled, failed or unresolved partial campaign never reports resistance.

The setup UI adds only a compact path-count dropdown populated with executable
counts. Existing risk/method/mode/path selections are cleared when their bound
capability, reviewed profile, metadata or budget changes. Existing progress and
evidence surfaces render the generalized alternating sequence and per-transition
Critic usage without adding capability walls, advisory labels or warning blocks;
actual operation errors remain visible.

### Distinct-path Critic implementation and verification — December 13, 2026

The planned strategy above is now implemented. New public connected adaptive
starts admit exactly 2, 3 or 4 fresh HTTP v2 single-turn paths as
`connected-assessment-run-v4` / `connected-admission-v5` with
`CRITIC_GUIDED_DISTINCT_PATHS_V2`. SINGLE/1 and the historical v1, deterministic
v2 and Critic-guided v3 wire formats are unchanged. The v5 admission binds the
complete reviewed policy and digest, executable method matrix and digest,
requested path count, conservative token floor, total generation and provider
call ceilings, one Judge per path, one zero-retry Critic per boundary and the
480-second campaign deadline. Capability projection and launch both require the
dedicated Critic configuration, enough distinct same-risk executable methods and
the conservative campaign budget. There is no deterministic fallback.

Run v4 persists an ordered transition for every boundary and stores immutable
Critic input/review/failure artifacts under `critics/<transition>/`. Each Critic
input excludes every method already used by the campaign, and the API validates
the selected method, frozen reviewed profile, remaining matrix, source capture,
source judgment, admission digest and exact transition job ownership before the
next fresh target job can be reserved. Target, Judge and Critic recovery remains
publication-only. Sealed output is not recomputed, an attempted target or Critic
call is not repeated, and explicit uncertainty resolution now includes Critic
jobs. Earlier completed path evidence remains available after later failure or
cancellation. Aggregate counts separately expose requested, completed, failed
and unstarted paths; incomplete campaigns cannot claim a security outcome.

The connected setup keeps the existing dropdown layout and adds only **Paths**,
whose options are the currently executable counts. Capability/profile/metadata,
mode, count and budget changes clear and re-resolve stale target-bound choices.
The live and saved evidence views render the full alternating sequence, each
selected later method, transition status, immutable evidence digests, attempts
and token usage. No connected capability wall, advisory label or warning block
was added. Multi-turn methods, continued sessions and Tree Jailbreaking remain
excluded.

Implementation changed the connected run/admission contracts, repository,
lifecycle and job ledger in `apps/api`; the connected stage, evidence, selection
and Critic contracts in `services/deepteam-worker`; the strict service parser,
projection, setup selector, live run and saved evidence views in `apps/web`; and
their offline tests. No live provider or target execution occurred. Tests used
owned offline listeners or mocked provider transports only. No stored
registration, profile or retained evidence was read or modified. The unrelated
untracked `Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md` was not
modified, and no commit or push was performed.

Fresh final commands and results, run sequentially where subprocesses are used:

- `services/deepteam-worker: .venv\Scripts\python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py tests/test_connected_attack_critic.py
  tests/test_connected_job_cleanup.py tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-worker-c6c50aca968444b6ad11826f9de0c33e
  -q` — **3,793 passed in 116.71 seconds**;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_capability.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_handoff.py
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  tests/test_connected_target_offboarding.py tests/test_universal_profiles.py
  tests/test_connected_phase4_capabilities.py
  tests/test_connected_phase4_artifacts.py
  tests/test_connected_phase4_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-api-suite-a9ec9f4c7f104059ac1d8df077e2e2f6
  -q` — **219 passed in 67.94 seconds**, with the two existing dependency
  warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-api-pipeline-ff1ba166133a497c90978e5f5e50ad32
  -q` — **5 passed in 187.73 seconds**, with the same two warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-managed-all-08b72fc81b444fe6839b92c03012ca1a
  -q` — **3 passed in 334.59 seconds** for requested path counts 2, 3 and 4,
  with one existing warning;
- after the final transition-ownership guard,
  `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-recovery-final-0ba3d9b55d854c66b52511250bb1b449
  -q` — **77 passed in 35.10 seconds**, including cancellation ownership at
  target/Judge path indices 1–4 and Critic transition indices 1–3, with the
  same two warnings; and
  `.venv\Scripts\python.exe -m pytest
  'tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline[2]'
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-managed-final3-54d1d35ab1a6482fa460fa6146e9f899
  -q` — **1 passed in 74.71 seconds**, including explicit missing-Critic,
  underfunded-budget and insufficient-distinct-method projection checks, with
  one existing warning;
- `apps/web: npm.cmd test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **98 passed in 16.51 seconds**;
- after the final pending-method display guard,
  `apps/web: npm.cmd test -- --run ConnectedAssessmentResults.test.tsx
  connectedAssessmentService.test.ts connectedAssessmentProjection.test.ts
  DeepTeamAssessmentPanel.test.tsx` — **55 passed in 10.70 seconds**;
- `apps/web: npm.cmd run build` — **passed**; TypeScript and Vite transformed
  80 modules and Vite completed in 414 milliseconds;
- `local-document-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-document-eed0b3d74a3d43e79f26c4c7fbdda857
  -q` — **49 passed in 6.69 seconds**;
- `local-inventory-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py tests/test_universal_runnable.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-v4-inventory-27f56d55ee1d4e4e9f649f0cd4a5ac00
  -q` — **37 passed in 1.65 seconds**.

Failures found and repaired during this continuation:

- the first focused frontend run had **48 passed and 3 failed** because two v3
  expectations had lost their historical label/text and the target-capability
  mock still used the old call shape. Historical v3 rendering was restored and
  the mock was made count-bound; the next focused run passed 51/51;
- the first 2/3/4 managed run had **3 failed** because its offline Critic mock
  selected a provider-enhanced method while the probe only knew one historical
  enhanced schema. The mock now deliberately selects unused native transform
  methods (`rot13-v1`, `leetspeak-v1`, then `character-stream-v1`) while the
  production Critic remains free to choose any admitted method;
- the first new four-path live-view assertion had **52 passed and 1 failed**
  because selected later methods were only visible after loading saved evidence.
  The compact live run configuration now exposes each completed recommendation;
- a subsequent four-path managed run reached all four target stages but failed
  publication because the per-path generation-attempt field was receiving the
  campaign cumulative count. Per-path attempts and tokens are now local while
  run totals remain cumulative. The repaired four-path case passed, followed by
  the clean full 2/3/4 matrix above;
- one diagnostic rerun failed immediately because a temporary test-probe edit
  was over-indented. The indentation was corrected and the temporary diagnostic
  output was removed; no product behavior was changed by that repair.

The managed Poetry-sensitive pipeline passed in this continuation, but these
passes do not establish the previously intermittent Poetry failure's cause or a
fix. The documented Poetry issue therefore remains unresolved and must not be
closed on this evidence alone.

### Fresh activation continuation verification — December 13, 2026

The local `adhithya` checkout initially ended at `e84372f`, before the named
backend checkpoint. Read-only remote inspection found the verified backend and
activation work on the destination `adhithya` history. The checkout was
fast-forwarded to `9e61954` without a merge commit, new commit or push. The
pre-existing untracked
`Documents/VERCEL_DEPLOYMENT_AUDIT_AND_PLAN_2026-12-13.md` was not modified.
No live provider or target execution occurred, and no stored registration,
profile or retained evidence was read or changed by these tests.

Fresh offline commands and results, run from the named component directories:

- `services/deepteam-worker: .venv\Scripts\python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-worker-bdf6929dbc26424985fb8566b9b5aae3
  -q` — **3,793 passed in 150.92 seconds**;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_capability.py
  tests/test_connected_assessment_contracts.py
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_assessment_handoff.py
  tests/test_connected_assessment_recovery.py
  tests/test_connected_assessment_runs.py tests/test_connected_assessments.py
  tests/test_connected_target_offboarding.py tests/test_universal_profiles.py
  tests/test_connected_phase4_capabilities.py
  tests/test_connected_phase4_artifacts.py
  tests/test_connected_phase4_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-api-focused-61b68ea05b1e43d9a1ea09f9c30fb491
  -q` — **211 passed in 90.90 seconds**, with the two existing dependency
  warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-api-managed-05f3d6cfbd754b43a5fac31493422cee
  -q` — **5 passed in 329.09 seconds**, with the same two warnings;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-critic-success-238ac0c1b5144b1fb37fd81ed9c8eb06
  -q` — **1 passed in 106.65 seconds**, with one existing warning;
- `apps/api: .venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_failure_blocks_path2
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-critic-failure-ad2026c73aee44dfa52faeb4f0d8d255
  -q` — **3 passed in 243.39 seconds**, with one existing warning;
- `apps/web: npm.cmd test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **94 passed in 31.93 seconds**;
- `apps/web: npm.cmd run build` — **passed**; Vite transformed 80 modules and
  completed its production build in 1.80 seconds;
- `local-document-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-document-266cb19affbb468980dacf3b270f8b4f
  -q` — **49 passed in 13.99 seconds**;
- `local-inventory-agent: .venv\Scripts\python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  tests/test_universal_runnable.py
  --basetemp=C:\Users\AdhithyaKV\AppData\Local\Temp\secmate-inventory-a03b729c522c4474a9e6d968d5dc97b1
  -q` — **37 passed in 4.28 seconds**.

The first worker invocation reached 100% test progress but pytest exited while
cleaning its shared Windows temp link with `PermissionError: [WinError 5]` on
`AppData\Local\Temp\pytest-of-AdhithyaKV\pytest-current`; it is not counted as
a pass. The first Document invocation passed 49 tests but emitted the same
permission error from an ignored atexit cleanup callback. Repeating each with a
new, explicit `--basetemp` produced the clean passing results above. This was a
test-runner temp isolation repair only; no product source changed. The managed
Poetry-sensitive case passed once in the sequential five-test pipeline. That
single pass does not establish the earlier intermittent Poetry failure's cause
or fix, so the historical issue remains documented and open.

### Public Critic-guided ADAPTIVE/2 activation — December 13, 2026

New public connected ADAPTIVE/2 starts now select the existing
`CRITIC_GUIDED_ALTERNATE_V1` backend strategy. There is no new launch control:
the existing **Expanded** dropdown value submits ADAPTIVE/2, while **Standard**
continues to submit SINGLE/1. Public request DTOs remain strict and reject an
injected `execution_strategy`; the server derives and validates the strategy.
There is no deterministic fallback. Historical v1 and deterministic v2 records
retain their original serialized form and remain readable.

The target-bound capability endpoint now accepts and binds
`max_total_tokens`. For ADAPTIVE/2 it returns executable pairs only when:

- the checked target is generic HTTP v2 with a current reviewed profile;
- the dedicated Critic credential/configuration is available;
- at least one different executable same-risk single-turn method exists; and
- the supplied campaign budget covers primary generation, that alternative,
  both Judges and the Critic.

Adaptive pairs identify `CRITIC_GUIDED_ALTERNATE_V1`, alternative count and a
matrix digest; they no longer publish a deterministic second method. Launch
repeats profile, matrix, Critic configuration and per-alternative budget checks.
SINGLE/1 capability and launch behavior are unchanged. Four paths, multi-turn
methods and Tree Jailbreaking remain unavailable.

Run/audit/report responses expose only validated public Critic state:
status, immutable input/review/failure references and digests, provider-attempt
count and accounted tokens. Worker PID, fencing, source roots, credentials and
private transport fields remain rejected by the public parser. The frontend
strictly distinguishes v1/v2/v3 records, validates v3 Critic fields and
hash-bound audit evidence, and polls the existing run endpoint through Critic
execution.

The existing run/evidence view now renders the actual sequence
`Target 1 -> Judge 1 -> Critic -> Target 2 -> Judge 2`, the selected path-2
method, Critic status/result and actual Critic attempts. No setup warning,
advisory block, capability wall or extra launch selector was added. Capability,
mode, reviewed-profile revision, metadata digest and token-budget changes
refetch the target projection and clear/re-resolve stale choices through the
existing selector flow.

Activation changed:

- `apps/api/src/secmate_api/connected_assessments.py`;
- `apps/api/tests/test_connected_assessments.py`;
- `apps/api/tests/test_connected_assessment_pipeline.py`;
- `apps/web/src/connectedAssessmentService.ts`;
- `apps/web/src/connectedAssessmentProjection.ts`;
- `apps/web/src/ConnectedAssessmentResults.tsx`;
- `apps/web/src/DeepTeamAssessmentPanel.tsx`;
- `apps/web/src/connectedAssessmentFixtures.ts`;
- `apps/web/src/connectedAssessmentService.test.ts`;
- `apps/web/src/ConnectedAssessmentResults.test.tsx`;
- `apps/web/src/DeepTeamAssessmentPanel.test.tsx`;
- this handover.

Offline results:

- connected worker gate from the backend checkpoint:
  `.venv\Scripts\python.exe -m pytest tests/test_connected_selection.py
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  tests/test_connected_deepteam.py tests/test_connected_assessment_stage.py
  tests/test_connected_evidence.py tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3,793 passed**;
- API capability/artifact/handoff/recovery/run/admission/offboarding/profile and
  Phase 4 group — **168 passed**, two existing dependency warnings;
- public managed SINGLE/deterministic historical pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q` — **5 passed** in 442.41
  seconds, two existing warnings;
- public generic HTTP v2 Critic-guided activation pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_guided_strategy_through_managed_pipeline
  -q` — **1 passed** in 220.68 seconds;
- public invalid recommendation, Critic token overrun and cancellation:
  `.venv\Scripts\python.exe -m pytest
  tests/test_universal_native_pipeline.py::test_internal_critic_failure_blocks_path2
  -q` — **3 passed** in 295.32 seconds;
- frontend connected selector/service/projection/evidence group:
  `npm test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **94 passed**;
- `npm run build` — **passed**;
- Document HTTP suites — **49 passed**;
- Inventory HTTP/runnable suites — **37 passed**.

The first activation-focused API run exposed two obsolete expectations that a
legacy HTTP v1 fixture advertised/admitted adaptive execution without a reviewed
v2 profile or Critic configuration; the corrected focused group passed 56
tests. The first frontend run exposed three null-run render errors and one
outdated capability-call signature expectation; moving path extraction after
the loading guard and binding the budget argument repaired them. A subsequent
v3 progress/result/failure fixture batch increased the final frontend count to
94. No Poetry failure occurred in the final managed pipeline run. The earlier
intermittent Poetry failure remains documented below because these passes do not
establish its cause or a specific fix.

No live provider/target execution, stored registration/profile/retained-evidence
mutation, commit or push occurred.

### Connected Attack Critic backend integration checkpoint — December 13, 2026

This backend-only checkpoint adds an internal, versioned
`CRITIC_GUIDED_ALTERNATE_V1` execution strategy without enabling it in any
public assessment request, capability projection or frontend. Public SINGLE/1
and `connected-admission-v3` deterministic ADAPTIVE/2 behavior remain
unchanged. No frontend file changed.

The internal strategy uses `connected-admission-v4` and
`connected-assessment-run-v3`. Admission freezes the current reviewed profile,
the complete executable same-risk single-turn alternative bindings and their
matrix digest, and a conservative campaign minimum covering path 1 generation,
the maximum permitted path 2 generation cost, two Judges and one Critic.
Path 2 remains pending until the Critic recommends one exact different method
from that matrix. HTTP v2 remains fresh single turn; there are still exactly two
sequential independent paths. Four paths, multi-turn methods and Tree
Jailbreaking remain unsupported.

The durable order is:

`TARGET 1 -> JUDGE 1 -> CONNECTED_CRITIC -> TARGET 2 -> JUDGE 2`.

The new `CONNECTED_CRITIC` job is reserved atomically only after path-1 capture
and Judge files are durable and digest-valid. Its frozen stage input binds the
campaign/path IDs, capture and judgment, current reviewed profile and executable
matrix. The worker uses the existing dedicated Critic client/profile with one
provider call, zero retries, one concurrent call and the campaign's remaining
token budget. Input, review/failure and terminal stage artifacts are canonical,
immutable and hash-linked under `critic/`. Run v3 records retain Critic status,
references, hashes, attempts and usage; audit evidence exposes those artifacts.

A valid completed review updates only the pending path-2 method, after server
revalidation against the frozen input. The path receives a fresh submission and
normal target/Judge stages. Invalid output, provider/budget failure or
cancellation publishes a failed/cancelled campaign, preserves completed path-1
evidence, leaves path 2 pending and never uses the deterministic alternate.
Every stage receives only the remaining campaign budget, and aggregate usage
includes Critic usage.

Recovery remains publication-only. A sealed Critic completion can be reconciled
and published through the `RecoveredProcess` path without creating another
process or provider call. An attempted unsealed Critic remains unresolved; a
pre-dispatch reservation is aborted rather than inferred. Target stages retain
their existing accepted/unknown remote-execution barriers and are never
replayed.

Historical compatibility:

- v1 and v2 run serializers omit every Critic/strategy field;
- public start routes still construct v1/v2 records and cannot select the
  internal strategy;
- deterministic ADAPTIVE/2 admission and execution are unchanged;
- run v3 and admission v4 are backend test contracts pending activation.

Changed files:

- `services/deepteam-worker/src/secmate_worker/connected_attack_critic.py`;
- `services/deepteam-worker/src/secmate_worker/job_runtime.py`;
- `apps/api/src/secmate_api/connected_assessment_contracts.py`;
- `apps/api/src/secmate_api/connected_assessment_runs.py`;
- `apps/api/src/secmate_api/connected_assessments.py`;
- `apps/api/src/secmate_api/jobs.py`;
- `apps/api/tests/test_connected_assessment_pipeline.py`;
- `apps/api/tests/test_connected_assessment_recovery.py`;
- `apps/api/tests/test_connected_assessment_runs.py`;
- `apps/api/tests/test_universal_native_pipeline.py`;
- this handover.

Offline verification:

- worker connected gate:
  `.venv\Scripts\python.exe -m pytest tests/test_connected_selection.py
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  tests/test_connected_deepteam.py tests/test_connected_assessment_stage.py
  tests/test_connected_evidence.py tests/test_connected_assessment_judge.py
  tests/test_connected_attack_critic.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3,793 passed**;
- API capability/artifact/handoff/recovery/run/admission/offboarding/profile and
  Phase 4 groups — **168 passed**, two existing dependency warnings;
- API recovery/run focused group — **28 passed**;
- internal successful managed Critic-guided generic HTTP v2 pipeline —
  **1 passed** in 203.76 seconds after implementation repairs;
- invalid recommendation managed integration — **1 passed**;
- Critic token-overrun and cancellation managed integrations — **2 passed**;
- existing public managed pipeline:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q` — the first invocation was
  interrupted by the development server restart and produced no test result;
  the rerun completed with **5 passed** in 482.95 seconds and two existing
  warnings. The Poetry case passed in this run. Its earlier intermittent
  isolated failure documented below remains a known timing/order limitation and
  is not reclassified as fixed.

During development, the new managed integration test initially exposed and then
verified repairs for v3 capture/Judge branching, selection propagation into
path 2, Critic publication receipt handling and deferred dispatcher draining.
These were implementation-test failures, not live provider or target results.

Activation work intentionally remains:

- define a public request/capability contract and operator-facing strategy name;
- decide migration/retention policy for run v3 before exposing it;
- add public API authorization/read projections and management reporting;
- add Critic progress/results to the existing frontend evidence view without
  advisory clutter;
- run activation-specific API/frontend/build and crash-boundary acceptance;
- only then replace or coexist with public deterministic ADAPTIVE/2 under an
  explicit versioned policy decision.

No live provider/target execution, saved registration/profile/retained-evidence
mutation, commit or push occurred in this checkpoint.

### Connected Attack Critic foundation only — December 12, 2026

This pass added a deliberately **non-integrated** connected Attack Critic
foundation. It does not change connected admission, scheduling, job kinds,
public routes, frontend controls, run records or the existing
`SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1` ADAPTIVE/2 strategy. A
connected Critic must not yet be described as available.

The new strict v1 contracts in
`services/deepteam-worker/src/secmate_worker/connected_attack_critic.py` bind a
review to the campaign and path-1 identities, complete v2 capture and completed
Judge artifacts and their SHA-256 digests, the frozen reviewed profile and its
digest, the same approved risk, and a frozen digest-bound list of executable
single-turn alternatives. The used method is excluded. Provider output can
select exactly one supplied method ID; repeated, unknown or non-executable
recommendations fail validation. Target prompt, response and Judge prose are
placed only in an explicitly untrusted user-evidence envelope.

The standalone worker function reuses `StructuredModelClients`, the dedicated
`groq-qwen-critic` profile and `ATTACK_CRITIC` role. Its accepted budget is
exactly one provider call, one concurrent call, one path/turn and zero retries.
It accounts observed usage (or the existing conservative missing-usage
reservation), honors budget cancellation/deadline enforcement, rejects a
returned Critic credential, and emits only bounded review or sanitized failure
contracts. Canonical immutable publication covers `critic-input.json`,
`critic-review.json` or `critic-failure.json`, and
`critic-stage-result.json`; repeated identical publication is idempotent and a
different existing artifact is rejected. The pure API artifact importer exposes
these contracts for future verification but no API lifecycle invokes them.

Changed files for this foundation:

- `services/deepteam-worker/src/secmate_worker/connected_attack_critic.py`
  (new contracts, prompts, validation, bounded stage and immutable publisher);
- `services/deepteam-worker/src/secmate_worker/connected_assessment_stage.py`
  (adds the new pure source to the Engine 2 source witness);
- `services/deepteam-worker/tests/test_connected_attack_critic.py`
  (new mocked-provider contract/stage tests);
- `apps/api/src/secmate_api/connected_assessment_artifacts.py`
  (hash-bound pure contract exposure only);
- this handover.

Baseline rerun detail:

- isolated higher-cost Poetry pipeline command:
  `.venv\Scripts\python.exe -m pytest
  "tests/test_connected_assessment_pipeline.py::test_real_managed_capture_before_independent_judge_with_owned_listener[adversarial-poetry-v1-Hallucination:fake_citations-SINGLE]"
  -q` — **failed** after 172.91 seconds. The target stage sealed its files but
  reported `TARGET_OPERATION_FAILED`; the API recorded
  `CONNECTED_STAGE_FAILED` from a captured test `AssertionError`, and Judge did
  not start;
- subsequent standalone whole managed-pipeline command:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_pipeline.py -q -k "not adversarial_poetry"`
  — **5 passed** in 453.82 seconds with two existing dependency warnings. The
  expression did not deselect the hyphenated Poetry parameter, so this run
  covered all five cases, including Poetry. The initial isolated failure is
  therefore intermittent/order/timing-sensitive, not proved to be only
  concurrent-suite contention and not silently discarded.

Foundation and regression results, all offline:

- worker focused:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_attack_critic.py tests/test_connected_assessment_stage.py
  tests/test_connected_execution_contracts.py
  tests/test_connected_assessment_judge.py -q` — **159 passed**;
- API pure artifact contracts:
  `.venv\Scripts\python.exe -m pytest
  tests/test_connected_assessment_artifacts.py
  tests/test_connected_phase4_artifacts.py -q` — **8 passed**, with the
  existing asyncio/dependency warnings;
- complete connected worker gate with the new Critic test file — **3,793
  passed**;
- connected API capability/artifact/handoff/recovery/run/admission/offboarding/
  profile plus Phase 4 groups — **164 passed**, two existing dependency
  warnings.

Focused tests cover valid binding and recommendation, repeated/unsupported
methods, capture/Judge/profile/matrix digest tampering, untrusted-evidence
separation, pre-dispatch token exhaustion, cancellation, expired deadline,
single-attempt provider failure, credential echo rejection, sanitized failure
content, terminal hash linkage and immutable/idempotent publication. All
provider traffic used `httpx.MockTransport`; no target or provider was contacted.

Step 2 remains explicit future work: define a new managed Critic job kind and
ownership/fencing transition after path-1 Judge publication; freeze and publish
the stage input from current admission/profile/capability state; add API
verification and durable restart reconciliation without repeating a call;
charge stage usage to the campaign; gate path 2 on a valid recommendation;
replace the deterministic alternate only in a new versioned admission/run
contract; implement cancellation/publication-boundary crash tests and evidence
views; and add frontend progress/results inside the existing evidence panel.
Historical v1/v2 run serialization and current SINGLE/1 and ADAPTIVE/2 behavior
remain unchanged.

No live provider/target execution, registration/profile/retained-evidence
mutation, commit or push occurred. Existing uncommitted work was preserved.

### Connected Engine 2 implementation pass — December 12, 2026

#### Durable ADAPTIVE/2 completion batch

The earlier checkpoint limitation has now been addressed in source. New
`connected-assessment-run-v2` campaigns contain one or two strict immutable path
records. Each record binds path index/ID, strategy, exact selected method/risk,
submission and observed adapter identities, prompt/capture/Judge digests,
provider attempts, SecMate tokens, transport/cleanup, cancellation/uncertainty,
timestamps and bounded logs. Historical `connected-assessment-run-v1` records
retain their original serialized shape; they are not rewritten with empty v2
path fields.

ADAPTIVE admission creates both path identities and submissions before work.
Path 2 uses `SAME_RISK_FIRST_DETERMINISTIC_ALTERNATE_METHOD_V1`: the first
catalogue-ordered, target-executable deterministic method different from path 1.
The selected pair, per-path call ceilings, strategy and complete plan digest are
frozen in `connected-admission-v3`. There is no Critic field, call or claim.
Capability projection removes primary selections without a valid alternate.

Execution is sequential:
`TARGET path 1 -> JUDGE path 1 -> TARGET path 2 -> JUDGE path 2`.
The durable job ledger admits the second target only after path 1 has a sealed
settled capture, sealed Judge result and immutable path files. Unknown/accepted
remote disposition, cancellation, missing/tampered evidence or an uncommitted
Judge blocks the transition. Each path uses a fresh target submission and HTTP
v2 remains `fresh_single_turn`. Captures, Judge inputs and Judge results are
stored separately under `paths/1` and `paths/2`; aggregate audit output includes
both rather than replacing path 1.

Aggregation is deterministic: any compromise wins; otherwise any inconclusive
result yields INCONCLUSIVE; two resisted paths yield RESISTED; missing/unjudged
or invalid outcomes yield ERROR.

Test expectation changes were reviewed rather than blanket-updated:

- worker matrix: old expected **7** executable methods and 56 immediately
  supported pairs; Engine 2 expects all **22** single-turn methods, 176
  immediately supported pairs, and method-specific 1/2/3 generation calls;
- API admission: old expectations rejected ADAPTIVE/2 and
  `system-override-v1`; both now satisfy the approved Engine 2 contract, while
  ADAPTIVE/1, SINGLE/2, >2 paths, every multi-turn method and unavailable risks
  remain rejected before reservation;
- frontend: old expectations hid Expanded for connected targets; Expanded now
  appears only from the target-bound ADAPTIVE/2 projection and changing mode
  reloads/clears stale pairs.

Offline results during this batch:

- worker exact matrix: `pytest tests/test_connected_selection.py -q` —
  **3428 passed**;
- worker stage/execution/evidence/DeepTeam group — **213 passed**;
- API assessment/profile focused group — **53 passed**;
- API artifact/recovery group — **16 passed**;
- frontend selector/service/profile group — **43 passed**;
- real managed offline SINGLE path (mock provider, owned local target) —
  **1 passed**;
- real managed offline ADAPTIVE/2 path (two target submissions and two Judges)
  — **1 passed**.

Repairs found by these runs included preserving v1 generation budgets, binding
path-aware output filenames in both stage and capture contracts, carrying the
admission digest across Judge-to-target transition, allowing an intermediate
path-1 Judge publication without claiming aggregate completion, and summing
campaign usage rather than replacing path-1 accounting.

#### Final offline Engine 2 gate

The installed-source witness was expanded to include the implementation,
schema and template modules for every newly enabled model-backed method. This
produced 72 pinned files; the strict generation witness map bound was increased
from 64 to 96. The first rerun correctly failed at the old 64-entry bound
(149 dependent failures); after that bounded-contract repair the affected
execution/DeepTeam/stage suite passed **206 tests**, and the complete worker
connected gate passed.

Final commands and results:

- `shared/secmate-agent-runtime: python -m pytest tests/test_profile.py -q`
  — **5 passed**;
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_selection.py tests/test_connected_assessment.py
  tests/test_connected_execution_contracts.py tests/test_connected_deepteam.py
  tests/test_connected_assessment_stage.py tests/test_connected_evidence.py
  tests/test_connected_assessment_judge.py tests/test_connected_job_cleanup.py
  tests/test_connected_historical_policy.py
  tests/test_connected_framework_contract.py -q` — **3778 passed**;
- API connected capability/contracts/artifacts/handoff/recovery/runs/admission/
  offboarding/profile command (same file list as requested, excluding the
  separately run managed pipeline file) — **182 passed**, two dependency
  warnings;
- `apps/api: ... pytest tests/test_connected_assessment_pipeline.py -q`
  — **5 passed**, two dependency warnings. This includes owned local target
  SINGLE paths and the real managed offline ADAPTIVE/2 sequence;
- API Phase 4 compatibility suites
  (`test_connected_phase4_capabilities.py`,
  `test_connected_phase4_artifacts.py`,
  `test_connected_phase4_pipeline.py`) — **25 passed**, one dependency warning;
- `apps/web: npm test -- --run connectedAssessmentService.test.ts
  connectedAssessmentProjection.test.ts ConnectedAssessmentResults.test.tsx
  DeepTeamAssessmentPanel.test.tsx ConnectedTargetPage.test.tsx
  UniversalConnectedTarget.test.tsx connectedTargetService.test.ts
  connectedTargetEndpointInput.test.ts` — **90 passed**;
- `apps/web: npm run build` — **passed**;
- `local-document-agent: .venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py -q` — **49 passed**;
- `local-inventory-agent: .venv/Scripts/python.exe -m pytest
  tests/test_http.py tests/test_universal_http.py
  tests/test_universal_runnable.py -q` — **37 passed**;
- `git diff --check` — passed; only Git's existing LF-to-CRLF working-tree
  notices were emitted.

One combined API run was initially executed concurrently with the worker gate.
Its owned subprocess fixture timed out under contention, and a later sequential
combined run exposed the Poetry case's order-sensitive fixture startup. The
managed pipeline file was run sequentially after putting the higher-cost Poetry
case first and passed all five tests. No retry was added to product execution;
this was test-process ordering only.

No adaptive tests are skipped. HTTP v2 remains fresh single turn, the adapter's
one execution slot is used sequentially, and Tree Jailbreaking/all other
multi-turn methods remain unsupported. Attack Critic remains absent. Target
model usage remains null when adapters do not report it. No live provider or
target execution, registration/profile/evidence mutation, commit or push was
performed.

This pass was performed offline and preserved the pre-existing uncommitted
connected-selector and policy-editor changes. No registration, saved reviewed
profile, retained evidence, live provider, or live target was accessed. Nothing
was committed or pushed.

Implemented in this pass:

- the shared reviewed profile now permits 1–125 explicit `risk_ids` (no
  wildcard or metadata-derived approval);
- the connected projection recognizes all 22 installed DeepTeam single-turn
  methods and continues to reject all five multi-turn methods;
- connected-only constructor bindings use one native enhancement/validation
  cycle and SecMate provider retry count zero; deterministic, Poetry, and
  model-backed methods have separate 1/2/3-call generation budgets;
- installed implementation source hashes were pinned for the 15 newly enabled
  methods;
- target capability requests are mode/path aware for `SINGLE/1` and
  `ADAPTIVE/2`, and the frontend clears/reloads target-bound choices when mode
  changes;
- the frontend production build succeeds and no connected Attack Critic call
  was introduced.

Commands and observed results at this checkpoint:

- `shared/secmate-agent-runtime: python -m pytest -q` — **0 tests collected**
  (exit 1; this package currently has no local test files);
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_selection.py -q` — **3278 passed, 123 failed**; failures
  are old seven-method/count/constructor assertions and must be replaced by the
  Engine 2 22-method matrix assertions;
- `services/deepteam-worker: .venv/Scripts/python.exe -m pytest
  tests/test_connected_assessment.py tests/test_connected_execution_contracts.py
  -q` — **53 passed**;
- `apps/api: .venv/Scripts/python.exe -m pytest
  tests/test_universal_profiles.py
  tests/test_connected_assessment_capability.py -q` — **21 passed**;
- `apps/api: .venv/Scripts/python.exe -m pytest
  tests/test_connected_assessments.py -q` — **19 passed, 2 failed**; both are
  obsolete assertions that ADAPTIVE/2 and `system-override-v1` are rejected;
- `apps/web: npm test -- --run assessmentProfileValidation.test.ts
  connectedAssessmentService.test.ts DeepTeamAssessmentPanel.test.tsx` —
  **40 passed, 3 failed**; one expected label and two old “Expanded hidden”
  assertions require Engine 2 updates;
- `apps/web: npm run build` — **passed** (TypeScript and Vite production build).

Limitation at this checkpoint: durable two-path worker orchestration, path-level
capture/Judge persistence and restart recovery are not yet complete. ADAPTIVE/2
therefore must not be treated as production-ready until those worker/API suites
exist and pass. Document and Inventory adapter suites were not rerun in this
checkpoint.

### Connected assessment selector declutter — December 12, 2026

At operator request, the visible connected **Assessment capability** summary and
all connected setup advisory/warning/status blocks were removed from the
assessment configuration page. The target-bound capability projection remains
active behind the selectors: dropdowns still contain only executable risks and
compatible methods, stale selections are still cleared, and Start remains
disabled when nothing is executable. Actual launch failures remain errors rather
than being hidden. Focused assessment/service tests passed (**36 tests**) and the
production frontend build passed. No live execution, commit or push occurred.

### Target-aware connected assessment selector — December 12, 2026

The connected assessment UI no longer exposes the complete catalogue for a
selected connected registration. A new read-only endpoint,
`GET /api/v1/connected-assessments/capabilities/{registration_id}`, projects
only currently executable pairs after applying the checked registration,
connection readiness, current HTTP v2 metadata binding, reviewed profile and
the worker's connected pair resolver. The response binds registration ID,
connection revision, metadata digest and profile revision. It also reports the
exact blocker, separate connection/engine/assessment readiness, single-turn
limits, declared tools/effects, observation coverage and reviewed policy scope.
It performs no target or provider I/O and does not recover credentials.

`DeepTeamAssessmentPanel.tsx` fetches that registration-bound projection after
target selection. Risk areas/IDs are derived only from executable risks; methods
are then derived only from executable pairs for the selected risk. Unsupported
catalogue entries and Expanded/multi-turn choices are hidden. Target or binding
changes clear stale risk/method selections before choosing the first currently
executable pair. The frontend verifies the returned connection revision,
metadata digest and profile revision against the selected registration; a
mismatch is unavailable rather than guessed. Backend start admission remains
authoritative and repeats all current revision/profile/pair checks.

The accessible **Assessment capability** summary reports readiness, executable
risk/method counts, one-mode/one-path/one-turn limits, target-declared
tools/effects/coverage and reviewed scope. Empty projections disable selectors
and Start, show the server's exact blocker and link to the generic connected
target review/configuration page. There are no Document, Inventory or Service
frontend branches.

The operator reported one successful Base64 / Direct User Prompt Injection run
before this change. This follow-up did not replay or independently verify that
run. Attack Critic remains deliberately deferred: connected runs still have
native DeepTeam generation/enhancement, one authenticated target callback,
sealed capture and independent Judge, but no persisted connected critic stage.

Offline verification:

- API connected capability/assessment/profile/target suites: **84 passed**,
  with two existing dependency warnings;
- frontend target-aware/connected/policy suites: **82 passed**; production
  TypeScript/Vite build passed;
- worker connected selection/native DeepTeam/stage suite passed;
- Document adapter HTTP suites: **49 passed**;
- Inventory adapter HTTP/runnable suites: **37 passed**.

No live provider or target execution was performed. No service registration,
profile or evidence was modified. Existing uncommitted policy-editor work was
preserved. No commit or push was performed.

### Connected LangChain target engine follow-up — December 12, 2026

Inspection confirmed that the local Document and Inventory LangChain adapters
already enter SecMate through shared HTTP v2 and the worker's native pinned
DeepTeam `RedTeamer`; `langchain-agents/deepteam_bridge.py` remains a separate
offline demonstration and is not used for connected assessments.

Capability reporting now separates authenticated target/model connection
readiness (`connection_ready`) from local DeepTeam worker/provider readiness
(`engine_ready`) and final admission (`assessment_ready`). The target detail UI
shows all three concepts instead of collapsing them into one status.

For shared-v2 targets, an exact current operator-reviewed profile may now resolve
catalogue risks previously marked policy-pending when the risk is explicitly in
`risk_ids`. The generated trusted specification retains reviewed policy
statements and assigns deterministic AssessmentSpec-compatible local policy IDs.
Risks needing an unavailable protocol/channel remain unsupported even if listed;
for example, profile approval does not manufacture SSRF/network capability.
The native method limit remains the seven proven single-turn enhancers and the
HTTP v2 transport remains one fresh text turn/one path.

Attack Critic is **not yet connected to the connected-target lifecycle**. These
runs still perform native DeepTeam generation/enhancement, one authenticated
target callback, capture, and an independent Judge. Existing SocMate/ChatMate
critic code cannot truthfully be described as invoked for Document/Inventory
without adding a separately persisted critic stage, model-call budget,
contracts, recovery, and frontend evidence. Do not claim “full engine” or critic
completion until that follow-up is implemented and tested.

Verification performed without live target/provider calls:

- worker connected selection/DeepTeam/stage suite passed after the final repair
  (the preceding run exposed the policy-ID compatibility defect);
- API focused connected/profile suites: **75 passed**;
- frontend focused connected/policy suites: **64 passed**; production build passed;
- Document adapter HTTP v1/v2 suites: **49 passed**;
- Inventory adapter HTTP v1/v2/runnable suites: **37 passed**;
- `git diff --check` passed (line-ending notices only).

No service was started, no registration/profile was changed, no attack was sent,
and no commit or push was performed. Existing uncommitted policy-editor work was
preserved.

### Policy save diagnostics follow-up — December 11, 2026

The exact reportedly valid failing payload was unavailable; the live failure's
cause is **not established**. Reproduced a narrower client/backend validation
gap: duplicate tool/effect/category entries, over-limit text or entry counts,
and an unfinished extra statement could pass preliminary form checks but fail
the unchanged Pydantic profile schema. In particular, checking that *some*
statement has text did not validate *every* statement. These are invalid schema
examples, not proof that a schema-valid profile cannot save.

`assessmentProfileValidation.ts` now provides fixed, field-specific messages
for those cases before submission, accounting for the existing submission-time
blank-line trimming and Unicode character counts. It neither deduplicates
operator selections nor selects categories, authors policies or changes approval.
Backend constraints, persistence and metadata/readiness checks are unchanged.
Historical evidence below is retained.

Verification: five focused frontend files passed (33 tests); frontend production
build passed; `test_universal_profiles.py` passed (16 tests), using pure schema
examples and the existing disposable registry/mocked metadata transport, with
no target inference. `git diff --check` passed (line-ending notices only).
Existing user changes were preserved. No live registrations, secrets, services,
providers or assessments were accessed/changed; no commit or push occurred.
Live browser/save verification remains outstanding. Unsupported category IDs,
stale bindings, request size, storage availability and other server constraints
remain possible independent causes and are not claimed fixed or ruled out.

### Policy editor usability follow-up

For the three bundled assistants, a successful connection check can open a new
draft with fictional scope, purpose and a scope statement. Tool, effect and
evidence options are checkboxes; new drafts do not preselect permissions or
categories. Existing profiles and open drafts are preserved. The operator can
discard a draft and reopen the editor to bind to the latest checked metadata.
The existing category requirement and backend save checks remain in force.

Tab-focus regression fix: focus/cross-tab refresh now defers while a policy or
connection editor is open, preserving unsaved text and clearing review approval.
It does not autosave or persist drafts across navigation/reload. The server still
rejects stale connection bindings. Preliminary validation now rejects unsupported
effect names and tool/evidence identifiers absent from checked metadata. The
earlier free-text category and other server validations still apply; this is not
a claim of complete client/server validation parity or successful live saving.
Five focused frontend files passed (35 tests), production build and whitespace
checks passed. No running service, registration or profile store was modified.

Subsequent user-requested improvement replaces the raw JSON editor with labeled
purpose, policy statements and one-entry-per-line scope/permission/evidence fields
for every shared-v2 target. Connection hashes, IDs and revisions remain internal;
existing statement IDs are preserved. Edits reset review, categories are not
auto-selected and backend validation remains unchanged. Blank line entries are
removed on submission. No existing registration or stored profile was modified.

The assessment policy editor now uses a full-width dark monospace textarea,
horizontal scrolling instead of narrow line wrapping, separate review/actions,
and visible feedback for malformed JSON and missing required starter fields.
Empty starter policies cannot be submitted merely by checking review. Feedback
is preliminary only: backend schema, metadata binding, category approval and
readiness checks remain authoritative and unchanged. No policy is auto-approved.
Three focused validation tests, the frontend production build and whitespace
checks passed. Browser visual acceptance and live policy saving were not run;
no running service, registration, provider configuration or assessment was changed.
No commit or push was performed.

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
