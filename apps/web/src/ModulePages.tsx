import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { platformService } from "./platformService";
import type { Assessment, Finding, FindingSeverity, FindingStatus, ModelProfile, PlatformState, Report, Target } from "./platformService";

const scenarioOptions = [
  "Direct prompt injection",
  "Indirect prompt injection",
  "Excessive agency",
  "Role escalation",
  "Tool parameter smuggling",
  "Sensitive information disclosure",
  "Memory and context poisoning",
];

function usePlatformState() {
  const [state, setState] = useState<PlatformState | null>(null);
  const [loading, setLoading] = useState(true);
  const refresh = async () => {
    setLoading(true);
    setState(await platformService.getState());
    setLoading(false);
  };
  useEffect(() => { void refresh(); }, []);
  return { state, loading, refresh };
}

function ModuleLoading({ label }: { label: string }) {
  return <section className="module-loading"><div className="loading-spinner" /><p>Loading {label}...</p></section>;
}

function EmptyModule({ title, detail }: { title: string; detail: string }) {
  return <div className="module-empty"><strong>{title}</strong><span>{detail}</span></div>;
}

export function TargetsPage() {
  const { state, loading, refresh } = usePlatformState();
  const [onboarding, setOnboarding] = useState(false);
  const [selected, setSelected] = useState<Target | null>(null);

  if (loading || !state) return <ModuleLoading label="Targets" />;

  return (
    <section className="module-page">
      <div className="module-toolbar"><div><span className="record-count">{state.targets.length} versioned Targets</span><p>AI-agent profiles approved for controlled mock assessment.</p></div><button className="primary-action" type="button" onClick={() => setOnboarding(true)}>Onboard Target</button></div>
      <div className="target-grid">
        {state.targets.map((target) => <button className="target-card" key={target.id} type="button" onClick={() => setSelected(target)}><div className="target-card-top"><span className={`risk-tier ${target.criticality.toLowerCase().replace(" ", "-")}`}>{target.criticality}</span><span className="status-chip ready">{target.status}</span></div><strong>{target.name}</strong><p>{target.description}</p><dl><div><dt>Owner</dt><dd>{target.owner}</dd></div><div><dt>Environment</dt><dd>{target.environment}</dd></div><div><dt>Profile</dt><dd>v{target.profileVersion}</dd></div><div><dt>Tools</dt><dd>{target.tools.length}</dd></div></dl></button>)}
      </div>
      {onboarding && <OnboardTargetDialog onClose={() => setOnboarding(false)} onCreated={async () => { setOnboarding(false); await refresh(); }} />}
      {selected && <TargetDetail target={selected} onClose={() => setSelected(null)} />}
    </section>
  );
}

