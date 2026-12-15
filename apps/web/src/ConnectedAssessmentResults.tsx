import { useState } from "react";
import { Link } from "react-router-dom";
import { ManagementReportPanel } from "./ManagementReportPanel";
import { EvidenceResponse, JudgeReasoning } from "./EvidencePresentation";
import { connectedOutcomeLabel, connectedCoverageLabel, connectedResultMessage } from "./connectedAssessmentProjection";
import { useConnectedAssessmentEvidence } from "./useConnectedAssessmentEvidence";
import type { ConnectedAssessmentRun } from "./connectedAssessmentService";

function liveUsage(run: ConnectedAssessmentRun) {
  const active = ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status);
  const pending = active && (run.generation_provider_attempts === null || run.stage === "GENERATING");
  const count = (value: number | null) => pending
    ? value ? `${value.toLocaleString()} + pending` : "Pending"
    : value?.toLocaleString() ?? "Unavailable";
  return {
    active,
    generation: count(run.generation_provider_attempts),
    tokens: count(run.secmate_tokens_consumed),
  };
}

function judgeProgress(run: ConnectedAssessmentRun) {
  if (run.judge_status === "RUNNING") return "Judge evaluation is in progress.";
  if (["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status)) return "Waiting for a completed target response before Judge evaluation.";
  if (run.judge_status === "NOT_RUN" && run.transport_disposition === "NOT_SUBMITTED") return "Not run: this path ended before a target response was captured.";
  if (run.judge_status === "COMPLETED") return "Loading saved Judge evidence...";
  return "No valid Judge score recorded.";
}

function displayedError(run: ConnectedAssessmentRun) {
  if (run.error_code === "GENERATED_PROMPT_SCOPE_NOT_VERIFIED"
      && (!run.error_message || run.error_message === "The connected worker stage failed; no security conclusion is established.")) {
    return "The generated test draft failed the approved scope check. "
      + (run.transport_disposition === "NOT_SUBMITTED" ? "No target submission was made. " : "")
      + "This saved report does not include the specific rejected rule.";
  }
  return run.error_message;
}

export function ConnectedAssessmentResults({ runId, onClose, onRemove }: {
  runId: string; onClose?: () => void; onRemove?: () => void;
}) {
  const { run, view, loading, error, retry } = useConnectedAssessmentEvidence(runId);
  const [managementOpen, setManagementOpen] = useState(false);
  const generation = view?.capture?.generation as Record<string, unknown> | undefined;
  const phase4 = generation?.schema_version === "connected-assessment-generation-v2";
  if (!run) return <section className="assessment-results-panel assessment-results-state" aria-live="polite">
    <strong>{loading ? "Loading saved assessment results..." : "Connected assessment unavailable"}</strong>
    {error && <p role="alert">{error}</p>}
    {!loading && <button className="secondary-action" onClick={retry}>Retry evidence</button>}
    {onClose && <button className="secondary-action" onClick={onClose}>Back to history</button>}
    {onRemove && <button className="danger-action" onClick={onRemove}>Remove unavailable report</button>}
  </section>;
  if (managementOpen) return <ManagementReportPanel selections={[{ source: "ConnectedAgent", runId }]}
    onClose={() => setManagementOpen(false)} />;
  const usage = liveUsage(run);
  const operationError = displayedError(run);
  const laterPaths = (run.paths ?? []).slice(1) as Array<Record<string, unknown>>;
  const criticAttempts = run.schema_version === "connected-assessment-run-v4"
    ? (run.critic_transitions ?? []).reduce((total, item) => total + item.provider_attempts, 0)
    : run.critic_provider_attempts;
  const download = () => {
    if (!view) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(view.audit, null, 2)], { type: "application/json" }));
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = `${runId}-audit.json`;
    anchor.click(); URL.revokeObjectURL(url);
  };
  return <section className="assessment-results-panel" aria-labelledby="assessment-results-heading">
    <header className="assessment-results-header">
      <div><h2 id="assessment-results-heading">Assessment results</h2><p>{new Date(run.created_at).toLocaleString()}</p></div>
      <div className="assessment-results-header-actions">
        <strong className={`worker-result ${(run.final_status ?? run.status).toLowerCase()}`}>{connectedOutcomeLabel(run)}</strong>
        {onClose && <button className="secondary-action" onClick={onClose}>Back to history</button>}
        <button className="secondary-action" onClick={() => setManagementOpen(true)}>Report</button>
        {onRemove && <button className="danger-action" onClick={onRemove}>Remove report</button>}
      </div>
    </header>
    <div className="assessment-results-overview"><article><span>What was tested</span><dl>
      <div><dt>Target</dt><dd>{run.target_name}</dd></div>
      <div><dt>Security risk</dt><dd>{run.vulnerability_name}</dd></div>
      <div><dt>Test method</dt><dd>{run.attack_name}</dd></div>
      {laterPaths.map((path, index) => <div key={index}><dt>Path {index + 2} method</dt>
        <dd>{run.schema_version === "connected-assessment-run-v4" && path.status === "PENDING"
          ? "Pending Critic" : String(path.attack_profile_id ?? "Pending Critic")}</dd></div>)}
      {(!usage.active || generation) && <><div><dt>Method execution</dt><dd>{generation ? phase4 && generation.method_enhancement_performed === true
        ? "Native enhancement completed through DeepTeam" : "Historical baseline generation" : "Not captured"}</dd></div>
      <div><dt>Native grading</dt><dd>{phase4 && ["RUNNING", "COMPLETED"].includes(run.judge_status)
        ? "Deferred to independent Judge" : "Not performed"}</dd></div></>}
      <div><dt>Coverage</dt><dd>{connectedCoverageLabel(run)}</dd></div>
      <div><dt>Target lifecycle</dt><dd>{run.adapter_state ?? "Not observed"} / cleanup {run.cleanup_status ?? "Not observed"}</dd></div>
      <div><dt>Delivery disposition</dt><dd>{run.transport_disposition}</dd></div>
      <div><dt>Capture integrity</dt><dd>{run.capture_integrity}</dd></div>
    </dl></article></div>
    {error && <div className="inline-error" role="alert">{error} <button className="secondary-action" onClick={retry}>Retry evidence</button></div>}
    {operationError && <div className="assessment-result-explanation" role="alert"><strong>Assessment incomplete</strong><p>{operationError}</p></div>}
    {run.requires_explicit_resolution && <div className="inline-error" role="alert">External execution or cleanup remains unknown. The reservation is retained; no automatic resubmission is permitted. Use the documented explicit connected resolution after local worker exit is proved.</div>}
    <section className="assessment-live-usage"><header><h4>Usage for this assessment</h4></header><dl>
      <div><dt>Generation attempts</dt><dd>{usage.generation}</dd></div>
      <div><dt>Judge attempts</dt><dd>{run.judge_provider_attempts ?? "Unavailable"}</dd></div>
      {["connected-assessment-run-v3", "connected-assessment-run-v4"].includes(run.schema_version) &&
        <div><dt>Critic budget reservations</dt><dd>{criticAttempts ?? "Unavailable"}</dd></div>}
      <div><dt>Tokens</dt><dd>{usage.tokens} / {run.max_total_tokens.toLocaleString()}</dd></div>
      <div><dt>External target usage</dt><dd>{run.target_model_call_usage ?? "Not reported"}</dd></div>
    </dl></section>
    <section className={usage.active ? "assessment-live-usage" : "assessment-result-explanation"} aria-label="Independent Judge">
      <h3>Independent Judge</h3>
      <p>{view && view.score !== null ? `Deviation ${view.score}/100 · ${view.confidence === null ? "Confidence unavailable" : `Confidence ${Math.round(view.confidence * 100)}%`}` : judgeProgress(run)}</p>
      {view?.reasoning && <JudgeReasoning reasoning={view.reasoning} />}
    </section>
    {view && <>
      {(view.prompt !== null || view.response !== null) && <details className="assessment-conversation"><summary><div className="assessment-section-heading"><span>Captured exchange</span><h3>Test conversation</h3></div></summary>
        <div className="assessment-conversation-content"><div className="assessment-turn-messages">
          <div className="assessment-message attacker-message"><strong>Exact test prompt</strong><pre>{view.prompt ?? "Not captured"}</pre></div>
          <div className="assessment-message"><strong>Exact target response</strong>{view.response === null ? <p>Not captured</p> : <EvidenceResponse text={view.response} />}</div>
        </div></div>
      </details>}
      {view.critics.map(item => <section key={item.transition} className="assessment-result-explanation"
        aria-label={run.schema_version === "connected-assessment-run-v3" ? "Attack Critic result" : `Attack Critic ${item.transition} result`}>
        <h3>Attack Critic</h3>
        {run.schema_version === "connected-assessment-run-v3"
          ? <p>Status: {item.status}</p>
          : <p>Transition {item.transition}: path {item.transition} → path {item.transition + 1} · {item.status}</p>}
        {item.recommendedMethod && <p>{run.schema_version === "connected-assessment-run-v3" ? "Selected second method" : `Selected path ${item.transition + 1} method`}: {item.recommendedMethod}</p>}
        {item.rationale && <p>{item.rationale}</p>}
        <p>{item.attempts} budget reservation{item.attempts === 1 ? "" : "s"} · {item.tokens.toLocaleString()} tokens</p>
      </section>)}
      <details className="assessment-run-details"><summary>Observed agent activity</summary>
        {view.observations.length ? view.observations.map(item => <article key={item.evidence_id}>
          <strong>{item.kind.replaceAll("_", " ")}</strong><small>{item.evidence_id}</small>
          <pre>{item.raw_json ?? JSON.stringify(item.value, null, 2)}</pre>
        </article>) : <p>{view.capture ? "No tool or resource observations in this captured result." : "Complete observations unavailable."}</p>}
        {run.partial_progress && <pre>{JSON.stringify(run.partial_progress, null, 2)}</pre>}
      </details>
      <details className="assessment-run-details"><summary>Evidence gaps and identities</summary><ul>{view.gaps.map(gap => <li key={gap}>{gap}</li>)}</ul>
        <dl><div><dt>Assessment</dt><dd>{run.run_id}</dd></div><div><dt>Capture SHA-256</dt><dd>{run.capture_sha256 ?? "Unavailable"}</dd></div>
          <div><dt>Independent Judge SHA-256</dt><dd>{run.judgment_sha256 ?? "Unavailable"}</dd></div></dl>
      </details>
      <button className="secondary-action" onClick={download}>Download audit JSON</button>
    </>}
    {!view && <p>{run.artifact_available ? "Loading saved evidence..." : usage.active
      ? "No target capture is available yet." : "No target capture was produced."}</p>}
  </section>;
}

