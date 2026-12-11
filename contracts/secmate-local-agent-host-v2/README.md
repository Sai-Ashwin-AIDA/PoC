# Registered-agent host planning v2 — Batch A groundwork

This host contract does not change adapter HTTP v1 or authorize execution.
Strict named DTOs are in `planning.schema.json`. Existing undiscriminated v1
requests, approvals and artifacts retain their meaning.

Owner-local `review-context` imports a separately authored target-wide context
and manifest under ControllerGuard. No automatic v1 conversion is provided.
Policies/criteria describe the target across risks; a selected risk's objective
belongs in a derived execution brief (Batch B), never this reusable context.
Reapprove only for initial onboarding or material context/configuration changes,
not method, risk, coverage or budget changes. Approval is bound to registration
revision, manifest, reviewed configuration and destination policy.

GET `.../local-agent-registrations/{id}/assessment-context` reads approved context.
POST `.../{id}/assessment-plans` validates PlanResolutionRequest and returns
PlanResolution, without checking metadata, decrypting credentials, persisting a
run or calling any provider/target. Relevance and missing risk evidence are
advisory, separate from technical recipe requirements. No synthetic applicability
rules are consulted. All v2 recipes are UNIMPLEMENTED in this batch.

`execution_plan_sha256` is SHA-256 of ASCII canonical JSON for `plan`: sorted
keys, ensure_ascii=true, compact separators, no NaN. No timestamps, adapter
instance IDs, startup acknowledgment, readiness observations, recommendation,
or response-envelope diagnostics are hashed. Catalogue digest covers sorted
neutral method/risk metadata including actual recipe descriptors. Context,
configuration, capability, recipe/library/source and budget-policy versions
are bound. Lists retain order except catalogue entries sorted by ID. Start must
revalidate current readiness and recompute the plan; resolution is not permission.

SINGLE/1 means Standard; ADAPTIVE/2 means Expanded's maximum independent paths.
MULTI is independent of coverage; no turn-mode coercion. The existing ceiling
262144 and active pipeline 450 seconds are unchanged. Token estimates and
recipe minimums are unavailable until implementation; no feasibility guarantee.
External target account usage is not controlled by this host budget.

The v1 bridge uses `vulnerability_profile_id` -> `risk_profile_id` exactly.
No new v1 support is implied, including its truthful unenhanced baseline.

## Executor seam approved for Batch B (not implemented here)

Method executor receives immutable plan/context and derived path brief,
injected target callback, managed generation/framework/Judge role clients,
aggregate budget/deadline controller and evidence sink. It resolves the actual
catalogue builders and records baseline/enhancement/fallback/provider provenance.
It never chooses native tools or synthesizes target history. Generic HTTP/session
lifecycle belongs in the adapter, agent invocation/tools in the target binding.
Audit every multi-turn recipe's continuation/backtracking requirements before
enabling it; plain continuation does not establish branching.

Independent Judge and advisory Critic are separate. Critic/draft creation cannot
deliver inputs. Explicit human Start/Continue revalidates revision, context,
review/evidence binding and remaining aggregate budget. Expanded closes the first
session and waits durably without an active child/lease; no automatic path two.
Optional Critic absence cannot erase a usable path-one verdict. These semantics
are approved but implemented in later batches.

## Replacement B1

The v2-only architecture supersedes the old compatibility requirement in this
groundwork document. Production DTOs are in `host.schema.json`; see
`conformance.md` and audit sections B.1–B.14. No executable workflow is enabled
by either schema. Existing operational stores, routes and installations remain
untouched until separately approved cutover.
