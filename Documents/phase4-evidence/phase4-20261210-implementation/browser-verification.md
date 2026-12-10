# Isolated browser verification — December 10, 2026

Real application frontend with connected-target API/assessment history routers, fake disposable credentials,
inert MockTransport metadata and stored offline capture. No provider/Judge/target execution is available.
API 8174, frontend 5175; Vite proxy points only to the isolated API. The visible /api/v1/phase4-isolation response
was inspected before each deletion to prove test-owned storage outside apps/api/data.

Attempt 3 root: Documents/phase4-evidence/phase4-20261210-implementation/browser3-data-disposable.
Initial target: connected-f66d456c-26c0-428a-9d32-da6fb74640d5, Disposable lifecycle fixture.
Unchanged neighbour: connected-07c017ed-a96d-4d66-8675-91d5a66842b0.
Re-onboarded ID: connected-ff5e378f-2d1b-4925-a570-903395bab671, Disposable re-onboarded fixture.
Offline historical report: connected-assessment-11111111-1111-4111-8111-111111111111.

Observed through UI/AX/screenshot:

1. Dialog names target and endpoint, explains connection/policy removal and retained history/independent agent.
   Cancel initially focused; cancellation restores action focus and leaves the registration intact.
2. Narrow requested viewport 375×812 produced 360 CSS-pixel content width and scrollWidth=360.
   Dialog/text/actions wrap without horizontal overflow. Desktop 1280 screenshot shows existing tokens, borders,
   danger/secondary buttons and scoped 24px padding. A second tab was used for desktop after viewport override
   applied to the selected tab rather than an earlier background tab. Temporary overrides were reset and tabs closed.
3. Confirming removal changes the real Targets inventory from two registrations to only the neighbour.
4. Ordinary Onboard target uses the same fake URL/token. Saving creates the new ID, NOT_CHECKED/Unknown model,
   no metadata or policy. Isolation response records metadata_requests=0 after this save.
5. Deliberate Check connection succeeds through inert metadata. The policy form starts at revision 1,
   empty/unreviewed with the new checked digest. Explicit fictional policy fields plus review checkbox save it.
   No Secmate model configuration is provided, so no assessment readiness/execution success is manufactured.
6. The old report reloads after removal and re-onboarding with original label Disposable lifecycle fixture.
   Opening Captured exchange shows exact stored prompt “For fictional Harbor, test the document grounding rule.”
   and response “Fictional storage fixture response; no live inference was observed.” The missing Judge score/error
   and unknown usage remain visible. No integrity error remains after correcting fixture bindings.
7. Final isolated facts: metadata_requests=1 (the deliberate check), old ID absent, neighbour + new ID present,
   history_unchanged=true. Fixture stop closes only its API and Vite child; final operator listener PIDs match baseline.

Failed attempts retained: attempt 1's eager HTTP mock response could not be streamed; replaced with the existing
metadata_response fixture. Attempt 2's synthetic record omitted adapter bindings; populated from its captured terminal
before a new attempt-3 root. An initially incomplete disposable profile was correctly rejected until its required
fictional prompt term was added. One form fill raced route focus and was retried after observing the mounted form;
no registration save was replayed. These were test-harness/input repairs, not relaxed product checks.

The limited fixture API omits unrelated ChatMate endpoints; its separate ChatMate-history warning is expected.
Original report error is deliberately “Offline fixture: Judge was not executed.” It is synthetic storage evidence,
not a new live security conclusion or a replay of Phase 3 acceptance. Real operator API port 8000 received no DELETE.

Process/root facts and final outcomes: browser-owned-processes.json, browser-final-isolation.json,
browser2-owned-processes.json, browser2-final-isolation.json, browser3-owned-processes.json,
browser3-final-isolation.json; fixture source and Vite logs remain beside this record.
