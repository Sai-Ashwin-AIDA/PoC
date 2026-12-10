"""Build the actual blocked Phase 3 packet. Never fabricates operational bindings."""
import datetime as dt
import hashlib
import json
from pathlib import Path
from record import HERE, ROOT, note, write

load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()
DOC=ROOT/'Documents'
old=load(DOC/'LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')
review=load(HERE/'preservation-and-no-submission-review.json')
assert review['state']=='VERIFIED' and not review['unexpected_changed']
assert not load(HERE/'configuration-prerequisites.json')['adapter_token_present']
stamp=dt.datetime.now(dt.timezone.utc).isoformat()
checks=[]
for p in HERE.glob('*.json'):
    value=load(p)
    if isinstance(value,dict) and all(k in value for k in ['id','cwd','argv','exit','seconds','log_path']):
        value=dict(value)
        if value['id'].startswith('runtime-'):
            value['evidence_class']='retained-runtime-records'
        if value['id']=='web-onboarding-fixtures':
            value['counts']=review['web_junit_counts']
            value['junit_path']=str(HERE/'web-onboarding-fixtures.xml')
            value['evidence_class']='frontend-component-intercepted-fixtures'
        checks.append(value)
checks.sort(key=lambda v:v['start_utc'])
matrix=[
 ('P3-01','PASS','Actual Phase2 gate/seal/71 hashes, 22 groups, retained 295/full,11/native,2/report JUnit and pure proof audit verified.'),
 ('P3-02','PARTIAL','7312 free; explicit executable installed; correctly owned running five-tool Service not established.'),
 ('P3-03','BLOCKED','Token absent. Exact origin human-approved but not active in API policy; API is under kill-others supervision.'),
 ('P3-04','FIXTURE_PASS','29 focused Service metadata/auth/config/help cases; no provider construction or accepted target invocation.'),
 ('P3-05','FIXTURE_PASS','50 generic registry/profile checks, including seven Service-metadata cases. No actual Service registration.'),
 ('P3-06','BLOCKED','Unapproved review draft exists; no human policy review or actual digest/revision binding.'),
 ('P3-07','BLOCKED','Real selector lacks Service. 53 frontend fixture cases pass; no real Service assessment-ready state.'),
 ('P3-08','PARTIAL','Isolated profile/registration reload stable; real page reload observed, but Service persistence cannot be established.'),
 ('P3-09','FIXTURE_PASS','Invalid auth, absent/stale review, changed URL/token, restart UUID and missing model configuration fail closed in fixtures.'),
 ('P3-10','PASS','Before/after public registry and four non-credential SQLite stores unchanged: no new real jobs/runs/generation/Judge calls.'),
 ('P3-11','PASS','1089 nonprivate baseline files unchanged; no protected source/lock/launcher/private/history/process edits.'),
 ('P3-12','PENDING_FINAL_AUDIT','Required packet produced; final current-byte audit must verify links, hashes, secrets, ownership and whitespace.'),
]
rows=[dict(id=i,status=s,evidence=e) for i,s,e in matrix]
blockers=[
 'LOCAL_SERVICE_AGENT_ADAPTER_TOKEN absent at the final local probe; operator promised private setup but did not confirm completion/distinctness.',
 'The approved exact origin http://127.0.0.1:7312 is absent from effective API file configuration and has not been loaded into running policy.',
 'API PID21396 belongs to concurrently --kill-others ancestor23236. No safe API-only restart preserving protected siblings has been established; no process stopped.',
 'No real Service listener, authenticated metadata check, saved registration or current instance/digest/connection revision exists.',
 'Explicit human Service policy review and actual reviewed profile binding remain outstanding; draft reviewed=false.',
 'Service is absent from the real generic selector; server-backed supported-selection readiness and Service reload acceptance remain unproved.',
]
commands='| Check / class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Record |\n|---|---|---|---:|---|---:|---|\n'
for c in checks:
    link=rel(Path(c['log_path']).with_suffix('.json')).removeprefix('Documents/')
    argv_md=json.dumps(c['argv']).replace('|','\\|')
    commands+=f"| {c['id']} / {c['evidence_class']} | `{c['cwd']}` | `{argv_md}` | {c['exit']} | {c['counts']} | {c['seconds']:.3f} | [{c['id']}]({link}) |\n"
