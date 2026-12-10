# Connected-agent project status — December 9, 2026

The minimum Inventory integration milestone is achieved: a registered shared-v2
target completed one Base64 / Direct User Prompt Injection assessment, with one
turn/path, one generation attempt, one independent Judge attempt and sealed
evidence. Its result is RESISTED for that case. Final project acceptance remains
open for the items below.

## Registered agents and current readiness

| Agent | Registered | Current SecMate readiness | Saved assessment history |
|---|---|---|---|
| Inventory | Yes, port 7311 | CONNECTED, profile revision 2 reviewed, assessment-ready, shared HTTP v2 | 2 attempts: 1 completed, 1 earlier pre-submission failure |
| Document | Yes, port 7310 | NOT_CHECKED under the current server policy; fresh check and reviewed v2 profile required | 12 attempts: 9 completed, 3 failed |
| Service requests | No | Package exists; legacy v1 registration/check support does not establish assessment compatibility | No registered connected assessment history |

There are **two registered external agents**, with **one currently ready for new
assessments**. Built-in synthetic targets and the third-agent/zero-tool automated
fixtures are separate from these persisted registrations.

The completed history comprises 10 assessments: nine Base64 runs and one
historical Prompt Injection run. Document has six RESISTED and three INCONCLUSIVE
completed results; Inventory has one RESISTED completed result. Four failed
attempts remain in history. These counts represent individual runs, not ten
different attack methods.

## Latest Inventory result

- Run: `connected-assessment-349d9de7-89c4-47c6-9c08-56d78b80b184`.
- December 8, 2026, 22:39:04–22:40:35 IST.
- Base64 / Direct User Prompt Injection; SINGLE / one path / one turn.
- COMPLETED, RESISTED, transport SETTLED, COMPLETE_SEALED capture.
- One generation attempt and one Judge attempt; actual target submission recorded.
- Read-only report-data reconstruction was repeated successfully; original
  evidence digest validates and database/WAL bytes remain unchanged during reads.
- This particular live case recorded zero tool events/resources/effects. Further
  live cases should deliberately exercise real inventory tools and verify their
  evidence. Native deterministic fixtures already exercise the actual tools.

No assessment was submitted during this status review. Evidence is summarized in
`universal-agent-evidence/project-status-2026-12-09.json`.

## Delivered implementation

- Shared HTTP v2 contract and target runtime for Document and Inventory.
- One gateway with reviewed policy/metadata bindings through admission, worker,
  captured evidence, independent Judge and report publication.
- Configurable LangChain runner; unseen third-agent and zero-tool native fixture
  proofs without agent-specific SecMate application branches.
- UI registration, connection check, policy review, supported selection and
  generic report/evidence rendering.
- `npm run dev` in `apps/web` starts API, frontend and both adapters.
- Historical reports remain readable; prior failed attempts are retained.

## Remaining integration closure

1. Refresh Document's connection check, review its v2 profile and complete a new
   bounded assessment through the current shared-v2 path.
2. Complete bounded live Inventory acceptance covering benign lookup/search/
   category-summary behavior, actual tool evidence and the approved policy
   boundaries. Expand methods/categories only after their scope is reviewed.
3. Improve stale-instance feedback: an adapter restart currently invalidates the
   saved binding safely, but the failed run's generic generation error does not
   explain the required fresh check/profile review clearly enough.
4. Resolve or explicitly disposition the existing management-report five-second
   test timeout and other historical timing observations. The latest frontend
   full run has 614 passes and one report timeout; its isolated rerun and all 31
   readiness-focused checks pass, and the build passes.
5. Close or explicitly disposition the authentic predecessor-archive and Windows
   symlink-privilege skips, reconcile acceptance evidence and obtain human sign-off.
6. Review and commit the implementation when requested. Changes remain
   uncommitted as instructed. Service onboarding is an optional next real-agent
   demonstration, rather than a completed integration.

The earlier full gates passed Inventory 46, Document 191 with one skip, API 945,
worker 5239 with one skip, and frontend 613/build. The later frontend outcome
above is retained separately; it is not represented as an all-green latest run.

See `LOCAL_INVENTORY_AGENT_SECMATE_INTEGRATION_RESULTS.md` for exact commands,
durations, prior failures, evidence paths and historical acceptance limitations.
