# Proposed controlled development-group maintenance — approval required

Scope request: one deliberate stop/restart of the existing development group,
after another idle/uncertain-job check. This expands the existing API-only
restart approval; it grants no assessment, provider call or policy review.

The running API is supervised by `concurrently --kill-others` (PID 23236).
Stopping its child can stop the other members. The concrete group is captured
in group-inventory.log; identities must be reverified immediately before action.

| Affected service | Current listener PID | Port |
|---|---:|---:|
| SecMate API | 21396 | 8000 |
| Frontend | 13996 | 5173 |
| Document adapter | 26384 | 7310 |
| Inventory adapter | 9620 | 7311 |

Service is separate: launcher 22836, listener 13672, port 7312, separate hidden
console. It is outside the development group and will not be stopped by the
proposed maintenance. Its lifecycle remains explicitly owned by this builder.
The original four services will be briefly unavailable during the restart.

Preparation completed: archived prior blocked packet, private cryptographic
Service token configured, provider/other settings preserved, both existing
adapters reject that token, Service local check and owned metadata pass, exact
approved origin added while preserving the existing origin list, Service saved
once through the normal frontend (connected-34e941cd-f879-4aa1-ab51-5afc925fd61d,
connection revision 1), reload preserved it. Current API still reports
DESTINATION_NOT_APPROVED. Focused API50/Service29/frontend53 checks pass. No
active/uncertain jobs were found and no target execution occurred.

Shutdown plan: reverify current listener/supervisor/console membership and zero
active or uncertain work; issue a graceful interrupt to the existing development
group through its original console. Do not terminate ChatGPT, the user's shell,
unknown processes or unrelated process trees. If the original console cannot be
controlled safely, ask the operator to stop that group rather than force-kill it.
Observe all four known listeners disappear and the verified group settle before
starting a replacement. A timeout retains ownership and blocks replacement.

Restart plan: from C:/Users/AdhithyaKV/PoC/apps/web run exactly `npm.cmd run dev`
with the existing unmodified package.json launcher and app-local settings, in
one owned console. It starts exactly API/frontend/Document/Inventory. Do not
start a competing API or alter destination enforcement. Keep Service separate.

Verification: retain new process/PID/start/port identities, confirm existing
origins plus exactly http://127.0.0.1:7312 in running policy through the saved
registration's ordinary connection check, verify five-tool/current-instance
metadata and zero new jobs/runs/generation/Judge/provider calls. Existing
registrations, profiles and reports remain stored and are not rewritten.
Restart changes Document/Inventory instance UUIDs; the changed destination-policy
fingerprint also invalidates prior checks. Their historical checks/profiles must
remain truthful/stale, without silently reapproving or rebinding them. That is
an expected maintenance consequence, not authority to assess those agents.

Rollback: if startup/configuration verification fails, retain logs, stop only
the verified newly owned group gracefully and restore only the previous
destination-list value (recorded public origins in private-setup-review.json),
preserving all other private settings and the new Service token. Relaunch the
same existing development command once only after prior ownership is settled.
Never replay or manufacture work; a failed rollback remains explicitly blocked.
There is no downgrade of authentication, destination checks, budgets or tracing.

After the lifecycle succeeds, present the actual current-bound Service policy
for a separate explicit human review. This maintenance approval cannot approve
that policy or authorize Launch, target invocation, generation or Judge.
