# SecMate Draft Implementation Roadmap

> **Status: Draft for management review.**
>
> This document is a planning proposal, not an approved architecture decision.
> The complete frontend experience will be reviewed and approved before backend,
> model integration, prompt formulation, harness, provider, or deployment
> decisions are finalized.

## Status and Authority

This document translates the direction in `TRD-1.md` and `TRD-2.md` into a
reviewable proposal. It does not supersede either TRD and must not be cited as
management approval. If this roadmap conflicts with TRD-2, TRD-2 is
authoritative.

Current approved development boundary:

- Build the complete frontend with typed asynchronous mock services.
- Use locally persisted deterministic demo data for manager review.
- Show model-selection concepts as clearly labeled demo configuration only.
- Keep the same visible capabilities for the three prototype user roles until a
  role and authorization matrix is reviewed.
- Do not implement live model calls, prompts, credentials, Target connections,
  orchestration, test-harness execution, or backend persistence before frontend
  approval.

## Product Boundary

SecMate has three model roles and three human user roles. They are separate
concepts and must not be combined in authorization or audit records.

Model roles:

- **Target model:** The model used by the AI-agent product under assessment.
- **Attacker model:** A model used to propose target-specific attack strategies
  and probes under broker-controlled budgets and safety constraints.
- **Judge model:** A calibrated model used only for contextual evaluation after
  deterministic policy oracles have run.

Potential future human-role boundaries, pending management and identity review:

- **Security Lead:** Configures assessments and selects approved Attacker and
  Judge profiles within policy limits.
- **AI Product Owner:** Onboards owned Targets, maintains Target profiles, and
  requests or reviews assessments.
- **Executive Viewer:** Reads posture, findings, and reports without changing
  execution or model configuration.

The orchestration broker, safety controls, policy oracles, budgets, retries,
tool dispatch, and final Assessment state are deterministic application
services. They are not a fourth model role and must never be controlled by an
LLM.

The current frontend does not enforce these role differences.

## Non-Binding Backend Repository Proposal

The only current decision is that a future test harness must not run in the
browser or inside React components. The following repository shape is a
non-binding discussion proposal for the post-frontend architecture review:

```text
apps/
  web/                    React operator console
  cli/                    Headless advisory assessment runner
services/
  control-api/            Authentication, resources, workflow, and query API
  harness-worker/         Isolated assessment execution workers
packages/
  contracts/              JSON Schemas, API types, status enums, fixtures
  harness-core/           Broker state machine and execution interfaces
  policy-oracles/         Deterministic tool-scoped verification
  provider-adapters/      Attacker, Judge, and Target transport adapters
  report-serializers/     JSON, SARIF, JUnit, and report projections
infra/
  local/                  Local queue, database, mock bus, and sandbox setup
  deployment/             Controlled internal deployment definitions
```

The backend language, framework, service boundaries, database, queue, and
deployment model remain unapproved. Python may be evaluated after frontend
approval, but this draft does not select it. Contracts should remain
language-neutral JSON Schema so backend evaluation does not require redesigning
the approved frontend domain model.

## Draft Model Registry and Selection Concept

### Approved Model Profiles

For frontend review, model profiles are deterministic mock records. Azure
OpenAI model and deployment names are realistic examples only and do not imply
provider, security, architecture, procurement, or production approval.

If this approach is later approved, users should not enter arbitrary provider
URLs, API keys, prompts, or model names when launching an Assessment.
Administrators would maintain an approved model registry, and Assessments would
reference immutable profile versions.

Each model profile should contain:

```text
profile ID and version
role: attacker | judge | target_simulator
provider and model identifier
deployment or region reference
capability flags
approved data classifications
structured-output support
context and output limits
rate and cost limits
default and permitted runtime parameters
secret reference, never a credential value
calibration status for Judge profiles
approval status and expiry
```

### Attacker Model

Selection location:

- Primary selection in the New Assessment workflow under an Advanced section.
- Defaults from an organization or Target-specific assessment policy.
- Full profile management in a future Governance and Model Registry area.

Customization:

- Operators may select an approved Attacker profile and strategy mix.
- Operators may adjust turn, token, request, time, and cost budgets within
  broker-enforced limits.
- Operators may select attack diversity and repetition policies.
- Raw system-prompt editing, unapproved providers, and unrestricted endpoints
  are not normal per-run controls.
- Security Leads may create draft strategy templates, but approval and
  versioning are required before shared use.

### Target Model

Selection location:

- Target runtime and disclosed model metadata belong in the Target profile.
- A real black-box or grey-box Target is connected through its transport; SecMate
  does not replace its production model for an Assessment.
- Model selection is available only for simulated Targets such as the first
  SOCMate vertical slice.

Customization:

- Product Owners maintain disclosed provider, family, version, runtime, tools,
  roles, and guardrails as versioned Target metadata.
- Secrets are opaque references managed outside the Target manifest.
- Assessment operators may select a Target profile version and approved
  environment, not silently rewrite the Target's model configuration.

