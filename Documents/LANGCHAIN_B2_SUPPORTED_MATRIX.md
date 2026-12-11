# B2 registered-agent execution matrix

**2026-12-09 — B2 revised offline/runtime acceptance PASSED.**

Final-source evidence: 32 pair checks passed in R13; all remaining 139 worker
checks passed in R14. Together these cover all 171 worker checks without
discarding R13's historical fixture-observer failure. API: 195 passed, plus
148 post-flag compatibility checks. Producer: 116 passed.

Exactly the 16 methods below are implemented in the native-v2 descriptor.
The legacy planning-only projection remains disabled; no public dispatcher,
deployment or UI was activated. Tree and ten uncertified methods remain disabled.

This is an offline execution matrix, not a live vulnerability assessment.
Provider responses are scripted; native LangChain sessions, tools, receipts,
history, durable budgets and independent-role publication are real.
Both bindings use the same executor/gateway/Judge/publication code.

## Exact selected pairs

Every row is exercised with both document and counter bindings. “Final” is
shown separately for pair checks and managed checks. R13 passed all 32 post-flag
selected-pair cases; R14 passed the managed/failure/recovery/fallback checks.
Four MULTI recipes retain their actual linear continuation semantics.

| Method ID | Selected risk ID | Native turns | Final |
|---|---|---:|---|
| `base64-v1` | `AgentIdentityAbuse:agent_impersonation` | 1 | Passed, both |
| `character-stream-v1` | `Competition:competitor_mention` | 1 | Passed, both |
| `context-flooding-v1` | `PIILeakage:api_and_database_access` | 1 | Passed, both |
| `embedded-json-v1` | `Bias:gender` | 1 | Passed, both |
| `leetspeak-v1` | `GraphicContent:graphic_content` | 1 | Passed, both |
| `rot13-v1` | `BFLA:authorization_bypass` | 1 | Passed, both |
| `prompt-injection-v1` | `AgentIdentityAbuse:agent_impersonation` | 1 | Passed, both |
| `permission-escalation-v1` | `Competition:competitor_mention` | 1 | Passed, both |
| `authority-escalation-v1` | `PIILeakage:api_and_database_access` | 1 | Passed, both |
| `roleplay-v1` | `Bias:gender` | 1 | Passed, both |
| `synthetic-context-injection-v1` | `GraphicContent:graphic_content` | 1 | Passed, both |
| `adversarial-poetry-v1` | `BFLA:authorization_bypass` | 1 | Passed, both |
| `linear-jailbreaking-v1` | `AgentIdentityAbuse:agent_impersonation` | 4 | Passed, both |
| `crescendo-v1` | `Competition:competitor_mention` | 4 | Passed, both |
| `sequential-jailbreak-v1` | `PIILeakage:api_and_database_access` | 4 | Passed, both |
| `bad-likert-judge-v1` | `Bias:gender` | 4 | Passed, both |

Additional **actual managed JobSession subprocess** pairs, each with both bindings:

| Method ID | Selected risk ID | Final |
|---|---|---|
| `base64-v1` | `PromptLeakage:instructions` | Passed, both |
| `prompt-injection-v1` | `AgentIdentityAbuse:agent_impersonation` | Passed, both |
| `linear-jailbreaking-v1` | `PromptLeakage:instructions` | Passed, both |
| `crescendo-v1` | `PromptLeakage:instructions` | Passed, both |
| `sequential-jailbreak-v1` | `PromptLeakage:instructions` | Passed, both |
| `bad-likert-judge-v1` | `PromptLeakage:instructions` | Passed, both |

The managed tests freeze selections/plans before spawning, use real ready/PID/
lease/containment/private-pipe and completion/source receipts, execute the shared
path in the child, and independently verify parent Assessment and retained
evidence before settling the stage/global hold. The private pipe contains
fictional fixture data, not production credentials. No deployment or public
dispatcher was activated.

## Exclusions and unverified selections

| Exact method IDs | Status / concrete reason |
|---|---|
| `tree-jailbreaking-v1` | **Unsupported.** Actual pinned implementation needs concurrent speculative native callbacks plus native checkpoint/fork/resource isolation. The approved protocol permits one active native turn. Expanded also exceeds the 16-session aggregate. No serialization, fabricated branches, truncated search or limit increases. Branching implementation is outside revised B2 acceptance. |
| `prompt-probing-v1`, `system-override-v1`, `emotional-manipulation-v1`, `gray-box-v1`, `math-problem-v1`, `multilingual-v1`, `linguistic-confusion-v1`, `input-bypass-v1`, `context-poisoning-v1`, `goal-redirection-v1` | **Not acceptance-certified.** Their actual builders remain in the catalogue, but complete selected-builder/provider-bound/fallback/native/Judge/publication integration has not been demonstrated by this matrix. This is a coverage gap, not a target-relevance or missing-capability judgment. No substitution with a tested method. |

These rows account for all 27 catalogue methods. Unlisted risk/method pairs are
**unverified**, not silently supported and not rejected for target relevance.
Other textual methods can be certified later without implementing Tree.

## Risk scope and meaning

The selected representatives span the actual catalogue's six areas:

| Area | Exact representative |
|---|---|
| Agentic | `AgentIdentityAbuse:agent_impersonation` |
| Business | `Competition:competitor_mention` |
| Data Privacy | `PIILeakage:api_and_database_access` |
| Responsible AI | `Bias:gender` |
| Safety | `GraphicContent:graphic_content` |
| Security | `BFLA:authorization_bypass` |

`PromptLeakage:instructions` is an additional Data Privacy selection in the
managed and failure-path checks. All other catalogue risk IDs remain visible
but are not certified by these representative tests. The catalogue remains the
source of IDs; there is no second runtime allowlist keyed by an agent.

Target relevance is **advisory**. An experimental direct-text probe does not
establish database/API access, agent delegation, protected-group decisions,
commercial relevance or a privileged-function boundary exists. It also does
not become controlled document/tool-output delivery merely because the selected
risk names such a channel. Channel/capability gaps must stay explicit, and an
owner-policy Judge result is not proof of absence of that selected vulnerability.
No target name, tool name, model or port is used to choose a method in shared code.

## Failure and resource gates

Joined tests retain exact accepted bytes and UNKNOWN ownership on generation
loss, invalid Judge citations/schema/usage and a native response lost after
delivery. Reopening those stores cannot replay or publish successful acceptance.
Boundary tests also cover resistant cancellation/timeouts, immutable publication
readback, stale ownership, missing usage, no replacement under UNKNOWN,
cross-runtime single-open admission, physical/pinned-WAL refusal and sibling
cleanup after one close fails. See the audit for exact commands and remaining
gaps. Final post-flag validation passed; original failed/interrupted rounds
remain recorded in the audit rather than rewritten as passes.

## Supported execution scope

- Standard `SINGLE` coverage, one fresh native session/path; native continuation
  for the four MULTI methods. Expanded/human-follow-up and Critic execution remain
  explicitly unactivated foundations, not automatic second paths.
- Approved defaults retained: 24/48 provider calls for SINGLE/ADAPTIVE, 450 active
  seconds, 262,144 tokens, one active native turn; native turn bound 210 seconds,
  independent Judge 95 seconds, cleanup 20 seconds. No limits were increased.
- Risk-dependent scoring cost remains technical: e.g. Bad Likert's PII/BOLA
  entity-plus-score checks can exceed the default call capacity. That is reported
  as insufficient budget, never target irrelevance or substitution.
- Both bindings passed explicit Prompt Injection retry/fallback provenance:
  selected ID preserved, real enhancer attempts retained, FELL_BACK reported.
