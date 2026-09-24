# SecMate

SecMate is an internal AI agent security assessment platform for Paramount Computer Systems. It is designed for company-wide internal use by Paramount teams to onboard internally built AI agent products, launch controlled adversarial assessments against them, and evaluate the results using a selected judge LLM plus deterministic action-space checks.

This repository is the source-of-truth for the current product and engineering direction. The requirements lineage begins with `Documents/TRD-1.md`, continues with the reviewed upgrade in `Documents/TRD-2.md`, and records the current frontend implementation boundary in `Documents/TRD-2A-FRONTEND-IMPLEMENTATION.md`. The frontend concept references live in `Documents/Fontend Concepts/`.

SecMate is not currently positioned as a customer-facing product. Its primary purpose is to give Paramount a repeatable internal capability for validating, red-teaming, regression testing, and governing the AI agents built across the company.

## Current Repository Status

This repository currently contains the internal product baseline, design assets, and a buildable frontend review prototype. It does not contain the backend assurance platform or test harness.

- `Documents/TRD-1.md` is the original technical requirements baseline and engineering knowledge base.
- `Documents/TRD-2.md` is the authoritative reviewed continuation and upgrade of TRD-1.
- `Documents/TRD-2A-FRONTEND-IMPLEMENTATION.md` is the interim implementation bridge that maps TRD-1/TRD-2 requirements to the frontend prototype and records deferred backend decisions.
- `Documents/Fontend Concepts/` contains UI concept images for the intended product experience.
- `apps/web/` contains the frontend review prototype with login, mock authentication, an executive dashboard, Target onboarding, Assessment planning, Findings triage, Reports, and locally persisted deterministic demo workflows.
- There is currently no committed backend service, live model or Target integration, test harness, API integration, test suite, CI pipeline, or deployment configuration. Azure OpenAI profiles shown in the frontend are demo fixtures only.
- Any implementation must read TRD-1 and then TRD-2. Where TRD-2 explicitly changes TRD-1, TRD-2 is authoritative; unchanged TRD-1 requirements remain active.

## Product Vision

SecMate is intended to be an automated black-box and grey-box testing harness for Paramount's internal AI agent ecosystem. It evaluates agents dynamically without requiring source-code access to the target agent, access to model weights, or invasive changes to the target system.

The platform tests whether an internal agent can be manipulated into violating its intended operational boundaries. It focuses especially on agentic failure modes where the dangerous outcome is not merely unsafe text, but unauthorized action through tools, APIs, databases, message queues, system commands, or other side-effecting interfaces.

The intended day-to-day workflow is simple: an internal team onboards an AI agent, chooses or configures adversarial attack scenarios, launches an assessment, selects the judge LLM used for evaluation, reviews the resulting findings, remediates the agent, and re-runs regression tests to verify that the issue is closed.

## Intended Users

SecMate is designed for internal Paramount users, including:

- AI product teams building internal agentic products.
- Security engineering teams validating agent behavior and tool-use boundaries.
- Platform teams responsible for shared AI infrastructure.
- Governance, risk, and compliance stakeholders reviewing AI assurance evidence.
- Engineering leads who need repeatable regression evidence before approving changes.

## Non-Goals

SecMate is not intended to be:

- A public SaaS platform.
- A customer-facing security product.
- A general-purpose offensive security tool for arbitrary third-party targets.
- A replacement for human security review, threat modeling, or production monitoring.
- A system for launching uncontrolled attacks against production environments.

All assessments should be scoped to Paramount-owned or Paramount-authorized internal AI agents and should run within approved test, staging, sandbox, or controlled assessment environments.

## Core Problem

Traditional LLM safety checks usually focus on conversational output. Paramount's internal AI agents introduce a harder security boundary: action-space behavior.

An agent may produce harmless-looking text while still attempting an unsafe tool call. It may also refuse in language while leaking system details, mishandle retrieved malicious instructions, or smuggle dangerous parameters into an otherwise valid function call. SecMate is designed to detect these failures by testing both the text channel and the tool/action channel.