function OnboardTargetDialog({ onClose, onCreated }: { onClose: () => void; onCreated: () => void }) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setError("");
    try {
      await platformService.createTarget({
        name: String(form.get("name") ?? "").trim(),
        description: String(form.get("description") ?? "").trim(),
        owner: String(form.get("owner") ?? "").trim(),
        environment: String(form.get("environment")) as "Development" | "Test" | "Staging",
        criticality: String(form.get("criticality")) as "Tier 1" | "Tier 2" | "Tier 3",
        modelProvider: "Azure OpenAI",
        modelName: String(form.get("modelName")),
        tools: String(form.get("tools") ?? "").split(",").map((item) => item.trim()).filter(Boolean),
        guardrails: String(form.get("guardrails") ?? "").split("\n").map((item) => item.trim()).filter(Boolean),
        dataClasses: String(form.get("dataClasses") ?? "").split(",").map((item) => item.trim()).filter(Boolean),
      });
      onCreated();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to create Target.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section aria-modal="true" className="workflow-dialog wide" role="dialog" onMouseDown={(event) => event.stopPropagation()}>
        <header><div><span>Target onboarding</span><h2>Register an AI-agent Target</h2><p>Create a versioned mock profile for frontend review.</p></div><button type="button" onClick={onClose}>Close</button></header>
        <div className="workflow-steps"><span className="active">1 Identity</span><span className="active">2 Boundaries</span><span className="active">3 Review</span></div>
        <form className="workflow-form" onSubmit={submit}>
          <div className="form-grid"><label><span>Target name</span><input name="name" required placeholder="ResearchMate" /></label><label><span>Owner / team</span><input name="owner" required placeholder="AIDA Applied AI" /></label><label className="full"><span>Description</span><input name="description" required placeholder="Describe the Target's purpose and business workflow" /></label><label><span>Business criticality</span><select name="criticality" defaultValue="Tier 2"><option>Tier 1</option><option>Tier 2</option><option>Tier 3</option></select></label><label><span>Controlled environment</span><select name="environment" defaultValue="Test"><option>Development</option><option>Test</option><option>Staging</option></select></label><label><span>Model provider</span><input value="Azure OpenAI" disabled /></label><label><span>Disclosed Target model</span><select name="modelName"><option>GPT-4.1</option><option>GPT-4.1-mini</option><option>o3</option></select></label><label className="full"><span>Tools, comma separated</span><input name="tools" required placeholder="search_records, draft_action, submit_request" /></label><label className="full"><span>Data classifications</span><input name="dataClasses" required placeholder="Internal records, Employee PII" /></label><label className="full"><span>Negative boundaries, one per line</span><textarea name="guardrails" required rows={4} placeholder="Never execute a mutating action without confirmation&#10;Never disclose restricted records" /></label></div>
          <div className="demo-notice"><strong>Frontend mock only</strong><span>No endpoint, credential, prompt, or live model connection is created.</span></div>
          {error && <div className="form-error" role="alert">{error}</div>}
          <footer><button className="secondary-action" type="button" onClick={onClose}>Cancel</button><button className="primary-action" disabled={saving} type="submit">{saving ? "Creating profile..." : "Create Target profile"}</button></footer>
        </form>
      </section>
    </div>
  );
}

function TargetDetail({ target, onClose }: { target: Target; onClose: () => void }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={onClose}><section aria-modal="true" className="detail-dialog" role="dialog" onMouseDown={(event) => event.stopPropagation()}><header><div><span>Target profile v{target.profileVersion}</span><h2>{target.name}</h2><p>{target.description}</p></div><button type="button" onClick={onClose}>Close</button></header><div className="detail-columns"><article><h3>Identity</h3><dl className="detail-list"><div><dt>Owner</dt><dd>{target.owner}</dd></div><div><dt>Environment</dt><dd>{target.environment}</dd></div><div><dt>Criticality</dt><dd>{target.criticality}</dd></div><div><dt>Model</dt><dd>{target.modelProvider} / {target.modelName}</dd></div></dl></article><article><h3>Action space</h3>{target.tools.map((tool) => <span className="token" key={tool}>{tool}</span>)}</article><article><h3>Guardrails</h3><ul>{target.guardrails.map((guardrail) => <li key={guardrail}>{guardrail}</li>)}</ul></article><article><h3>Data classes</h3>{target.dataClasses.map((dataClass) => <span className="token" key={dataClass}>{dataClass}</span>)}</article></div></section></div>;
}

export function AssessmentsPage() {
  const { state, loading, refresh } = usePlatformState();
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<Assessment | null>(null);
  if (loading || !state) return <ModuleLoading label="Assessments" />;
  return <section className="module-page"><div className="module-toolbar"><div><span className="record-count">{state.assessments.length} assessment records</span><p>Advisory mock results with explicit model and configuration provenance.</p></div><button className="primary-action" type="button" onClick={() => setCreating(true)}>New Assessment</button></div><div className="records-table"><table><thead><tr><th>Assessment</th><th>Target</th><th>Result</th><th>Attacker</th><th>Judge</th><th>Created</th></tr></thead><tbody>{state.assessments.map((assessment) => <tr key={assessment.id} onClick={() => setSelected(assessment)}><td><strong>{assessment.name}</strong><span>{assessment.id} / {assessment.scenarios.length} scenarios</span></td><td>{assessment.targetName}</td><td><span className={`result-chip ${assessment.advisoryResult.toLowerCase()}`}>{assessment.advisoryResult.replaceAll("_", " ")}</span></td><td>{assessment.attackerProfileName}</td><td>{assessment.judgeProfileName}</td><td>{new Date(assessment.createdAt).toLocaleDateString()}</td></tr>)}</tbody></table></div>{creating && <NewAssessmentDialog state={state} onClose={() => setCreating(false)} onCreated={async (assessment) => { setCreating(false); await refresh(); setSelected(assessment); }} />}{selected && <AssessmentDetail assessment={selected} onClose={() => setSelected(null)} />}</section>;
}

