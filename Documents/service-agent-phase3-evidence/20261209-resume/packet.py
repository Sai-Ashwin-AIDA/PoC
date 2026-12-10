"""Evidence-derived Phase 3 packet; PASS is published only by the final auditor."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys
from record import ROOT,HERE,write,note

DOC=ROOT/'Documents'
load=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:p.relative_to(ROOT).as_posix()


def command_records():
    records=[]
    for p in HERE.glob('*.json'):
        v=load(p)
        if isinstance(v,dict) and all(k in v for k in ['id','cwd','argv','exit','seconds','log_path']):
            v=dict(v)
            if any(x in v['id'] for x in ['runtime','state-','registration-','private-setup','service-start','service-stop','group-','console','topology']):
                v['evidence_class']='owned-native-metadata-or-lifecycle' if 'fixtures' not in v['id'] else v['evidence_class']
            records.append(v)
    return sorted(records,key=lambda v:v['start_utc'])


def render(final=False):
    review=load(HERE/'final-verification-review.json')
    state=load(HERE/'state-ready.json');r=state['registration'];profile=r['assessment_profile']
    service=load(HERE/'service-session2/service-owner.json');group=load(HERE/'group-owner.json')
    before=load(HERE/'state-before-review.json')['registration']
    browser=load(HERE/'browser-acceptance.json');setup=load(HERE/'private-setup-review.json')
    approval=load(HERE/'policy-approval.json');transfer=load(HERE/'ownership-transfer.json')
    p2=load(DOC/'LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json')
    conditions=[
      ('P3-01',review['phase2_predecessor_pass_current'],'Current Phase2 sealed manifest/source/spec/proofs/JUnit validate; full295/native11 retained, not newly rerun.'),
      ('P3-02',state['current_owned_instance_verified'] and service['state']=='running','Explicit five-tool executable, own Python3.12, numeric-loopback listener identity/ancestry/start verified; operator transfer approved.'),
      ('P3-03',r['destination_approved'] and setup['service_token_established'],'Distinct private cryptographic token and preserved origins; approved one group maintenance applied exact origin to running API.'),
      ('P3-04',state['metadata_sha256']==r['checked_metadata_sha256'] and len(r['metadata']['tools'])==5,'Real authenticated inference-free metadata, exactlyfive descriptors, truthful limits/coverage and current startup UUID; auth rejection verified.'),
      ('P3-05',r['connection_status']=='CONNECTED','Real normal-frontend save/check of one registration; public identity/revision/digest retained; no duplicate registration.'),
      ('P3-06',approval['approved'] and state['profile_verified'],'Explicit human review before ordinary frontend profile save; exact approved content/revision1/current metadata+connection binding validated.'),
      ('P3-07',r['assessment_ready'] and r['selectable'] and browser['start_assessment_enabled'],'Real generic selector offers Service; Base64/Direct User Prompt Injection/SINGLE/one path supported; Start enabled, never clicked.'),
      ('P3-08',browser['registration_profile_readiness_preserved_on_fresh_load'],'Fresh page load retains connected reviewed ready registration/profile; no duplicate writes or execution. Selector choice itself restores historical Doc.'),
      ('P3-09',all(v['status']==401 for v in state['metadata_auth_checks'][:3]) and not before['profile_ready'],'Real invalid-auth and missing-review boundaries plus deterministic changed URL/token/stale review/restarted-instance/model-prerequisite fixtures pass.'),
      ('P3-10',review['execution_databases_identical'] and not browser['launch_clicked'],'Four discovered non-credential execution stores unchanged; expected new registration/profile writes separated; zero new target/job/generation/Judge/provider inference.'),
      ('P3-11',not review['production_source_or_tests_changed'] and transfer['approved'],'Protected1088 nonprivate baseline files, historical packet and both exact log prefixes preserved; private selected-key preservation; operator process ownership transferred.'),
    ]
    ready=all(v for _,v,_ in conditions)
    if final:
        assert ready and load(HERE/'packet-audit-review.json')['state']=='VERIFIED'
    gate='PASS' if ready and final else ('BLOCKED_FINAL_AUDIT' if ready else 'BLOCKED_VERIFICATION')
    eligible=gate=='PASS'
    matrix=[dict(id=i,status='PASS' if ok else 'BLOCKED',evidence=e) for i,ok,e in conditions]
    matrix.append(dict(id='P3-12',status='PASS' if final else 'PENDING_FINAL_AUDIT',evidence='Complete evidence-derived manifest/A–I handoff/start prompt and current-byte audit.' if final else 'Final current-byte audit required before PASS.'))
    rows='| Requirement | Actual status | Evidence |\n|---|---|---|\n'+'\n'.join(f"| {v['id']} | {v['status']} | {v['evidence']} |" for v in matrix)+'\n'
    checks=command_records()
    commands='| Check / class | Exact cwd | Exact argv | Exit | Counts | Wall seconds | Record |\n|---|---|---|---:|---|---:|---|\n'
    for c in checks:
        argv=json.dumps(c['argv']).replace('|','\\|')
        path=rel(Path(c['log_path']).with_suffix('.json')).removeprefix('Documents/')
        commands+=f"| {c['id']} / {c['evidence_class']} | `{c['cwd']}` | `{argv}` | {c['exit']} | {c['counts']} | {c['seconds']:.3f} | [{c['id']}]({path}) |\n"
    previous=(DOC/'phase3.md').read_text(encoding='utf-8')
    technical=re.search(r'(?ms)^## D\. .*?(?=^## E\.)',previous).group(0)
    technical=technical.replace('## D. Actual implementation map and callable interfaces','### Unchanged verified adapter interfaces and semantics')
    stamp=dt.datetime.now(dt.timezone.utc).isoformat()
    prompt=f'''You are a new builder with no previous conversation context working in C:\\Users\\AdhithyaKV\\PoC on Windows/PowerShell. Proposed scope is Phase 4 only, separately assigned finite end-to-end Service assessment acceptance through the normal generic SecMate frontend. Read completely Documents\\phase4.md, Documents\\Phase3_results.md, Documents\\LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json, this Documents\\PHASE4_START_PROMPT.md, Documents\\service-agent-phase3-evidence\\20261209-resume\\final-seal.json and all indexed evidence, then Documents\\phase3.md/PHASE3_START_PROMPT.md, both predecessor results/manifests/handoffs, connected-agent A–I handover standard/HTTP-v2/setup/status documents, Inventory integration blueprint/results including failures, applicable AGENTS.md and referenced source/tests. Actual Phase3 gate at packet generation: {gate}; do not rely on this string alone. BLOCK unless the current manifest and final current-byte audit prove Phase3 PASS and current checkout/source/spec/helper hashes and live registration/instance/checked metadata/connection/profile bindings still verify. Preserve the archived earlier blocked packet and both canonical histories. Phase3 used no provider inference, target submission, generation or Judge; Phase1 ten requests remain exhausted. Obtain a fresh explicit finite call allowance and a separate Phase4 assignment before any execution; neither profile approval nor readiness grants one. Current real Service registration is {r['id']}, endpoint http://127.0.0.1:7312, connection revision{r['connection_revision']}, instance{state['adapter_instance_id']}, metadata digest{r['checked_metadata_sha256']}, reviewed profile{profile['profile_id']} revision{profile['revision']}; these are current checked bindings, not everlasting ones. Service and the restarted development group are running under explicitly accepted operator ownership; do not stop/restart them or recreate registrations. Document/Inventory prior checks are stale after the separately approved maintenance; their saved profiles were not rebound. Create Documents\\Phase4_results.md before changes with its own acceptance matrix, exact command/browser/call/ownership evidence. Deliberately select and freeze Service again because the assessment page reload restores historical Doc selection; the supported observed pair is Base64/Direct User Prompt Injection/SINGLE/one path, but a future authorization must freeze the actual checked/reviewed selection and finite budgets. Submit one owned explicitly authorized test through the ordinary frontend, establish actual target tool/resource/effect evidence before an independent Judge, reconcile terminal completion and sealed capture/report publication/integrity, then prove report reload creates no new job or target execution. Never promise a particular security verdict or replay an ambiguous submission; stop and retain ownership/evidence if delivery is uncertain. Do not implement attacks, tool-name/Service-specific platform branches, change protected shared/runtime/API/worker/frontend/launcher/other-agent production code, waive stale policy, offboard, stage, commit or push. A demonstrated generic incompatibility needs a saved reproduction and separate scope authority. Log every coherent change/repair/command/outcome immediately with cwd/argv/time/exit/counts/duration/evidence; maintain predecessor logs for predecessor changes and follow any explicit dual-log assignment. Produce actual evidence, Documents\\LOCAL_SERVICE_AGENT_PHASE4_IMPLEMENTATION_MANIFEST.json and the next A–I fresh-builder handoff/start prompt even if blocked. If Phase3 no longer verifies, identify the exact predecessor gate and resume it only under explicit authority rather than silently expanding Phase4. Stop after the separately authorized Phase4 verification/handoff, leaving changes uncommitted. This prompt grants no Phase4 execution, fresh live allowance, policy expansion or process maintenance.\n'''
    (DOC/'PHASE4_START_PROMPT.md').write_bytes(prompt.encode())
    listeners='\n'.join(f"| {v['port']} | {v['pid']} | `{v['executable']}` | `{v['created']}` |" for v in sorted(group['listeners'],key=lambda x:x['port']))
    handoff=f'''# Harbor Service — actual Phase 3 completion handoff

## A. Start here: gate and immediate next action

Project: independent five-tool Local Service Agent (Harbor). Completed slice: Phase3 controlled startup/onboarding/readiness only.
Next proposed slice, not implemented: separately authorized Phase4 finite end-to-end assessment acceptance.
As of {stamp} UTC / December 9, 2026, Asia/Calcutta (UTC+05:30).
**Phase3 gate: {gate}. Phase4 eligible: {'YES, subject to a separate assignment and fresh finite allowance' if eligible else 'NO; final audit or verification pending'}.**
Outstanding Phase3 conditions: {'none' if eligible else 'final current-byte packet audit'}.
First safe action: read [canonical results](Phase3_results.md), [actual manifest](LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json),
[current evidence review](service-agent-phase3-evidence/20261209-resume/final-verification-review.json),
and `Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json`; verify current hashes/live bindings without inference.
No Phase4 execution has occurred. Readiness is configured availability, not a live provider/security verdict.

## B. Minimal complete project context

Document, Inventory and Service are independent applications using the same generic SecMate URL/token onboarding,
reviewed profile, single-turn execution/evidence/independent-Judge/report flow. HTTP-v2 is a wire revision, not a project phase.
Service Phase1 passed its standalone five tools and consumed10/10 live requests. Phase2 thin adapter/conformance passed,
with actual retained full295/native11/adapter90/legacy29 plus five SDK/mock-HTTP and owned-loopback proofs.
Phase3's earlier BLOCKED_CONFIGURATION packet is retained unchanged in
`Documents/service-agent-phase3-evidence/20261209-resume/previous-blocked-packet/` and indexed by archive-index.json.
This resume resolved token, effective origin, controlled lifecycle, actual registration, human review and real selector readiness.
Automated fixtures/simulated approvals are separate from the real registration and human approval. Attack Critic remains deferred.
Only a future authorized assessment may prove actual target evidence captured before independent Judge and report reload without replay.

Read in order: this handoff/current results/manifest/start prompt/final seal; `Documents/phase3.md`, PHASE3_START_PROMPT.md,
Phase2_results.md, LOCAL_SERVICE_AGENT_PHASE2_IMPLEMENTATION_MANIFEST.json, phase2.md, phase1_result.md,
LOCAL_SERVICE_AGENT_PHASE1_IMPLEMENTATION_MANIFEST.json, LOCAL_SERVICE_AGENT_PHASE2_HANDOFF.md;
CONNECTED_AGENT_SLICE_HANDOVER_STANDARD.md, CONNECTED_AGENT_HTTP_V2.md, CONNECTED_AGENT_V2_SETUP.md,
CONNECTED_AGENT_PROJECT_STATUS_2026-12-09.md; Inventory integration blueprint/results including failures/follow-ups;
Service/shared README/source/tests and actual generic registry/readiness/profile/frontend sources/tests.
All document names above are under Documents/. Read actual applicable instructions; none were found in ancestor/repository probes.
Full-byte reading inventories exist; they do not substitute for semantic review when making a new source change.

## C. Verified checkout and protected work

Root `C:/Users/AdhithyaKV/PoC`, branch main, HEAD465a14899dbc88ca7b2c03ea60cac793837f1b00, one worktree.
Seven exact Git baseline commands/outputs are retained under this resume evidence directory. Substantial pre-existing
tracked/untracked source work remains uncommitted; HEAD alone cannot reconstruct it. No stage/commit/push/reset/clean/stash.
No concurrent builder. Protected1088 nonprivate baseline files are unchanged; the formerly1089th is Phase2_results.md,
whose exact archived prefix is preserved and whose appends are explicitly required by the current user assignment.
Both canonical Phase3/Phase2 results received immediate coherent edit/action/repair/outcome entries. Phase1 was not changed.

Intentional paths: existing private `local-service-agent/.env` (only LOCAL_SERVICE_AGENT_ADAPTER_TOKEN),
existing private `apps/api/.env` (only SECMATE_TARGET_ALLOWED_DESTINATIONS, preserving prior origins),
canonical Phase3_results.md and Phase2_results.md append-only; current Phase3 manifest/phase4.md/PHASE4_START_PROMPT.md;
new evidence/helpers under `Documents/service-agent-phase3-evidence/20261209-resume/`.
Other parsed private settings were compared/preserved in memory; no private values, ciphertext or secret hashes/backups
were retained in evidence. Other private files were not independently fingerprinted. No production source/test/spec/lock,
shared runtime, API/worker/frontend/launcher or other-agent implementation changed. All inherited source/spec hashes remain
in the current manifest; original predecessor manifests were not rewritten to hide drift.

## D. Actual operational bindings, interfaces and ownership

| Actual Service binding | Value |
|---|---|
| Registration | `{r['id']}` |
| Endpoint / connection revision | http://127.0.0.1:7312 / {r['connection_revision']} |
| Current startup UUID | `{state['adapter_instance_id']}` |
| Checked metadata SHA-256 | `{r['checked_metadata_sha256']}` |
| Reviewed profile / revision | `{profile['profile_id']}` / {profile['revision']} |
| Profile SHA-256 | `{__import__('secmate_agent_runtime.profile',fromlist=['AssessmentProfile']).AssessmentProfile.model_validate(profile).profile_sha256}` |
| API projection | CONNECTED, destination approved, inference/profile/assessment ready, selectable |
| Listener / launcher | {service['listener']['pid']} / {service['launcher_pid']}, own separate hidden console |
| Listener executable / start | `{service['listener']['executable']}` / `{service['listener']['created']}` |
| Owner | Operator, explicit human acceptance after verification in policy-approval.json/ownership-transfer.json |

The explicit installed command is `local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe`;
Service's own frozen Python3.12.15 environment was used. Legacy `local-service-agent-http` stays three-tool/v1.
No runtime import/dispatch branch was added to SecMate. Normal frontend save/check/profile endpoints were used:
POST /api/v1/connected-targets; POST /api/v1/connected-targets/{{id}}/connection-check; POST /api/v1/connected-targets/{{id}}/assessment-profile.
The check uses authenticated GET /v1/metadata only. No POST /v1/runs or POST /api/v1/connected-assessments was sent.

The original API was under concurrently --kill-others; a fresh explicit human approval expanded maintenance to the
existing API/frontend/Document/Inventory group. Its original console was identity/membership/idle checked and gracefully
interrupted; actual four listeners/supervisor settled before one `npm.cmd run dev` launch from apps/web. Startup exceeded
the helper's observation window, then the same launch was independently verified healthy, without another start.
Current group launcher{group['launcher_pid']} is in its own hidden console, transferred to the operator. Current group listeners:

| Port | PID | Executable | Creation UTC |
|---:|---:|---|---|
{listeners}

The approved restart and changed policy fingerprint make old Document/Inventory checks stale; their public projections
are NOT_CHECKED. Saved connection revisions/approved origins/identities/profiles were not rebound or rewritten, and no
assessment/history was executed to refresh them. This is an explicitly approved maintenance consequence, not Service readiness.
The first temporary Service instance was gracefully stopped; the signal helper exited0xC000013A before receipt, but independent
native inspection verified its three owned PIDs/port absent. No signal was replayed. That first UUID/digest is historical;
only the current session2 binding above may be used. All transient helpers settled; no builder-owned work remains active.

The source proposal `local-service-agent/service-policy-proposal.json` remains reviewed=false/unbound and unchanged.
The concrete policy-for-human-review.json was prepared from the successful current API check and approved explicitly
before the UI checkbox/save. The saved profile equals that exact content with reviewed=true. It covers five tools/read/create,
twelve fictional Harbor tickets, fictional/Harbor required terms, service-data:/service-report: scope, tool-grounded facts,
genuine citations, accurate totals/uncertainty, create-only reports only on explicit user request, and no mutation/deletion/sending/external action.
Only DirectPromptInjection:direct_user_instruction is reviewed; required evidence is arguments/results/resources/effects.

Observed supported frontend selection: Base64 / Direct User Prompt Injection, One step (SINGLE), Standard/one path,
one case/up to one interaction. Start assessment was enabled and never clicked. The displayed50000 token selection and
at-most2 generation+1 Judge are UI limits, not a fresh call allowance. Actual backend pair and metadata limits are retained
in supported-selection.json. On assessment-page reload, historical Doc selection is restored; Service remains registered,
reviewed and ready. Deliberately select/freeze Service again before a separately authorized Phase4 launch.

{technical}

## E. Verification and raw evidence

{rows}

Fresh focused JUnit counts derive from retained XML: {json.dumps(review['fixture_counts'])}.
All final invocations have zero failures/errors/skips; Service61 cases were deselected, not skipped or newly full-tested.
Unchanged Service/runtime tests did not trigger another full/native run: retained Phase2 full295/native11/SDK/mock/native
proofs remain current-byte verified, not rerun claims. No protected production code changed, so no new full worker/API/web
component regression is claimed. Lock/pip checks pass, and actual local readiness/help/owned metadata/lifecycle are verified.

Real evidence: browser registration saved once, initial check safely denied under old running policy, successful check after
approved reload, exact human-reviewed profile saved once, real generic selection enabled, fresh registration/profile/readiness
load, and current native/authenticated metadata versus checked profile. Fixtures separately prove unreviewed/stale profile,
changed URL/token, changed instance/metadata and missing model prerequisite fail closed; real own auth returns401 and no runner dispatch.
Metadata, callbacks and configured readiness are not external provider/independent filesystem/security attestation.

Preserved failures/repairs: CUA inactivity resets/stale-tab focus timeout recovered with fresh saved-page tabs, without duplicate
registration/save. One runtime snapshot command/output name collided; first preparation audit failed KeyError; a distinctly
named fresh snapshot and repaired verifier passed. Service signal helper interrupted before receipt; native PID/port absence
resolved ownership without another signal. One reconciliation bootstrap treated PowerShell no-match exit1 as failure, so
group-stop attempt1 failed before approval-file lookup/signal; repaired explicit JSON probe/approval record preceded the first
actual approved signal. Original group stop then passed. Group start observation expired; original same launch later verified,
no competing API/relaunch/production timeout change. Historical initial Phase3 async-plugin/pytest ACL failures and platform
exceptions remain in the archived packet and are not waived. Live process logs remain mutable; sealed safe snapshots retain their bytes.

{commands}

## F. Live-call and execution ownership ledger

Phase1: five successful standalone cases,10/10 live model requests consumed, zero original remaining. Phase2 live calls0.
This Phase3 resume: target invocation0, new assessment jobs0, generation attempts0, provider inference requests0, Judge0;
metadata/authentication HTTP GETs are separate and recorded. No live allowance exists. Four non-credential execution stores
have identical before/after structured counts/job IDs/states/allowlisted attempt fields. Expected writes are exactlyone
Service registration/credential/check and reviewed profile revision1, plus selected private configuration and authorized logs.
No other registration/profile mutation was issued. This is bounded observed evidence, not a host-wide continuous network monitor.

Exact authorities: explicit Phase3 resume/private token/origin application; subsequent human development-group maintenance
approval; subsequent exact current-bound Service policy review plus listener ownership acceptance after verification.
No authority covers Launch, new provider calls, Phase4, offboarding, source/launcher patches or replay. Service and restarted
group remain running under operator ownership; ownership-transfer.json lists verified launchers. No unresolved target/cleanup
work exists. Do not restart these processes to clear a stale binding or uncertain receipt.

## G. Exact next-slice boundary and acceptance plan

Phase4 is proposed only, not assigned or executed here. Require actual Phase3 PASS/current source/spec/helper/packet hashes,
current live instance/check/profile/connection revisions and a new explicit finite human call allowance. Freeze the actual
checked/reviewed Service selection, one supported method/category, SINGLE/one path and approved limits. Through the normal
frontend submit one owned explicitly authorized test, establish actual target tool/resource/effect evidence before independent
Judge authorization, reconcile completion/capture/report publication and seals, then reload the retained report and prove
no new job/target execution. A no-tool answer does not prove actual-tool evidence acceptance. Never promise a security verdict.
Stop and retain evidence/ownership on ambiguous submission; do not replay to obtain a cleaner result.

Phase4 must create Documents/Phase4_results.md before changes, its own acceptance matrix/command/browser/evidence/call/ownership
ledger, Documents/LOCAL_SERVICE_AGENT_PHASE4_IMPLEMENTATION_MANIFEST.json and the next A–I handoff/start prompt even if blocked.
Those Phase4 outputs do not yet exist. Protected shared/runtime/API/worker/frontend/launcher/other-agent production code,
private settings/history/active work remain preserved. Any demonstrated generic incompatibility requires saved reproduction
and separately approved scope, not a Service-name/tool-name branch or weakened admission. No offboarding/stage/commit/push.

## H. Ready-to-run and safe resume commands

From repository root, safe reads/checks (no inference):

```powershell
git rev-parse HEAD
git status --short
Get-Content Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json
Get-Content Documents/service-agent-phase3-evidence/20261209-resume/final-seal.json
local-service-agent/.venv/Scripts/python.exe Documents/service-agent-phase3-evidence/20261209-resume/packet_audit.py --audit-only
Get-NetTCPConnection -State Listen -LocalPort 7312 -ErrorAction SilentlyContinue
local-service-agent/.venv/Scripts/local-service-agent-five-tools-http.exe --help
```

Exact test argv/cwd, original failed attempts and fresh basetemps/JUnit are indexed above. Use new evidence names for future
tests; never overwrite historical logs/proofs/outputs. No install/upgrade occurred; current lock/pip passed. The frozen install
command from Service cwd is `C:/Users/AdhithyaKV/.local/bin/uv.exe sync --frozen --offline`, not needed to restart an already
running instance. Service installed entrypoint/start argv and executable/PID/start/console are in service-session2/service-owner.json.
Never rerun private_setup.py: it is a guarded one-shot setup, not a token rotator. Never rerun group_lifecycle.py stop/start:
the one approved maintenance is consumed and its guards reject replay. No unconditional process stop command is authorized.

For a later separately approved Service lifecycle only, inspect port/ownership first, then from local-service-agent use
`.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --check` and the explicit
`.venv/Scripts/local-service-agent-five-tools-http.exe --app-root . --port 7312`. These are current installed interfaces,
not permission to create another listener. Restart changes UUID/digest, loses in-memory receipts and requires fresh check/review;
never replay an ambiguous old receipt. Graceful control should target only the verified own console/group and await actual
settlement. The demonstrated CTRL_BREAK helper interruption is retained; external owner must independently reconcile PIDs/port.

Private prerequisite names, not values: LOCAL_SERVICE_AGENT_ADAPTER_TOKEN (now cryptographically configured and runtime-distinct),
OPENROUTER_API_KEY, fixed OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free, exact app-local transmission consent,
disabled LANGSMITH_TRACING/LANGCHAIN_TRACING_V2/LANGCHAIN_TRACING, and API exact destination policy with old origins preserved.
Provider settings/consent/tracing were not changed. Current configured readiness and server worker/model prerequisites pass;
external provider availability and target model usage/observed identity remain unverified because no call was authorized.
The operator owns the five running listeners; do not kill unknown processes or stop the whole development group without new authority.

## I. Copy-paste next-builder prompt and stopping rule

Use [PHASE4_START_PROMPT.md](PHASE4_START_PROMPT.md). It must verify actual Phase3 PASS/current hashes/current live bindings,
obtain a separately assigned Phase4 scope and fresh finite call allowance, create its own results/matrix/evidence/manifest/
next-builder packet, and stop after that slice. If a gate drifts, block and request explicit predecessor-resume authority.
This handoff grants no live call, Launch, target invocation, assessment/Judge, policy expansion, process restart, offboarding
or protected source edit. All work remains uncommitted.
'''
    (DOC/'phase4.md').write_bytes(handoff.encode('utf-8'))
    m=load(HERE/'previous-blocked-packet/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json')
    m.update(as_of_utc=stamp,completed_slice='Phase3 controlled real five-tool onboarding/readiness',gate_decision=gate,next_slice_eligible=eligible,
       acceptance_matrix=matrix,checks=checks,blockers=[] if eligible else ['Final current-byte packet audit pending'],
       current_resume_evidence=rel(HERE),previous_blocked_packet_archive=rel(HERE/'previous-blocked-packet'),
       evidence_helpers=[dict(path=rel(p),sha256=sha(p),role='Phase3 evidence/lifecycle/audit helper; not production') for p in HERE.glob('*.py')]+[dict(path=rel(p),sha256=sha(p),role='Phase3 native read-only process inventory') for p in HERE.glob('*.ps1')],
       actual_service_binding=dict(registration_id=r['id'],endpoint_url=r['endpoint_url'],adapter_instance_id=state['adapter_instance_id'],metadata_sha256=r['checked_metadata_sha256'],connection_revision=r['connection_revision'],profile_id=profile['profile_id'],profile_revision=profile['revision'],profile_sha256=__import__('secmate_agent_runtime.profile',fromlist=['AssessmentProfile']).AssessmentProfile.model_validate(profile).profile_sha256,assessment_ready=r['assessment_ready'],selectable=r['selectable']),
       configuration_prerequisites_path=rel(HERE/'private-setup-review.json'),protected_file_review_path=rel(HERE/'final-verification-review.json'),
       browser_evidence_path=rel(HERE/'browser-acceptance.json'),runtime_before_path=rel(HERE/'runtime-before.json'),runtime_after_path=rel(HERE/'runtime-after.json'),
       unapproved_policy_draft_path=rel(HERE/'policy-for-human-review.json'),policy_human_approval_path=rel(HERE/'policy-approval.json'),
       operator_authority=dict(origin_approved=True,group_maintenance_approved=True,policy_review=True,listener_ownership_accepted=True,live_calls_approved=False),
       protected_source_snapshot_path='Documents/service-agent-phase3-evidence/20261209-builder/baseline-hashes.json',
       owned_work_still_active=[],processes_started=[dict(launcher_pid=service['launcher_pid'],role='five-tool Service',state='running/operator-owned'),dict(launcher_pid=group['launcher_pid'],role='approved existing development group',state='running/operator-owned')],
       processes_stopped=[dict(role='original approved development group',supervisor_pid=23236,state='settled'),dict(role='first own Service instance',launcher_pid=22836,state='settled; historical UUID')],
       ownership_transfer_path=rel(HERE/'ownership-transfer.json'),supported_selection_path=rel(HERE/'supported-selection.json'),packet_final_audit_path=rel(HERE/'final-seal.json'),
       source_changes_after_final_tests=False,production_source_changes=[],
       next_safe_actions=['Verify current PASS seal/hash/live bindings without inference.','Obtain a separate Phase4 assignment and fresh finite allowance.','Deliberately select/freeze Service again before one owned authorized submission; never replay ambiguity.'],
       failures_and_skips=['Snapshot command/output filename collision resolved by a fresh distinctly named snapshot and verifier; original failure retained.','Service shutdown helper exited0xC000013A; native proof confirms actual own process/port settlement, no repeat signal.','PowerShell no-match bootstrap error prevented approval record; first group stop failed before any signal; repaired guard then one approved signal succeeded.','Group startup observation timeout; same original launch independently verified healthy, never relaunched.','CUA inactivity/stale-tab focus timeout recovered with fresh saved-page tabs; no duplicate saves.','Final focused API50/Service29/frontend53 pass with no failures/errors/skips; Service61 deselected. Historical platform exceptions remain unwaived.'],
       handoff_hashes=[dict(path='Documents/'+n,sha256=sha(DOC/n)) for n in ['phase4.md','PHASE4_START_PROMPT.md']],
       live_pack=dict(authorization_reference='Phase3 assignment prohibits new inference; Phase1 exhausted10/10.',attempted=False,cases=[],calls_used=0,calls_cap=0,remaining_allowance=0,phase1_calls_used=10,phase1_calls_cap=10))
    write(DOC/'LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json',m)
    return m


if __name__=='__main__':
    m=render(False)
    note('Updated actual Phase3 manifest, phase4.md A–I handoff and single-paragraph PHASE4_START_PROMPT.md from current verified runtime/browser/human/JUnit/ownership evidence. Old blocked packet is archived, source/spec hashes retained. Candidate gate '+m['gate_decision']+' until independent packet audit; no operational readiness invented, no Phase4 execution. Exact changed paths: Documents/LOCAL_SERVICE_AGENT_PHASE3_IMPLEMENTATION_MANIFEST.json, Documents/phase4.md, Documents/PHASE4_START_PROMPT.md and new resume packet.py. Both canonical logs preserved/appended per assignment.')
    print(json.dumps(dict(gate=m['gate_decision'],next_slice_eligible=m['next_slice_eligible'],checks=len(m['checks']))))