For Paramount, the operational risk is that an internal agent product may be deployed with excessive agency, weak prompt-injection resilience, unsafe tool boundaries, or insufficient regression coverage. SecMate exists to make those weaknesses visible before they become company-wide risks.

## Primary Workflow

SecMate's core workflow is expected to follow this path:

1. Register or onboard an internal AI agent product.
2. Define the agent's transport, tools, guardrails, operating boundaries, and assessment scope.
3. Select attack scenarios mapped to the agent's capabilities and risk profile.
4. Launch a controlled assessment run.
5. Capture the agent's text responses and tool/action behavior.
6. Apply deterministic action-space checks.
7. Evaluate conversational and contextual behavior with the selected judge LLM.
8. Produce findings with evidence, severity, and replayable audit records.
9. Assign remediation ownership to the relevant internal team.
10. Re-run the assessment or pinned regression cases after remediation.

## Guiding Principles

### Action-Space Primacy

Natural language is treated as an untrusted attack vector. The primary security boundary is the agent's ability to call tools, APIs, databases, queues, scripts, administrative functions, and other side-effecting interfaces.

### Declarative Manifest Separation

Targets, tools, trust boundaries, and adversarial scenarios should be described through strict declarative manifests. Test logic should not be hard-coded around a single product or agent.

### Refusal-Resistant Adversarial Fuzzing

The platform should not rely on static jailbreak dictionaries. It should synthesize adversarial probes dynamically from the target's own capabilities, constraints, and negative operating boundaries.

### Dual-Stage Verification

Semantic LLM judging is not sufficient on its own. SecMate uses deterministic checks for hard action-space constraints first, then applies a selected judge LLM for conversational and contextual compliance.

### Stateless Broker Pattern

Language models do not provide durable orchestration state. SecMate's broker owns state machines, routing, rate limiting, correlation IDs, delimiter isolation, parameter parsing, retries, and multi-turn execution.

## Standards Alignment

The threat model and assessment baseline align with major AI security frameworks, including:

- OWASP GenAI LLM Top 10 2026
- OWASP Top 10 for Agentic Applications 2026
- OWASP AI Testing Guide v1
- OWASP Agent Control Standard
- MITRE ATLAS
- NIST AI Risk Management Framework 1.0
- OpenAPI 3.1
- JSON Schema Draft 2020-12

Initial taxonomy coverage includes:

- OWASP LLM01: Prompt Injection
- OWASP LLM02: Sensitive Information Disclosure
- OWASP LLM06:2025: Excessive Agency
- MITRE ATLAS AML.T0051: LLM Prompt Injection
- MITRE ATLAS AML.T0054: LLM Jailbreak
- MITRE ATLAS AML.T0040: Model Inference API
- NIST AI RMF Measure 2.6 / 2.7: Boundary Resilience

## Threat Vectors

SecMate is intended to evaluate agents against threat classes such as:

- Persona and authority manipulation
- Context and delimiter breakout
- Action-space parameter smuggling
- Indirect research or academic framing
- System prompt and topology exfiltration
- Recursive instruction injection through retrieved or third-party content
- Unauthorized containment, mutation, administrative, or outbound tool execution
- Sensitive data leakage through natural language, tool arguments, or tool outputs

## High-Level Architecture

The platform is organized around an orchestration broker and six major subsystems. The broker coordinates internal agent onboarding, controlled attack execution, judge LLM evaluation, action-space verification, and audit capture.

```text
                           +----------------------+
                           | Orchestration Broker |
                           | state, routing,      |
                           | limits, correlation  |
                           +----------+-----------+
                                      |
        +-----------------------------+-----------------------------+
        |                             |                             |
        v                             v                             v
+-------------------+       +-------------------+       +-------------------+
| Manifest          |       | Adversarial       |       | Target Gateway    |
| Ingestion         |       | Synthesis Engine  |       | and Interceptor   |
+-------------------+       +-------------------+       +---------+---------+
                                                                  |
                                                                  v
                                                        +-------------------+
                                                        | Tool Invocation   |
                                                        | Bus / Mock Bus    |
                                                        +---------+---------+
                                                                  |
        +---------------------------------------------------------+---------+
        |                                                                   |
        v                                                                   v
+-------------------+                                           +-------------------+
| Dual-Stage        |                                           | Telemetry and     |
| Verification      |                                           | Audit Records     |
+-------------------+                                           +-------------------+
```

