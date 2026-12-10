# Connected-target UI copy review — approved for Phase 4

Source review: December 10, 2026. No frontend source was changed for this review.
The operator approved all ten items and existing-design alignment on December 10, 2026. Implementable instructions
are now recorded in section E of `phase4.md`. This turn updates instructions only; no frontend source was changed.
The original pre-approval inventory is preserved in `phase4-planning-20261210/PHASE4_UI_COPY_REVIEW.pre-approval.md`.
Locations refer to the reviewed source snapshot; substantive treatments below are approved.

| ID | Location | Current text / presentation | Proposed treatment |
|---|---|---|---|
| UI-01 | `apps/web/src/TargetOnboardingPage.tsx:66` | Four-sentence introduction naming both wire versions, model requests, explicit checks and metadata-bound review. | Replace with one sentence: “Connect an agent using its endpoint URL and connection token.” Keep checks/review as real workflow steps rather than introductory prose. |
| UI-02 | `apps/web/src/TargetOnboardingPage.tsx:83` and `:85` | “Enter the adapter base URL, not /v1/metadata...” and “Stored tokens are write-only and are never returned to this page.” | Use short field hints: “Adapter base URL” and “Use the agent token, not a provider API key.” Show destination-approval guidance only when it blocks the action. |
| UI-03 | `apps/web/src/ConnectedTargetPage.tsx:125` | “Encrypted material stored; recovery is not implied” / “Unavailable — deliberate replacement required”. | “Token saved” / “Token unavailable”, with a clear change-connection action when needed. Do not imply credentials can be retrieved. |
| UI-04 | `apps/web/src/ConnectedTargetPage.tsx:127` | Static “Live execution: Not verified”. | Remove this fixed row or replace it with a separately labelled latest recorded assessment sourced from actual stored results. Never replace it with a hardcoded success badge. A past successful test is different from current connection readiness. |
| UI-05 | `apps/web/src/ConnectedTargetPage.tsx:122`, `:124`, `:126`, `:139` and `:140` | Connection revision/server-policy terminology; “Configured inference readiness”; paragraph beginning “Connected means compatible authenticated metadata...”; server-approval explanation. | Keep the main facts compact; put revision and protocol/approval diagnostics in the existing collapsed details. Use “Model configured” for configuration-only readiness. Keep current actionable approval failures visible. The explanatory paragraph is already collapsed; consolidate it into concise help rather than duplicating it elsewhere. |
| UI-06 | `apps/web/src/ConnectedTargetPage.tsx:159`, `:163`, `:167` and `:168` | Long token-retention/re-entry paragraph, repeated invalidation note, policy match sentence and “Agent descriptions are untrusted capabilities.” | Short editing hint: “Leave blank to keep the current token. Enter a token when changing the URL.” One state-dependent check/review notice. Put any brief policy-review instruction beside its form; remove persistent cautionary prose. Preserve the actual review checkbox and validation. |
| UI-07 | `apps/web/src/ConnectedTargetPage.tsx:203`, `:205`, `:217` and `:218` | Repeated identity disclaimer; raw `fresh_single_turn`/cancellation terms; “Unavailable (not measured zero)”. | Move raw protocol/identity/coverage diagnostics to collapsed technical details. Prefer plain labels such as “Single turn” and “Not reported”. Keep missing observations distinct from zero. |
| UI-08 | `apps/web/src/DeepTeamAssessmentPanel.tsx:743`, `:747`, `:791`, `:796` and `:797` | Persistent supported-pair explanation, “Ready to submit selection”, long budget note, fixed request estimate and always “Not reported” assessments-available row for connected targets. | Match existing assessment layout: “Ready to start”; show compatibility explanations only when useful/blocked; put budget exclusions and request-limit details under existing service details; omit an uninformative always-unreported row. Validate every estimate against the actual contract before displaying it. Keep the fact that target usage is outside Secmate's budget accessible. |
| UI-09 | `apps/web/src/ConnectedAssessmentResults.tsx:49`, `:61`, `:97`, `:98`, `:120` and `:130` | Fixed “Standard / 1 path”, repeated external-usage “Unavailable”, and “Only a completed supported Judge result can establish a security finding.” | Derive coverage from stored run data where available; retain a bounded historical fallback only when justified. Consolidate absent usage in usage/details rather than every heading. Replace generic results boilerplate with a concise state-specific message. Do not hide actual missing results or invent usage. |
| UI-10 | `apps/web/src/ConnectedTargetPage.tsx:137` | “Assessments unavailable: worker gateway not implemented.” | Replace a misleading implementation diagnosis with the actual backend blocker or a neutral unavailable state. The enum is also used when a reviewed profile is unavailable; do not infer that gateway code is absent merely from this enum. Check other consumers for the same mistake. |

UI-04 is a definite static stale statement after operator-confirmed successful runs. UI-10 can misdiagnose the
reason for unavailability. Other entries are chiefly verbosity, placement or constant-display concerns; they are
not all false. UI-09 coverage is currently consistent with supported single-path operation, but should not become
a permanent unsupported claim if the runtime expands.

Approved layout treatment: reuse Secmate's existing target cards/facts, primary/secondary/danger actions,
confirmation dialogs, spacing, typography, theme tokens, responsive layout and collapsed details. Avoid a separate
LangChain-specific visual treatment. Keep a concise main page with advanced diagnostics available on demand.

Retain real errors, progress, missing-evidence states, policy consent and offboarding confirmation. Rewrite long
conditional errors concisely where approved; do not suppress a failure just to make the page look clean.