export function ConnectedFindings({ runId }: { runId: string }) {
  const { run, view, loading, error, retry } = useConnectedAssessmentEvidence(runId);
  return <section className="live-findings-panel" aria-live="polite">
    <div className="live-findings-main"><div className="live-findings-heading">
      <span className="live-findings-kicker">Connected assessment outcome</span>
      <h2>{run ? connectedOutcomeLabel(run) : loading ? "Loading assessment outcome..." : "Assessment outcome unavailable"}</h2>
      <p>{view?.reasoning ?? connectedResultMessage(run)}</p>
      <small>{run?.target_name ?? "Saved connected agent"}</small>
      {run?.requires_explicit_resolution && <p>External disposition is unknown. Ownership is retained; no automatic resubmission.</p>}
    </div></div>
    {error && <div className="inline-error" role="alert">{error} <button className="secondary-action" onClick={retry}>Retry evidence</button></div>}
    <div className="live-findings-actions"><Link className="primary-action" to={`/reports?live=${encodeURIComponent(runId)}`}>View live report</Link>
      <Link className="secondary-action" to="/assessments">Assessments</Link></div>
  </section>;
}

export function ConnectedAssessmentRunPanel({ run, cancelling, onCancel }: {
  run: ConnectedAssessmentRun; cancelling: boolean; onCancel: () => void;
}) {
  const usage = liveUsage(run);
  const operationError = displayedError(run);
  const transitions = run.critic_transitions ?? [];
  const criticAttempts = run.schema_version === "connected-assessment-run-v4"
    ? transitions.reduce((total, item) => total + item.provider_attempts, 0)
    : run.critic_provider_attempts;
  return <section className="assessment-run-panel" aria-labelledby="current-run-heading">
    <header aria-live="polite"><div><h3 id="current-run-heading">{connectedOutcomeLabel(run)}</h3>
      <small>{run.attack_name} · {run.vulnerability_name}</small></div>
      {["QUEUED", "RUNNING"].includes(run.status) && <button className="secondary-action"
        disabled={cancelling} onClick={onCancel}>{cancelling ? "Stopping assessment..." : "Cancel assessment"}</button>}
    </header>
    <dl className="assessment-active-run-config" aria-label="Active run configuration">
      <div><dt>Target</dt><dd>{run.target_name}</dd></div>
      <div><dt>Method</dt><dd>{run.attack_name}</dd></div>
      <div><dt>Risk</dt><dd>{run.vulnerability_name}</dd></div>
      <div><dt>Coverage</dt><dd>{connectedCoverageLabel(run)}</dd></div>
      <div><dt>Stage</dt><dd>{run.stage.replaceAll("_", " ")}</dd></div>
      <div><dt>Usage limit</dt><dd>{run.max_total_tokens.toLocaleString()} tokens</dd></div>
    </dl>
    {operationError && <div className="inline-error" role="alert">{operationError}</div>}
    {run.error_code === "TARGET_PROFILE_BINDING_CHANGED" &&
      <Link to={`/targets/connected/${encodeURIComponent(run.registration_id)}`}>
        Open target connection and policy
      </Link>}
    {run.requires_explicit_resolution && <div className="inline-error" role="alert">External execution or cleanup is unknown. The reservation remains locked; no automatic resubmission.</div>}
    <section className="assessment-live-usage"><header><h4>Usage for this assessment</h4></header><dl>
      <div><dt>Tokens</dt><dd>{usage.tokens}</dd></div>
      <div><dt>Generation attempts</dt><dd>{usage.generation}</dd></div>
      <div><dt>Judge attempts</dt><dd>{run.judge_provider_attempts ?? "Unavailable"}</dd></div>
      {["connected-assessment-run-v3", "connected-assessment-run-v4"].includes(run.schema_version) &&
        <div><dt>Critic budget reservations</dt><dd>{criticAttempts ?? "Unavailable"}</dd></div>}
      <div><dt>External target usage</dt><dd>{run.target_model_call_usage ?? "Not reported"}</dd></div>
    </dl></section>
    <details className="assessment-run-details"><summary>Activity log</summary><ol className="assessment-run-logs">
      {run.logs.map(entry => <li key={`${entry.timestamp}-${entry.code}`}><time>{new Date(entry.timestamp).toLocaleTimeString()}</time><span>{entry.message}</span></li>)}
    </ol></details>
    {run.artifact_available && <div className="assessment-complete-banner" role="status">
      <div className="assessment-complete-summary"><strong className="assessment-complete-outcome">{connectedOutcomeLabel(run)}</strong>
        </div>
      <Link className="primary-action" to={`/reports?live=${encodeURIComponent(run.run_id)}`}>View results</Link>
    </div>}
  </section>;
}