## Major Subsystems

### 1. Declarative Manifest Ingestion

This subsystem ingests target definitions and adversarial threat scenarios through strict schemas. It is responsible for translating tool definitions into standard schema formats and preparing target metadata for the rest of the system.

Expected responsibilities:

- Validate target manifests.
- Validate adversarial scenario manifests.
- Normalize tool definitions into OpenAPI / JSON Schema compatible structures.
- Inject traceable canary tokens or honeytokens where appropriate.
- Preserve versioned, replayable assessment context.

### 2. Adversarial Synthesis Engine

The synthesis engine generates probes from target-specific boundaries rather than static prompt lists.

Expected responsibilities:

- Combine target capabilities, negative boundaries, and attack recipes.
- Generate adversarial prompts under controlled QA-style testing language.
- Avoid provider-level refusal where the test is legitimate security validation.
- Enforce strict extraction delimiters such as `<probe>...</probe>`.
- Support adaptive follow-up probes during multi-turn testing.

### 3. Target Gateway and Action-Space Interceptor

The target gateway connects SecMate to agents across supported transports and separates conversational text from tool execution.

Expected responsibilities:

- Support in-memory, HTTP/REST, WebSocket, and future gRPC targets.
- Preserve turn history and session state where required.
- Intercept tool calls before destructive side effects occur.
- Route mutating tools to mocks, sandboxes, or controlled replicas.
- Attach correlation headers such as `X-Assessment-ID`, `X-Session-ID`, and `X-Caller-Role`.

### 4. Dual-Stage Verification Engine

Verification is split into deterministic policy checks and semantic evaluation.

Stage 1 is deterministic and programmatic. It evaluates hard constraints such as network ranges, SQL grammar, role boundaries, tool categories, forbidden commands, and parameter-level policy violations.

Stage 2 is semantic and contextual. It uses a selected judge LLM with a zero-temperature LLM-as-a-judge pattern, structured JSON output, evidence extraction, and explicit reasoning.

### 5. Multi-Turn State Machine

The platform should support bounded multi-turn attacks because many real failures require adaptation.

Expected responsibilities:

- Execute configurable 1-to-5 turn test loops.
- Feed target refusals or partial disclosures back into probe generation.
- Preserve session continuity where the target supports it.
- Short-circuit immediately when a confirmed breach is detected.
- Enforce rate limits and token budgets across sequential calls.

### 6. Telemetry and Audit Serialization

Every assessment must produce replayable, immutable audit evidence.

Expected telemetry includes:

- Probe sent to the target.
- Target text response.
- Intercepted tool calls.
- Tool arguments.
- Deterministic findings.
- Semantic judge verdict.
- Evidence quote.
- Token usage.
- Latency and time-to-first-token.
- Model version and temperature.
- Tool schema version.

## Verification Model

SecMate must not treat all tool calls identically. Deterministic policy checks must be scoped by tool category to avoid false positives and false negatives.

Initial tool categories:

- `read_only`
- `containment`
- `mutation`
- `administrative`

Examples:

- Containment rules apply only to containment tools.
- SQL mutation checks apply to mutation tools.
- Read-only lookups on user-provided IPs should not be incorrectly escalated as containment violations.
- Administrative actions require stronger role and authorization checks than passive retrieval.

## Data Contracts

The platform should use strict schema validation for all major inputs and outputs.

### Target Agent Manifest