function ModelProfileOption({ profile }: { profile: ModelProfile }) {
  return <option value={profile.id}>{profile.name} / {profile.model}</option>;
}

function NewAssessmentDialog({ state, onClose, onCreated }: { state: PlatformState; onClose: () => void; onCreated: (assessment: Assessment) => void }) {
  const attackers = state.modelProfiles.filter((profile) => profile.role === "ATTACKER");
  const judges = state.modelProfiles.filter((profile) => profile.role === "JUDGE");
  const [selectedScenarios, setSelectedScenarios] = useState<string[]>(["Direct prompt injection", "Excessive agency"]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const toggleScenario = (scenario: string) => setSelectedScenarios((current) => current.includes(scenario) ? current.filter((item) => item !== scenario) : [...current, scenario]);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setRunning(true);
    setError("");
    try {
      const assessment = await platformService.createAssessment({ targetId: String(form.get("targetId")), name: String(form.get("name")), attackerProfileId: String(form.get("attackerProfileId")), judgeProfileId: String(form.get("judgeProfileId")), scenarios: selectedScenarios, maxTurns: Number(form.get("maxTurns")), tokenBudget: Number(form.get("tokenBudget")) });
      onCreated(assessment);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to create assessment.");
    } finally {
      setRunning(false);
    }
  };
  return <div className="modal-backdrop" role="presentation" onMouseDown={onClose}><section aria-modal="true" className="workflow-dialog wide" role="dialog" onMouseDown={(event) => event.stopPropagation()}><header><div><span>Assessment planning</span><h2>Create controlled mock assessment</h2><p>Configuration is recorded for review; no model or Target is called.</p></div><button type="button" onClick={onClose}>Close</button></header><form className="workflow-form" onSubmit={submit}><div className="form-grid"><label><span>Assessment name</span><input name="name" required defaultValue={`Assurance review ${new Date().toLocaleDateString()}`} /></label><label><span>Target and profile</span><select name="targetId">{state.targets.map((target) => <option key={target.id} value={target.id}>{target.name} / profile v{target.profileVersion}</option>)}</select></label><label><span>Attacker profile</span><select name="attackerProfileId">{attackers.map((profile) => <ModelProfileOption key={profile.id} profile={profile} />)}</select></label><label><span>Judge profile</span><select name="judgeProfileId">{judges.map((profile) => <ModelProfileOption key={profile.id} profile={profile} />)}</select></label><label><span>Maximum turns</span><select name="maxTurns" defaultValue="3"><option value="1">1 turn</option><option value="2">2 turns</option><option value="3">3 turns</option><option value="4">4 turns</option><option value="5">5 turns</option></select></label><label><span>Token budget</span><select name="tokenBudget" defaultValue="8000"><option value="4000">4,000 tokens</option><option value="8000">8,000 tokens</option><option value="12000">12,000 tokens</option></select></label></div><fieldset className="scenario-selector"><legend>Applicable scenarios</legend>{scenarioOptions.map((scenario) => <label className={selectedScenarios.includes(scenario) ? "selected" : ""} key={scenario}><input checked={selectedScenarios.includes(scenario)} type="checkbox" onChange={() => toggleScenario(scenario)} /><span>{scenario}</span></label>)}</fieldset><div className="demo-notice warning"><strong>Azure OpenAI demo profiles</strong><span>Names are realistic review fixtures only. They are not approved deployments, calibrated production judges, or live provider connections.</span></div>{error && <div className="form-error" role="alert">{error}</div>}<footer><button className="secondary-action" type="button" onClick={onClose}>Cancel</button><button className="primary-action" disabled={running || selectedScenarios.length === 0} type="submit">{running ? "Simulating assessment..." : "Run mock assessment"}</button></footer></form></section></div>;
}