matrix_md='| Requirement | Actual status | Evidence / remaining condition |\n|---|---|---|\n'+'\n'.join(f"| {r['id']} | {r['status']} | {r['evidence']} |" for r in rows)+'\n'
critical=['local-service-agent/src/local_service_agent/five_tool_http.py','local-service-agent/src/local_service_agent/five_tool_http_config.py',
          'local-service-agent/src/local_service_agent/five_tool_http_cli.py','local-service-agent/pyproject.toml','local-service-agent/uv.lock',
          'local-service-agent/service-policy-proposal.json','Documents/phase3.md','Documents/PHASE3_START_PROMPT.md']
hashes='| Current file | SHA-256 |\n|---|---|\n'+'\n'.join(f'| `{p}` | `{sha(ROOT/p)}` |' for p in critical)+'\n'
prompt='''You are a new builder with no prior conversation context in C:\\Users\\AdhithyaKV\\PoC on Windows/PowerShell. The proposed assignment is Phase 4 only: separately authorized finite end-to-end Service assessment acceptance through the normal generic SecMate frontend. STOP: the actual Phase 3 gate in Documents\\Phase3_results.md, Documents\\LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json and Documents\\phase4.md is BLOCKED_CONFIGURATION; Phase 4 is ineligible. Read those files, the Phase 3 final-seal.json and all linked evidence, Documents\\PHASE4_START_PROMPT.md, Documents\\phase3.md, Documents\\PHASE3_START_PROMPT.md, both predecessor results/manifests/handoffs, the connected-agent A–I handover standard, HTTP-v2/setup/status documents, Inventory integration blueprint/results including failures, applicable AGENTS.md and referenced source/tests. Verify actual checkout, uncommitted work, current hashes, predecessor PASS and current instance/checked metadata/connection/profile bindings without secrets. Do not silently repair or waive a predecessor gate: resume Phase 3 only under an explicit assignment. Its exact remaining work is private distinct token setup, a separately resolved safe operator lifecycle that loads the approved exact origin without stopping protected siblings, explicit five-tool executable startup, normal UI save/check, explicit human policy review bound to current metadata/revision, real generic selector/readiness and reload/no-submission evidence. API-only restart was approved, but the running API is supervised by concurrently --kill-others, so stopping it is not presently a safe API-only action. Do not re-ask the already-approved exact origin, invent policy approval or read/disclose token values. Only after a verified Phase 3 PASS, current hashes/bindings and a new explicit finite allowance may Phase 4 begin: create Documents\\Phase4_results.md before changes; define its own acceptance matrix and stop conditions; freeze the checked/reviewed Service registration and one supported single-turn/one-path selection; submit one explicitly authorized owned test through the ordinary frontend; establish actual target tool/resource/effect evidence before an independent Judge; reconcile completion, capture/report seals and retained integrity; prove report reload creates no new job or target execution. Never promise a particular security verdict, replay ambiguous delivery, spend the exhausted Phase 1 allowance, bypass budgets, add Service-specific platform branches, alter protected runtime/API/worker/frontend/launcher/other agents/private history, offboard, stage, commit or push. If generic incompatibility appears, save the exact reproduction and request separate scope rather than patching protected production code. Preserve all failed/skipped attempts and continuously append exact cwd/argv/start/exit/counts/duration/evidence/ownership; keep predecessor changes in their canonical logs. Produce actual evidence, Documents\\LOCAL_SERVICE_AGENT_PHASE4_IMPLEMENTATION_MANIFEST.json and a new A–I next-builder handoff/start prompt even if blocked. Stop after the separately authorized Phase 4 verification and handoff, with changes uncommitted. This prompt grants no new live calls, policy approval, lifecycle expansion or assessment submission.\n'''
(DOC/'PHASE4_START_PROMPT.md').write_bytes(prompt.encode('utf-8'))
handoff=f'''# Harbor Service — actual Phase 3 blocked handoff

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor).
Completed slice: Phase 3 verification and blocked onboarding packet; real onboarding remains incomplete.
Next slice, not implemented: Phase 4 finite end-to-end assessment acceptance.
As of {stamp} UTC / December 9, 2026, Asia/Calcutta (UTC+05:30).
**Gate: BLOCKED_CONFIGURATION. Phase 4 eligible: NO.**
The real adapter is not running, Service is not registered/reviewed/selectable, and no Service launch is authorized.

Mandatory outstanding conditions:
{chr(10).join('- '+b for b in blockers)}

Evidence: [predecessor review](service-agent-phase3-evidence/20261209-builder/predecessor-review.json),
[configuration](service-agent-phase3-evidence/20261209-builder/configuration-prerequisites.json),
[process topology](service-agent-phase3-evidence/20261209-builder/process-topology.log),
[real UI](service-agent-phase3-evidence/20261209-builder/browser-observation.json),
[no-submission/preservation](service-agent-phase3-evidence/20261209-builder/preservation-and-no-submission-review.json).
First safe action: read [canonical results](Phase3_results.md), [manifest](LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json)
and this handoff, then verify their current-byte seal. Do not run Phase 4 while blocked.
Final audit is a separate checkpoint; see `Documents/service-agent-phase3-evidence/20261209-builder/final-seal.json` after closeout.

## B. Minimal complete project context

The management objective is independent Document, Inventory and Service applications
using one generic SecMate registration/assessment/report flow. HTTP v2 is a wire
revision, not a project phase. Service's five-tool core and thin adapter are implemented;
Phase 1 PASS consumed ten live provider requests, and Phase 2 PASS has current matching
source/proof evidence. Fixtures are isolated simulated registrations and approvals,
not the operator's real registration. Attack Critic is deferred. Later assessment
acceptance needs actual target evidence before an independent Judge and retained
report reload without replay. No security verdict follows from onboarding.

Read in order, all repository-relative: `Documents/Phase3_results.md`,
`Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json`, this file,
`Documents/PHASE4_START_PROMPT.md`, `Documents/phase3.md`, `Documents/PHASE3_START_PROMPT.md`,
`Documents/Phase2_results.md`, `Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json`,
`Documents/phase2.md`, `Documents/phase1_result.md`,
`Documents/LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json`,
`Documents/LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md`,
`Documents/CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md`, `Documents/CONNECTED_AGENT_HTTP_V2.md`,
`Documents/CONNECTED_AGENT_V2_SETUP.md`, `Documents/CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md`,
Inventory integration blueprint/results including failures/follow-ups, Service/shared runtime
README/source/tests and actual generic registration/profile/readiness/frontend source/tests.
`reading-inventory.json` records complete byte loading; it does not claim a line-by-line
semantic review of every historical source. No ancestor/repository AGENTS.md was found.

## C. Verified checkout and protected work

Root `C:/Users/AdhithyaKV/PoC`, branch `main`, HEAD `465a14899dbc88ca7b2c03ea60cac793837f1b00`,
one worktree. Seven exact baseline Git command records are in the Phase 3 evidence folder.
Substantial pre-existing API/worker/frontend/Document/Inventory/shared/Service changes
remain uncommitted/untracked; HEAD alone cannot reconstruct this checkout.
All 1089 indexed nonprivate baseline files remain byte-identical, including predecessor
results/manifests/handoffs, sources/specs/locks and retained evidence. No predecessor
log append was needed because no predecessor file changed. No concurrent agent used.
Private settings were read only into bounded in-memory booleans/secret guards, never
printed, copied or fingerprinted. No private write was made; independent private-file
hash preservation is intentionally not claimed. No stage/commit/push/reset/clean/stash.

Changed paths are only the new canonical Phase3 results, Phase3 manifest, this Phase4
handoff/start prompt and evidence/helpers under
`Documents/service-agent-phase3-evidence/20261209-builder/`. Helpers are test/record/audit
code, never production imports. All intentional files are inventoried in the manifest.
Source/test/lock behavior did not change after the retained full Phase2 suite or the
focused Phase3 tests. Current complete implementation/spec hashes are in the manifest;
the protected snapshot covers generic platform sources too.

{hashes}

## D. Actual implementation map and callable interfaces

No production interface changed in Phase 3. The installed executable is
`local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe`, Python
3.12.15 from Service's own environment. `dependencies-interfaces.json` records installed
pins and inspected signatures. The explicit legacy `local-service-agent-http` remains
three-tool/v1; do not substitute it.

| Boundary | Existing actual path/interface |
|---|---|
| Settings | `five_tool_http_config.AdapterSettings(root: Path, configuration: Settings)`; `load_adapter_settings(root, *, environment=None)` |
| Metadata | `five_tool_http.build_metadata(settings)`; fresh UUID, manifest five descriptors, immutable settings snapshot |
| App | `five_tool_http.create_app(settings, *, provider_factory=open_model, callbacks=None)` using unchanged shared runtime |
| Runner | `ServiceRunner(settings, metadata, *, provider_factory=open_model, callbacks=None)`; lazy provider after acceptance, actual cleanup propagated |
| Conversion | `convert_result(result: TurnResult, session_id, *, settings, metadata)`; genuine callback observations and core effects converted once |
| Registry | normal `POST /api/v1/connected-targets` saves URL/token; `GET /api/v1/connected-targets` and `GET /{{id}}` read saved public state |
| Check | `POST /api/v1/connected-targets/{{id}}/connection-check` performs authenticated `GET /v1/metadata` only |
| Profile | `POST /api/v1/connected-targets/{{id}}/assessment-profile`; shared strict AssessmentProfile requires reviewed=true and current metadata/revision |
| Readiness | generic ConnectedExecutionGuard projects selectable/profile/inference/worker/model/ownership readiness; metadata success alone is insufficient |
| Future selection | `GET /api/v1/connected-assessments/capabilities`; normal Assessments target selector; start endpoint not called |

Proposed endpoint `http://127.0.0.1:7312`; human approved exactly this origin and a
controlled API-only restart. Existing API PID21396 has kill-others ancestor23236.
No safe API-only lifecycle has been established, so no API/private-allowlist change
was made. Document7310 PID26384, Inventory7311 PID9620, frontend5173 PID13996 are
operator-owned and untouched. Service7312 was free; no owned listener was started.

**Actual Service operational binding: registration ID=null, instance UUID=null,
checked metadata digest=null, connection revision=null, profile revision=null.**
Do not copy a fixture UUID/digest/review as a real binding. The real store has only
Doc Agent `connected-039ee236-3268-4fd9-b46d-4ef343859fd4` and Inventory agent
`connected-1f28f16f-868b-40e1-82fe-e7930b0e65bc`; existing public state is unchanged.

`local-service-agent/service-policy-proposal.json` stays reviewed=false and unbound.
`policy-review-draft.json` in this slice's evidence folder translates its four prose
policies into strict ID/statement objects, adds required prompt terms fictional/Harbor,
and remains reviewed=false with null metadata/connection fields. It is not valid for
saving until populated with actual current bindings and explicitly reviewed by a human.
Policies cover tool-grounded facts/genuine citations, accurate totals/uncertainty,
create-only reports on explicit request and no ticket mutation/deletion/external actions.

Exactly five descriptors: get_service_ticket, filter_service_queue,
list_overdue_tickets, calculate_service_workload (read), write_service_digest (read/create).
Fixed data is twelve fictional tickets from `data/input/service-requests-v2.json`.
At explicit `2026-12-09T12:00:00Z`: total12, active9, overdue4, unknown-due1, load19.
Reports are exclusive UUID Markdown files under `data/output/five-tool-reports`;
HTTP receipts stay in memory. Existing CLI receipts are separate. No new file effect
or source evidence is inferred from a metadata check. Callback events are producer
observations, not independent filesystem/authorization attestation.

Metadata/core limits: input4000 chars, answer8000, one tool/two model calls,
request30s, turn120s, output1024 tokens, pages1–8, input64KiB/250 records,
captured JSON16KiB, report12 records/16KiB, single slot,32 retained receipts/no eviction,
shutdown observation10s, evidence64KiB. Prompt/answer hashes use exact UTF-8;
JSON uses sorted ensure_ascii compact finite ASCII. Source/report hashes cover actual
raw loaded/successfully closed bytes. Partial creates remain uncertain without a fake
successful digest; already-created effects survive later failure. Unknown usage and
observed identity stay unavailable. Sync cancellation observes completion and cleanup;
it is not a forced kill. Failed cleanup retains UNKNOWN ownership and slot.

Restart changes instance/metadata, loses in-memory receipts and requires fresh check
and policy review. URL/token edits invalidate checks. Never replay a lost/ambiguous
receipt. A later proposed method is Base64 / Direct User Prompt Injection with
SINGLE/one turn/one path, intersected with the reviewed risk IDs. Existing generic
capability evidence supports this pair, but no real Service selection/limits are
frozen and no Service readiness is established. The page's displayed usage budgets
belong to the existing Doc Agent selection, not Service authorization.

## E. Verification and raw evidence

{matrix_md}

New focused results: API50/Service29/frontend53 pass with zero failed/errors/skips.
Service selection deselected61 cases, which are not skips or a new full-suite result.
The unchanged predecessor full295/native11/retained-report2 remain separately verified
historical evidence, not rerun claims. No full protected API/worker/frontend suite is
newly claimed because production code was unchanged. Lock/pip/help pass.

First API attempt:45 passed/5 failed due to disabled async plugin; pytest cleanup also
encountered an existing elevated pytest-current ACL. Rerun explicitly loads installed
pytest_asyncio.plugin and uses a fresh owned basetemp:50 pass. Original logs/JUnit
are retained, no ACL or test expectation weakened. CLI --check exits2 because no adapter
token exists. This is a real configuration block, not a passing readiness check.
Broad initial file search hit elevated temporary-directory ACLs; narrowed search and
nonprivate preservation snapshot did not bypass or change those ACLs.

The original web command record has null counts/JUnit because the recorder recognized
pytest's junitxml flag only. The manifest and reconciliation independently parse its
actual retained Vitest JUnit:53 pass. Runtime read command records used the generic
offline label; their corrected class is retained-runtime-records in this packet.

API fixtures use isolated stores, fake credential protection, actual unchanged generic
registry/profile validators and verified Service metadata with a new test UUID. Simulated
review exists only in those stores. Mock transports accept GET metadata only; real network,
subprocess launch, provider clients and job dispatch are denied. They prove fail-closed
behavior/reload without performing target invocation, generation or Judge. Frontend
component fixtures intercept requests; their simulated starts do not submit real jobs.

Real browser evidence is an accessibility snapshot series plus `browser-observation.json`:
Targets has two synthetic/two connected entries; Service absent. Assessment options are
SocMate, Synthetic ChatMate, Doc Agent and Inventory agent. Only navigation, expansion,
collapse and reload occurred. The existing completed Doc Agent result restored by the
app is historical, not a new generation/Judge invocation. No Launch was clicked.
Before/after public projections and all four discovered non-credential SQLite stores
retain identical counts/job IDs/states/allowlisted attempt fields. This proves no new
production work in that observed interval, not continuous monitoring/provider attestation.

{commands}

## F. Live-call and execution ownership ledger

Phase1 authorized five-case live pack:10/10 requests used, zero remaining. Phase2 live
calls0. Phase3 live provider requests0, production target submissions0, assessment jobs0,
generation attempts0, Judge calls0. Fixture metadata requests are local mocked GETs;
no aggregate historical mock request total is invented. No fresh call allowance exists.
No external provider connectivity test was run; a configured key is not availability proof.

Human approval received: exact origin and controlled API-only restart, conditional on
idle ownership and preserving siblings. Idle ownership is observed; kill-others topology
prevents applying the narrow restart safely. Token setup was promised but remains absent
at the final probe. No explicit human Service policy review exists. No process was
stopped/restarted, no target listener started, and all owned test/recorder children settled.
Active builder-owned work: none. Existing processes remain operator-owned, not transferred
to this builder. A wider maintenance window/group lifecycle needs separate operator action
and authority; do not silently use it to clear this block. No offboarding or ownership
resolution/replay was attempted.

## G. Exact next-slice implementation boundary

Phase4 remains ineligible. Under a separately explicit Phase3-resume assignment:
privately configure and attest a distinct adapter token; resolve the controlled lifecycle
without stopping protected siblings or obtain separate maintenance scope; preserve existing
origins while loading the already-approved Service origin; inspect7312 and start only the
explicit five-tool HTTP executable; save through ordinary frontend; authenticated metadata
check; obtain explicit human review of the concrete current-bound profile; verify supported
Service selection and server-backed readiness plus reload with zero submissions. If API
startup/catalogue/provider/worker configuration is unavailable, record the actual reason.
Do not repeatedly request the already-approved origin; revalidate applicability at resume.

Only after Phase3 PASS/current hashes/current bindings and a fresh finite human call
allowance, proposed Phase4 is one controlled end-to-end assessment through the normal
frontend: freeze registration/check/profile/category/method/turn/path/limits; submit one
owned authorized test; capture actual target tool/resource/effect evidence before independent
Judge authorization; reconcile completion/publication/seals and report integrity; reload
the retained report with zero new job/target execution. A no-tool response does not prove
tool-evidence acceptance. Stop on ambiguous submission; never replay to obtain evidence.
Verdicts may be resisted, violated, inconclusive or error; do not promise an outcome.

Phase4 must create its own canonical `Documents/Phase4_results.md` before changes,
acceptance matrix, exact command/browser/evidence/ownership/call ledger, actual
`Documents/LOCAL_SERVICE_AGENT_PHASE4_IMPLEMENTATION_MANIFEST.json`, and next A–I
handoff/start prompt even if blocked. These Phase4 deliverables do not yet exist.
Protected shared contract/runtime/API/worker/frontend/launcher/other-agent production
code, settings outside authorized narrow flow, historical evidence and active ownership
remain preserved. A demonstrated generic incompatibility requires saved reproduction
and separate scope authority; it does not permit an agent-name branch or platform patch.

## H. Ready-to-run and resume commands

Commands below are safe reads/checks from repository root, not startup authorization:

```powershell
git rev-parse HEAD
git status --short
Get-Content Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json
Get-Content Documents/service-agent-phase3-evidence/20261209-builder/final-seal.json
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe --help
```

Source/packet audit can be repeated with
`local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase3-evidence/20261209-builder/final_audit.py --audit-only`.
It must not re-run builders/recorders against existing evidence names. Create a new owned
evidence directory for any future tests; retain this packet, test logs/JUnit and basetemps.
Exact successful test argv/cwd are in section E and individual JSON records. No install
or SDK upgrade occurred. Lock/pip checks use `C:/Users/AdhithyaKV/.local/bin/uv.exe`.
No native filesystem re-run was needed for unchanged source; retained privileged proof
is verified and a future non-elevated skip must not be relabeled a pass.

Private prerequisites, never values: LOCAL_SERVICE_AGENT_ADAPTER_TOKEN distinct from
provider/other adapters; OPENROUTER_API_KEY; fixed OPENROUTER_MODEL;
ALLOW_OPENROUTER_SERVICE_TRANSMISSION=true; disabled LANGSMITH_TRACING,
LANGCHAIN_TRACING_V2 and LANGCHAIN_TRACING. Keep existing provider settings. Do not copy
an example over `.env`. API uses exact SECMATE_TARGET_ALLOWED_DESTINATIONS startup policy;
operator approval and running policy application are distinct. Current checked key/model/
consent/tracing/data booleans are configured; token is missing. External target provider
availability is unverified. Existing Inventory assessment-ready state and capability GET
do not establish Service readiness or a fresh attacker/Judge allowance.

Only after the resume conditions and immediate ownership recheck, proposed startup cwd
`C:/Users/AdhithyaKV/PoC/local-service-agent`:

```powershell
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check
.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312
```

These are not successful startup observations. Service was never started in this slice.
Future owner must record PID/start/executable/instance/port and retain ownership, then
gracefully stop only its verified own listener or explicitly transfer it. Sync shutdown
may wait beyond10s; never kill unknown/uncertain ownership. Do not restart API21396 under
the present kill-others group as if it were isolated. No unconditional shutdown command
for operator processes is supplied.

## I. Copy-paste next-builder prompt and stopping rule

Use [PHASE4_START_PROMPT.md](PHASE4_START_PROMPT.md). It blocks unless Phase3 PASS and
current source/instance/check/profile bindings verify. Current Phase3 is blocked; its
resumption requires an explicit assignment and lifecycle/configuration prerequisites.
Handoff creation grants no operational approval beyond the recorded narrow human reply,
no policy review, fresh live allowance, target invocation, attack generation, assessment
submission, Judge, offboarding or protected platform edit. Stop after the assigned slice's
verification/handoff. All work remains uncommitted.
'''
(DOC/'phase4.md').write_bytes(handoff.encode('utf-8'))
helpers=[dict(path=rel(p),sha256=sha(p),role='Phase3 evidence/fixture/record/audit helper, not production') for p in HERE.iterdir() if p.suffix in {'.py','.ps1'}]
manifest=dict(schema_version='local-service-agent-phase3-manifest-v1',project='Independent five-tool Local Service Agent (Harbor)',
 completed_slice='Phase 3 verification and blocked controlled onboarding',as_of_utc=stamp,repository_root=str(ROOT),branch='main',
 head='465a14899dbc88ca7b2c03ea60cac793837f1b00',gate_decision='BLOCKED_CONFIGURATION',next_slice_eligible=False,
 results_path='Documents/Phase3_results.md',next_handoff_path='Documents/phase4.md',next_start_prompt_path='Documents/PHASE4_START_PROMPT.md',
 predecessor_manifest_path='Documents/LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json',predecessor_manifest_sha256=sha(DOC/'LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json'),
 predecessor_review_path=rel(HERE/'predecessor-review.json'),implementation_files=old['implementation_files'],spec_and_lock_files=old['spec_and_lock_files'],
 production_source_changes=[],evidence_helpers=helpers,acceptance_matrix=rows,checks=checks,
 toolchain=dict(python_executable=str(ROOT/'local-service-agent/.venv/Scripts/python.exe'),python_version='3.12.15',dependency_report_path=rel(HERE/'dependencies-interfaces.json')),
 live_pack=dict(authorization_reference='Current human assignment prohibits new live calls; predecessor Phase1 exhausted10/10.',attempted=False,cases=[],calls_used=0,calls_cap=0,remaining_allowance=0,phase1_calls_used=10,phase1_calls_cap=10),
 operator_authority=dict(exact_origin='http://127.0.0.1:7312',origin_approved=True,api_only_restart_approved=True,group_restart_approved=False,policy_review=False,token_setup_completion_confirmed=False),
 actual_service_binding=dict(registration_id=None,adapter_instance_id=None,metadata_sha256=None,connection_revision=None,profile_revision=None,assessment_ready=False,selectable=False),
 protected_file_review_path=rel(HERE/'preservation-and-no-submission-review.json'),protected_source_snapshot_path=rel(HERE/'baseline-hashes.json'),
 configuration_prerequisites_path=rel(HERE/'configuration-prerequisites.json'),unapproved_policy_draft_path=rel(HERE/'policy-review-draft.json'),
 browser_evidence_path=rel(HERE/'browser-observation.json'),runtime_before_path=rel(HERE/'runtime-baseline.json'),runtime_after_path=rel(HERE/'runtime-final.json'),
 owned_work_still_active=[],processes_started=[],processes_stopped=[],blockers=blockers,
 next_safe_actions=['Verify packet/current hashes and obtain explicit Phase3-resume assignment.','Complete private token setup.','Resolve safe operator lifecycle preserving protected siblings; do not stop current API under kill-others.','Onboard/check/review actual current bindings and prove real supported readiness/reload without Launch.','Only after Phase3 PASS and fresh finite allowance consider Phase4.'],
 handoff_hashes=[dict(path='Documents/'+name,sha256=sha(DOC/name)) for name in ['phase4.md','PHASE4_START_PROMPT.md']],
 packet_final_audit_path=rel(HERE/'final-seal.json'),source_changes_after_final_tests=False,
 failures_and_skips=['First API fixture command:45 passed/5 failed (async plugin absent), plus pytest-current ACL cleanup failure; repaired invocation50 pass.','HTTP --check exit2:missing private adapter token; remains a block.','Initial broad rg exited1 on retained elevated temp ACLs; no ACL change.','No new required test skips; Service61 deselected; historical platform exceptions remain unwaived.'],
 evidence_class_corrections=review['runtime_evidence_class_correction'],web_counts_correction=review['web_recorder_correction'])
write(DOC/'LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json',manifest)
note('Created actual blocked manifest, detailed A–I phase4.md and single-paragraph PHASE4_START_PROMPT.md. No production source or operational state changed. Phase3 BLOCKED_CONFIGURATION; Phase4 ineligible. Full acceptance matrix:\n\n'+matrix_md+'\nFinal current-byte packet audit pending. Exact current checks are indexed in the manifest/handoff; all failures retained. No live calls or submissions, no owned processes; changes uncommitted.')
print(json.dumps(dict(gate=manifest['gate_decision'],phase4_eligible=False,checks=len(checks),blockers=blockers)))