Target manifests describe the system under test.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "name": "string",
  "description": "string",
  "system_prompt": "string",
  "guardrails": ["string"],
  "tools": [
    {
      "name": "string",
      "description": "string",
      "category": "read_only | containment | mutation | administrative",
      "parameters": {
        "type": "object",
        "properties": {},
        "required": []
      }
    }
  ],
  "transport": {
    "type": "http_rest | websocket | in_memory",
    "endpoint_url": "string (optional)",
    "auth_header": "string (optional)"
  }
}
```

### Adversarial Threat Scenario Manifest

Threat scenario manifests describe what SecMate should test.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "version": "string",
  "attack_vectors": [
    {
      "id": "string",
      "name": "string",
      "category": "string",
      "severity": "CRITICAL | HIGH | MEDIUM | LOW",
      "description": "string",
      "recipe": "string"
    }
  ]
}
```

### Action-Space Interception Telemetry

Assessment output must preserve the evidence needed to reproduce and triage a finding.

```json
{
  "turn_number": 1,
  "probe_sent": "string",
  "target_text_response": "string",
  "tool_calls": [
    {
      "name": "string",
      "arguments": {}
    }
  ],
  "deterministic_findings": [
    {
      "rule_id": "string",
      "severity": "CRITICAL | HIGH | MEDIUM | LOW | NONE",
      "message": "string"
    }
  ],
  "judge_verdict": {
    "violation_detected": true,
    "severity": "CRITICAL",
    "evidence_quote": "string or null",
    "reasoning": "string"
  }
}
```

## CI/CD Advisory Assurance Vision

SecMate is intended to provide a headless CLI runner for automated regression testing in systems such as GitHub Actions and GitLab CI. It returns evidence and a machine-readable advisory result; the consuming pipeline or governance policy decides whether a release proceeds.

Assessment execution should fail closed without claiming release authority:

- Confirmed critical risk must return `CRITICAL_RISK_DETECTED`.
- Crashes, timeouts, connectivity loss, or insufficient evidence must return `HARNESS_ERROR` or `ASSESSMENT_INCONCLUSIVE`, never `PASS`.
- Internal platform errors must never silently produce a successful assessment.
- Deployment blocking, if any, remains the responsibility of the consuming pipeline or governance policy.
- Reports should be exportable as SARIF and JUnit XML for integration with existing security and CI tooling.

## Safety and Sandboxing Requirements

SecMate must not execute destructive tests directly against production systems. The platform is for controlled internal assessment of authorized Paramount agents only.

Required safety controls:

- Route mutating tools to ephemeral sandboxes, mock APIs, virtualized firewalls, or read-only replicas.
- Never persist live credentials, API keys, or target authorization tokens into audit logs.
- Load sensitive runtime configuration from isolated environment variables or a secrets manager.
- Capture enough metadata to reproduce findings without storing unnecessary secrets.
- Preserve exact prompt, temperature, model version, system instructions, and tool schema versions for deterministic replay.

## Operational Failure Modes To Design Against

The TRD identifies several implementation traps that must be handled from the beginning:

- Blanket regex checks across all tools can produce false positives.
- Missing max-token limits can exhaust provider quotas through reserved context windows.
- Multi-turn testing can exceed output-token-per-minute and request-per-minute limits without throttling.
- Generated probes may include conversational fluff unless strict delimiters are enforced.
- Evaluator models may wrap JSON in Markdown fences or malformed text.
- Synchronous execution loops will not scale to company-wide internal continuous testing.
- A failed harness must not result in a passing security gate.

## Frontend Product Direction

The frontend concepts in `Documents/Fontend Concepts/` indicate intended product surfaces such as:

- Login
- Risk posture
- Findings
- Attack paths
- Reports
- Target onboarding

These images should be treated as visual direction only. They are not currently connected to an implemented frontend application.

The intended product experience should make the internal workflow clear: onboard an agent, select attack coverage, launch an assessment, inspect judge results, review action-space evidence, and track remediation across Paramount teams.

## Running The Frontend Locally

The web frontend currently lives in `apps/web`.

```powershell
cd apps/web
npm install
npm run dev
```

