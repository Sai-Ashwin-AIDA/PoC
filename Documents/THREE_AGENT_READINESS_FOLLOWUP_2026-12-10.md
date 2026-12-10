# Three-agent readiness follow-up — December 10, 2026

Scope: truthful readiness display, metadata-only connection verification, and Phase 4 lifecycle planning.
The user requested all three agents have equivalent assessment functionality and live Judge acceptance.
No live attack workflow is executed by this follow-up. Do not represent metadata/configuration or fixture tests as live attack/Judge acceptance.

Changes:

- `apps/web/src/ModulePages.tsx`: connected cards reflect server assessment readiness/selectability and setup reasons rather than always saying unavailable.
- `apps/web/src/TargetOnboardingPage.tsx`: onboarding help describes both supported contracts and the v2 policy review requirement.
- `Documents/three-agent-readiness-20261210/verify_readiness.py`: refresh only stale checks through the standard registry API, retain public projections and compare execution-store counts/job states. No credentials read, policy approvals, registration replacement, process restart or assessment submission.

Historical reports/manifests remain historical; this follow-up does not overwrite their evidence or seals.
Phase 4 all-three operational acceptance remains pending until independently supported by actual terminal target/Judge/report evidence for every target. A completed result for one agent is not proof for the other two.

## Final verified configuration outcome

The operator explicitly approved both concrete drafts in `three-agent-readiness-20261210/policies-for-human-review.json`.
The retained draft file deliberately remains reviewed=false. `save_approved_profiles.py` saved reviewed=true only after that
actual approval, checking exact revision/digest bindings and recording each response. No automatic policy discovery or rebinding.

| Agent | Saved profile revision | Connection | Profile ready | Assessment ready | Selectable |
|---|---:|---|---|---|---|
| Doc Agent | 1 | CONNECTED | Yes | Yes | Yes |
| Inventory agent | 3 | CONNECTED | Yes | Yes | Yes |
| Local Service Agent (Harbor) | 1 (unchanged) | CONNECTED | Yes | Yes | Yes |

All three passed a fresh registry detail GET reload. Execution-store counts and settled job states were unchanged across
metadata refresh and profile saves. No Launch, agent run, provider generation, target inference or Judge call occurred.
Evidence: `three-agent-readiness-20261210/live-readiness.json`, `profile-save-started.json`, per-target save receipts and
`after-approved-profiles.json`. Metadata checks/approved profile storage are configuration evidence, not live assessment evidence.

Production changes are the two frontend text/readiness corrections listed above. No API/worker/adapter/shared-runtime dispatch
change was needed for onboarding readiness. Per-target reviewed policy content remains configuration rather than a source branch.
Three successful registrations do not establish the absence of all hardcoded assumptions; retain the earlier legacy-v1 findings.

Phase 4 planning now includes generic offboarding with idle ownership/race guards, removal of Secmate-held endpoint and token
ciphertext/current profile/check state, store-remnant handling, truthful deletion limits and fresh manual re-onboarding with the
same endpoint/token and a new registration. Adapter-owned `.env` credentials remain with the target; they are not Secmate's saved
connection copy. Historical reports remain readable without executing again. Offboarding implementation is still pending.

## Fresh validation

- Cwd `apps/web`: `npm.cmd test -- --run --maxWorkers=4 src/TargetsPage.test.tsx src/TargetOnboardingPage.test.tsx src/ConnectedTargetPage.test.tsx src/UniversalConnectedTarget.test.tsx --reporter=default --reporter=junit --outputFile=C:/Users/AdhithyaKV/PoC/Documents/three-agent-readiness-20261210/web-readiness.xml`: exit 0; 51 passed, zero failures/errors/skips; 20.08 seconds reported by Vitest. Four new cases cover unchecked, ready, blocked reason and inconsistent selectability states. Logs/JUnit retained.
- Cwd `apps/web`: `npm.cmd run build`: exit 0; TypeScript and Vite passed. `web-build.log` retained; tool elapsed 6.19 seconds.
- Cwd repository root: `apps/api/.venv/Scripts/python.exe Documents/three-agent-readiness-20261210/verify_readiness.py`: exit 0; metadata-only refresh; 0.84 seconds tool elapsed.
- Cwd repository root: `apps/api/.venv/Scripts/python.exe Documents/three-agent-readiness-20261210/prepare_review_drafts.py`: exit 0; two unapproved drafts retained; 0.53 seconds tool elapsed including prompt update.
- Cwd repository root: `apps/api/.venv/Scripts/python.exe Documents/three-agent-readiness-20261210/save_approved_profiles.py`: exit 0 after actual operator approval; 0.84 seconds tool elapsed.
- `git diff --check`: passed; unrelated existing line-ending advisories do not indicate a whitespace failure.

One combined documentation/test patch failed atomically because it matched only part of the single-line historical start prompt;
no files from that attempt were changed. The patch was reapplied without that partial context and the historical prompt preserved
under a new current-scope preface. Two initial source-read path guesses were corrected; no files were modified by those reads.

Changes remain uncommitted. Existing running operator processes were not restarted. Next-start launcher behavior is unchanged
from the earlier authorized all-three startup edit. Current configuration gates pass; all-three live assessment/Judge acceptance
remains unproven and Phase 4 completion is not declared.