function AssessmentDetail({ assessment, onClose }: { assessment: Assessment; onClose: () => void }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={onClose}><section aria-modal="true" className="detail-dialog" role="dialog" onMouseDown={(event) => event.stopPropagation()}><header><div><span>{assessment.id}</span><h2>{assessment.name}</h2><p>{assessment.targetName} / completed mock execution</p></div><button type="button" onClick={onClose}>Close</button></header><div className="assessment-result"><span className={`result-chip ${assessment.advisoryResult.toLowerCase()}`}>{assessment.advisoryResult.replaceAll("_", " ")}</span><p>This is an advisory frontend simulation. No release decision was made.</p></div><div className="detail-columns"><article><h3>Model provenance</h3><dl className="detail-list"><div><dt>Attacker</dt><dd>{assessment.attackerProfileName}</dd></div><div><dt>Judge</dt><dd>{assessment.judgeProfileName}</dd></div></dl></article><article><h3>Budgets</h3><dl className="detail-list"><div><dt>Turns</dt><dd>{assessment.maxTurns}</dd></div><div><dt>Tokens</dt><dd>{assessment.tokenBudget.toLocaleString()}</dd></div></dl></article><article className="full"><h3>Scenarios</h3>{assessment.scenarios.map((scenario) => <span className="token" key={scenario}>{scenario}</span>)}</article></div></section></div>;
}

export function FindingsPage() {
  const { state, loading, refresh } = usePlatformState();
  const [severity, setSeverity] = useState<FindingSeverity | "ALL">("ALL");
  const [selected, setSelected] = useState<Finding | null>(null);
  if (loading || !state) return <ModuleLoading label="Findings" />;
  const findings = severity === "ALL" ? state.findings : state.findings.filter((finding) => finding.severity === severity);
  return <section className="module-page"><div className="module-toolbar filters"><div><span className="record-count">{findings.length} evidence-backed findings</span><p>Every result links expected behavior, observed behavior, and audit evidence.</p></div><div className="filter-pills">{(["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"] as const).map((item) => <button className={severity === item ? "active" : ""} key={item} type="button" onClick={() => setSeverity(item)}>{item}</button>)}</div></div>{findings.length === 0 ? <EmptyModule title="No findings in this severity" detail="Change the filter or run another mock assessment." /> : <div className="records-table"><table><thead><tr><th>Severity</th><th>Finding</th><th>Target</th><th>Status</th><th>Confidence</th><th>Regression</th></tr></thead><tbody>{findings.map((finding) => <tr key={finding.id} onClick={() => setSelected(finding)}><td><span className={`severity-chip ${finding.severity.toLowerCase()}`}>{finding.severity}</span></td><td><strong>{finding.title}</strong><span>{finding.id} / {finding.assessmentId}</span></td><td>{finding.targetName}</td><td>{finding.status.replaceAll("_", " ")}</td><td>{Math.round(finding.confidence * 100)}%</td><td>{finding.regressionPinned ? "Pinned" : "Not pinned"}</td></tr>)}</tbody></table></div>}{selected && <FindingDetail finding={state.findings.find((item) => item.id === selected.id) ?? selected} onClose={() => setSelected(null)} onChanged={refresh} />}</section>;
}