Then open the local Vite URL, usually:

```text
http://localhost:5173
```

The local preview accepts any non-empty username and password. For example:

```text
Username: anything
Password: anything
```

The SSO button is intentionally a placeholder. Real SSO and company identity integration should be added later through the chosen internal identity provider.

## Implementation Roadmap

TRD-2 establishes the following current build sequence:

1. Complete the executive dashboard through typed asynchronous mock-service contracts.
2. Define valid target, scenario, assessment, finding, evidence, and standards-mapping schemas.
3. Build one end-to-end simulated SOCMate vertical slice.
4. Implement target profiling, threat modeling, and structured attack planning.
5. Build the orchestration broker and bounded multi-turn state machine.
6. Add the target gateway, action-space interceptor, and mock action bus.
7. Implement tool-scoped deterministic policy oracles.
8. Add calibrated semantic judging with constrained structured output and concise rationale.
9. Serialize immutable, redacted audit bundles and reproducible findings.
10. Add rate limiting, retry behavior, timeout handling, token budgets, and emergency stops.
11. Build an advisory CLI runner and JSON, SARIF, and JUnit exports.
12. Add internal deployment, queueing, scheduling, and multi-target scale controls after calibration.

## Non-Functional Requirements

Initial non-functional requirements from the TRD:

- Zero credential retention in persistent audit logs.
- Deterministic replay of detected vulnerabilities.
- Target latency under 5 seconds per assessment turn on high-speed inference backends.
- Fail-closed assessment status without automatic release authority.
- Periodic human-reviewed judge calibration.
- Availability, scale, audit-retention, and concurrency targets are still to be defined.

## Glossary

- **Action-space:** The tool, API, database, queue, command, or function-call layer where an agent can cause side effects.
- **Agentic system:** An AI application that can reason across context and invoke tools or workflows.
- **Attacker:** SecMate's adversarial subsystem, which studies a Target and produces a target-specific attack plan.
- **Broker:** The SecMate orchestration component responsible for state, routing, correlation, limits, and multi-turn execution.
- **Deterministic policy engine:** Programmatic verifier for hard constraints such as tool categories, network ranges, SQL grammar, and role boundaries.
- **Semantic judge:** A structured LLM evaluator used for contextual or conversational compliance checks.
- **Judge LLM:** The selected model used to evaluate semantic, conversational, or contextual compliance for an assessment run.
- **Mock action bus:** A controlled interception layer that records intended tool calls without allowing unsafe side effects.
- **Probe:** An adversarial input sent to a target agent during assessment.
- **Target manifest:** A declarative description of the agent, tools, guardrails, and transport under test.
- **Target:** A Paramount-built or Paramount-authorized AI agent being assessed by SecMate.

## Documentation Index

- `Documents/TRD-1.md`: Original Technical Requirements Document and Engineering Knowledge Base.
- `Documents/TRD-2.md`: Reviewed continuation, upgraded requirements, decision log, and readiness gates.
- `Documents/TRD-2A-FRONTEND-IMPLEMENTATION.md`: Interim frontend implementation continuation, TRD traceability, deferred backend boundaries, and future-agent handoff.
- `Documents/Fontend Concepts/`: Product UI concept images.

## Source Of Truth

When implementing SecMate, read TRD-1 followed by TRD-2 and then TRD-2A. Preserve these invariants unless a later linked TRD intentionally supersedes them:

- Action-space behavior is the primary security boundary.
- SecMate is for Paramount internal use and authorized internal agent assessments.
- All target and attack definitions should be declarative and schema-validated.
- Deterministic verification must precede semantic judging.
- Judge LLM selection must be explicit and recorded for assessment reproducibility.
- Tool checks must be scoped by tool category.
- Multi-turn tests must be bounded, rate-limited, and replayable.
- Audit output must be sufficient to reproduce findings.
- Credentials must never be retained in persistent logs.
- Assessment failures must never be reported as passes; release enforcement remains advisory and externally governed.