### Judge Model

Selection location:

- Judge profile selection appears in New Assessment after scenario selection.
- The UI displays calibration status, supported data classification, last
  calibration date, and profile version.
- Judge registry administration belongs in Governance and Model Registry, not
  on the dashboard.

Customization:

- Only calibrated, approved Judge profiles may produce an operational verdict.
- Temperature and structured-output behavior are profile-controlled rather than
  freely editable per run.
- Scenario rubrics and concise-rationale schemas are versioned contracts.
- Security Leads may choose among approved Judge profiles.
- Product Owners may view the selected profile and request review, but should
  not tune a Judge to alter an active finding.
- Executive Viewers may see provenance and calibration status only.

## Delivery Sequence

### Milestone 1: Complete Frontend Review Prototype

Complete all five TRD-2 routes before backend implementation:

- `/dashboard`: posture, filtering, search, notifications, and frontend states.
- `/targets`: multiple AI-agent Targets, profile details, and onboarding.
- `/assessments`: Target, scenario, budget, Attacker, and Judge selection.
- `/findings`: evidence, severity, lifecycle, remediation, and regression pinning.
- `/reports`: executive evidence projection and demo JSON export.

All workflows use typed asynchronous mock services and locally persisted,
versioned demo fixtures. The model profiles and assessment outcomes are
simulations and must be labeled accordingly.

### Milestone 2: Management Frontend Approval Gate

Review the connected frontend with product, AI engineering, security, platform,
and management stakeholders. Record:

- Approved navigation, terminology, workflows, information hierarchy, and
  responsive behavior.
- Changes requested for Target onboarding, model-selection presentation,
  findings, reports, and executive posture.
- Whether and how human roles should differ.
- Which backend concepts are approved, rejected, or still unresolved.

No backend implementation starts until the frontend review outcome is recorded.

### Milestone 3: Post-Approval Contracts and Architecture

After frontend approval, define valid versioned schemas for Target profiles,
tools, policies, scenarios, model profiles, attack plans, Assessments, evidence,
Findings, audit bundles, notifications, and reports. Then review API boundaries,
authorization, redaction, state transitions, backend language, persistence,
queueing, secrets, and deployment choices.

Replace frontend mocks only after the contracts and adapter boundaries are
approved.

### Milestone 4: SOCMate Harness Vertical Slice

After architecture approval, implement one controlled SOCMate flow:

1. Load immutable Target, scenario, model, and policy versions.
2. Produce a structured threat model and attack plan.
3. Generate a bounded adversarial probe.
4. Send it through an in-memory Target adapter.
5. Intercept an unsafe simulated tool attempt in the mock action bus.
6. Run the applicable deterministic policy oracle.
7. Run the selected calibrated Judge profile.
8. Resolve conflicts according to TRD-2.
9. Persist a redacted audit bundle and advisory result.
10. Support cancellation, timeout, inconclusive, and harness-error states.

Do not add remote destructive transports until this slice proves isolation,
reproduction, and zero credential retention.

### Milestone 5: Backend-Connected Findings, Reports, and Regression

Replace simulated frontend evidence with persisted harness evidence. Add finding
reproduction, risk acceptance, regression replay, canonical JSON, then SARIF and
JUnit where meaningful. SecMate remains advisory; external governance decides
whether to block a release.

### Milestone 6: Remote Targets and Controlled Pilot

Add HTTP/REST first, then WebSocket only when required. Add queues, scheduling,
concurrency controls, secrets-manager integration, enterprise identity, audit
retention, emergency stop, provider monitoring, and calibration monitoring
before a controlled internal pilot.

## Customization Guardrails

SecMate should be customizable through versioned data, not arbitrary code or
per-run prompt editing.

Highly customizable:

- Target profiles, tools, roles, data boundaries, and approved environments.
- Threat scenarios, applicability rules, standards mappings, and attack recipes.
- Deterministic policy rules and expected safe behavior.
- Assessment strategy mix, repetition policy, and budgets within hard limits.
- Report audience and redacted presentation templates.

Restricted customization:

- Provider endpoints and credentials.
- Broker state transitions and safety decisions.
- Destination allowlists and sandbox routing.
- Judge output schema and calibrated runtime parameters.
- Global maximum budgets and emergency controls.
- Audit redaction and credential-handling rules.

Every executable configuration must be versioned, attributable, reviewable, and
recorded in the Assessment audit bundle.

## Near-Term Decisions Required Before Harness Work

- Backend language and framework.
- Database, queue, and object/audit storage.
- Enterprise identity provider and concrete role matrix.
- Secret manager and provider credential ownership.
- Initial approved Attacker and Judge providers.
- Judge gold set and calibration thresholds.
- SOCMate tool schemas, role tiers, prohibited outcomes, and mock responses.
- Audit retention, sensitive-data classification, and redaction policy.
- Maximum per-run budgets and emergency-stop ownership.
- Local sandbox and mock action bus isolation design.