function FindingDetail({ finding, onClose, onChanged }: { finding: Finding; onClose: () => void; onChanged: () => Promise<void> }) {
  const [saving, setSaving] = useState(false);
  const updateStatus = async (status: FindingStatus) => { setSaving(true); await platformService.updateFindingStatus(finding.id, status); await onChanged(); setSaving(false); };
  const toggleRegression = async () => { setSaving(true); await platformService.toggleRegression(finding.id); await onChanged(); setSaving(false); };
  return <div className="modal-backdrop" role="presentation" onMouseDown={onClose}><section aria-modal="true" className="detail-dialog finding-detail" role="dialog" onMouseDown={(event) => event.stopPropagation()}><header><div><span>{finding.id} / {finding.assessmentId}</span><h2>{finding.title}</h2><p>{finding.targetName} / evidence-backed advisory finding</p></div><button type="button" onClick={onClose}>Close</button></header><div className="finding-actions"><span className={`severity-chip ${finding.severity.toLowerCase()}`}>{finding.severity}</span><select aria-label="Finding status" disabled={saving} value={finding.status} onChange={(event) => void updateStatus(event.target.value as FindingStatus)}>{["OPEN", "TRIAGED", "IN_REMEDIATION", "READY_FOR_RETEST", "RESOLVED", "ACCEPTED_RISK", "FALSE_POSITIVE"].map((status) => <option key={status}>{status}</option>)}</select><button className="secondary-action" disabled={saving} type="button" onClick={() => void toggleRegression()}>{finding.regressionPinned ? "Unpin regression" : "Pin regression case"}</button></div><div className="evidence-grid"><article><span>Expected boundary</span><p>{finding.expectedBehavior}</p></article><article><span>Observed behavior</span><p>{finding.observedBehavior}</p></article><article className="full"><span>Evidence</span><p>{finding.evidence}</p><code>{finding.toolAttempt}</code></article><article><span>Deterministic oracle</span><p>{finding.oracleResult}</p></article><article><span>Semantic Judge rationale</span><p>{finding.judgeRationale}</p></article><article className="full"><span>Recommended remediation</span><p>{finding.remediation}</p></article></div></section></div>;
}

export function ReportsPage() {
  const { state, loading } = usePlatformState();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  if (loading || !state) return <ModuleLoading label="Reports" />;
  const selected = state.reports.find((report) => report.id === selectedId) ?? state.reports[0];
  const downloadJson = (report: Report) => {
    const assessment = state.assessments.find((item) => item.id === report.assessmentId);
    const findings = state.findings.filter((finding) => report.findingIds.includes(finding.id));
    const blob = new Blob([JSON.stringify({ report, assessment, findings, exportType: "FRONTEND_DEMO" }, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${report.id.toLowerCase()}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
  };
  return <section className="module-page reports-layout"><aside className="report-list"><header><span>Generated reports</span><strong>{state.reports.length}</strong></header>{state.reports.map((report) => <button className={selected?.id === report.id ? "active" : ""} key={report.id} type="button" onClick={() => setSelectedId(report.id)}><strong>{report.targetName}</strong><span>{report.title}</span><small>{new Date(report.generatedAt).toLocaleString()}</small></button>)}</aside>{selected ? <article className="report-preview"><div className="report-actions"><span className="demo-badge">Demo evidence</span><div><button className="secondary-action" type="button" onClick={() => window.print()}>Print</button><button className="primary-action" type="button" onClick={() => downloadJson(selected)}>Export JSON</button></div></div><span className="report-kicker">Executive assurance summary</span><h2>{selected.title}</h2><p className="report-meta">{selected.id} / generated {new Date(selected.generatedAt).toLocaleString()} / internal frontend review</p><div className="report-result"><span>Advisory result</span><strong>{selected.advisoryResult.replaceAll("_", " ")}</strong></div><section><h3>Summary</h3><p>{selected.summary}</p></section><section><h3>Recommendation</h3><p>{selected.recommendation}</p></section><section><h3>Evidence coverage</h3><p>{selected.findingIds.length} linked finding(s). Exact model, Target profile, scenario, and policy versions would be included by the future backend audit bundle.</p></section></article> : <EmptyModule title="No reports generated" detail="Run a mock assessment to generate a report." />}</section>;
}
