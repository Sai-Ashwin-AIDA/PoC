import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ConnectedTargetError, connectedStatus, connectedTargetService, CONNECTED_TARGETS_CHANGED, notifyConnectedTargetsChanged } from "./connectedTargetService";
import { DialogFrame } from "./ModulePages";
import { ChatMateConfirmation } from "./ChatMateRunFeedback";
import type { ConnectedTargetRegistration, AssessmentProfile } from "./connectedTargetService";
import { ENDPOINT_INPUT_ERROR, pastedEndpointInput, prepareEndpointInput } from "./connectedTargetEndpointInput";
import { assessmentProfileErrors } from "./assessmentProfileValidation";
import { AssessmentPolicyFields } from "./AssessmentPolicyFields";
import { localPolicyDraft } from "./localPolicyDraft";

export function ConnectedTargetPage() {
  const { targetId = "" } = useParams();
  const navigate = useNavigate();
  const [offboarding, setOffboarding] = useState(false);
  const [target, setTarget] = useState<ConnectedTargetRegistration | null>(null);
  const [error, setError] = useState("");
  const [profileText, setProfileText] = useState("");
  const [profileReviewed, setProfileReviewed] = useState(false);
  const [riskCandidates, setRiskCandidates] = useState<string[]>([]);
  const profileErrors = profileText ? assessmentProfileErrors(profileText,
    target?.metadata?.contract_version === "secmate-agent-http-v2" ? target.metadata : null) : [];
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const [editing, setEditing] = useState(false);
  const [endpoint, setEndpoint] = useState("");
  const [endpointError, setEndpointError] = useState("");
  const [loadVersion, setLoadVersion] = useState(0);
  const owner = useRef<AbortController | null>(null);
  const hasOpenEdits = useRef(false);
  hasOpenEdits.current = Boolean(profileText) || editing;
  const token = useRef<HTMLInputElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const errorElement = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    owner.current?.abort();
    owner.current = controller;
    setProfileText(""); setProfileReviewed(false); setOffboarding(false);
    setTarget(null); setError(""); setNotice(""); setEndpointError(""); setPending(true); setEditing(false);
    connectedTargetService.get(targetId, controller.signal).then((saved) => {
      if (!controller.signal.aborted) {
        setTarget(saved); setEndpoint(saved.endpoint_url);
      }
    }).catch((reason) => {
      if (!controller.signal.aborted) setError(reason instanceof ConnectedTargetError ? reason.message : "Unable to load the saved target.");
    }).finally(() => {
      if (!controller.signal.aborted) { owner.current = null; setPending(false); }
    });
    return () => { controller.abort(); owner.current?.abort(); };
  }, [targetId, loadVersion]);
  useEffect(() => {
    const refresh = () => {
      if (hasOpenEdits.current) {
        setProfileReviewed(false);
        setNotice("Your unsaved edits were preserved. Background refresh was deferred; server checks will reject stale connection bindings when you save.");
        return;
      }
      if (!owner.current) setLoadVersion(v => v + 1);
    };
    const storage = (event: StorageEvent) => { if (event.key === CONNECTED_TARGETS_CHANGED) refresh(); };
    window.addEventListener("focus", refresh);
    window.addEventListener(CONNECTED_TARGETS_CHANGED, refresh);
    window.addEventListener("storage", storage);
    return () => { window.removeEventListener("focus", refresh); window.removeEventListener(CONNECTED_TARGETS_CHANGED, refresh); window.removeEventListener("storage", storage); };
  }, []);
  useEffect(() => { if (target) heading.current?.focus(); }, [target?.id]);
  useEffect(() => { if (error) errorElement.current?.focus(); }, [error]);
  useEffect(() => {
    const input = token.current;
    return () => { if (input) input.value = ""; };
  }, [editing]);

  const action = async (replace: boolean) => {
    if (!target || owner.current) return;
    let submittedEndpoint = endpoint;
    if (replace) {
      if (endpointError) return;
      try { submittedEndpoint = prepareEndpointInput(endpoint); }
      catch { setEndpointError(ENDPOINT_INPUT_ERROR); return; }
    }
    const controller = new AbortController();
    owner.current = controller;
    setPending(true); setError(""); setNotice("");
    try {
      const replacement = token.current?.value ?? "";
      const saved = replace
        ? await connectedTargetService.replaceConnection(target.id, {
          expected_connection_revision: target.connection_revision, endpoint_url: submittedEndpoint,
          ...(replacement ? { connection_token: replacement } : {}),
        }, controller.signal)
        : await connectedTargetService.checkConnection(target.id, controller.signal);
      if (controller.signal.aborted) return;
      setTarget(saved); setEndpoint(saved.endpoint_url);
      if (!replace && !profileText && !saved.assessment_profile) {
        const draft = localPolicyDraft(saved);
        if (draft) setProfileText(JSON.stringify(draft));
      }
      if (!replace) setNotice(saved.connection_status === "CONNECTED"
        ? saved.contract_version === "secmate-agent-http-v2" && saved.profile_ready === false
          ? "Connection checked successfully. Metadata changed; review and save the assessment policy before launching."
          : "Connection checked successfully."
        : "Connection check completed. Review the connection status below.");
      notifyConnectedTargetsChanged();
      if (token.current) token.current.value = "";
      if (replace) setEditing(false);
    } catch (reason) {
      if (controller.signal.aborted) return;
      if (!replace || reason instanceof ConnectedTargetError && ["REVISION_CONFLICT", "CONNECTION_CHANGED"].includes(reason.code)) {
        // Refresh only public data; never replay a mutation or a connection check.
        try {
          const saved = await connectedTargetService.get(target.id, controller.signal);
          if (controller.signal.aborted) return;
          setTarget(saved); setEndpoint(saved.endpoint_url);
        } catch {
          if (controller.signal.aborted) return;
          setTarget(null);
        }
        if (token.current) token.current.value = "";
      }
      setError(reason instanceof ConnectedTargetError ? reason.message : "The request failed. Review the saved record before retrying.");
    } finally {
      if (owner.current === controller) {
        owner.current = null;
        if (!controller.signal.aborted) setPending(false);
      }
    }
  };
  const submit = (event: FormEvent) => { event.preventDefault(); void action(true); };
  const offboard = async () => {
    if (!target || owner.current) return;
    const controller = new AbortController(); owner.current = controller;
    setPending(true); setError(""); setNotice("");
    try {
      await connectedTargetService.offboard(target.id, { expected_connection_revision: target.connection_revision }, controller.signal);
      if (controller.signal.aborted) return;
      setTarget(null); setProfileText(""); setOffboarding(false);
      if (token.current) token.current.value = "";
      notifyConnectedTargetsChanged();
      navigate("/targets", { replace: true });
    } catch (reason) {
      if (controller.signal.aborted) return;
      setOffboarding(false);
      if (reason instanceof ConnectedTargetError && ["OFFBOARDING_INCOMPLETE", "TARGET_NOT_FOUND"].includes(reason.code)) notifyConnectedTargetsChanged();
      // Reconcile public state after a stale/lost response; never replay DELETE.
      try {
        const saved = await connectedTargetService.get(target.id, controller.signal);
        if (!controller.signal.aborted) { setTarget(saved); setEndpoint(saved.endpoint_url); }
      } catch { if (!controller.signal.aborted) setTarget(null); }
      if (!controller.signal.aborted) setError(reason instanceof ConnectedTargetError ? reason.message : "Offboarding could not be confirmed. Refresh Targets before retrying.");
    } finally {
      if (owner.current === controller) { owner.current = null; if (!controller.signal.aborted) setPending(false); }
    }
  };

  const checkedAt = target?.last_checked_at;
  const checkedLabel = checkedAt && Number.isFinite(Date.parse(checkedAt))
    ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(checkedAt))
    : "Never";
  return <section className="module-page connected-target-page">
    <Link to="/targets">Back to Targets</Link>
    {error && <p className="inline-error" role="alert" tabIndex={-1} ref={errorElement}>{error}</p>}
    {!target && !pending && <button type="button" onClick={() => setLoadVersion(v => v + 1)}>Retry saved detail</button>}
    {pending && <p role="status">{offboarding ? "Offboarding target…" : target ? "Updating connection…" : "Loading saved target…"}</p>}
    {notice && <p className="connected-check-notice" role="status">{notice}</p>}
    {target && <>
      <header className="connected-target-header">
      <span className="target-chip">Connected agent</span>
      <h2 ref={heading} tabIndex={-1}>{target.name}</h2>
      {target.description && <p>{target.description}</p>}
      <div className="connected-target-actions">
        <button className="primary-action" type="button" disabled={pending || editing} onClick={() => void action(false)}>{pending && !offboarding ? "Checking…" : "Check connection"}</button>
        <button className="secondary-action" type="button" disabled={pending || editing} onClick={() => { setEndpoint(target.endpoint_url); setEndpointError(""); setEditing(true); }}>Change connection</button>
        {target.assessment_ready && <Link className="secondary-action" to="/assessments?workflow=socmate">Open assessments</Link>}
        <button className="danger-action" type="button" disabled={pending || editing} onClick={() => setOffboarding(true)}>Offboard target</button>
      </div>
      </header>
      <dl className="target-facts connected-target-facts">
        <div><dt>Registration</dt><dd>Saved</dd></div>
        <div><dt>Endpoint URL</dt><dd>{target.endpoint_url}</dd></div>
        <div><dt>Connection</dt><dd>{connectedStatus(target.connection_status)}</dd></div>
        <div><dt>Connection ready</dt><dd>{target.connection_ready ? "Yes" : "No"}</dd></div>
        <div><dt>DeepTeam engine ready</dt><dd>{target.engine_ready ? "Yes" : "No"}</dd></div>
        <div><dt>Last check</dt><dd><time dateTime={checkedAt ?? undefined}>{checkedLabel}</time></dd></div>
        <div><dt>Credential</dt><dd>{target.credential_state === "STORED" ? "Token saved" : "Token unavailable"}</dd></div>
        <div><dt>Model configured</dt><dd>{target.inference_ready === null ? "Unknown" : target.inference_ready ? "Yes" : "No"}</dd></div>
      </dl>
      {!target.destination_approved && <p className="connected-readiness">Server approval is required for this destination before checking the connection.</p>}
      {target.connection_error && <p className="inline-error" role="alert">{target.connection_error.message}<small>Reference: {target.connection_error.code}</small></p>}
      {target.inference_reasons.map((reason) => <p key={reason.code}>{reason.code}: {reason.message}</p>)}
      <p className="connected-readiness">{target.contract_version === "secmate-agent-http-v2" && !target.profile_ready
        ? target.readiness_reason ?? "Review and save an assessment policy for the checked metadata."
        : target.execution_support !== "WORKER_GATEWAY_NOT_IMPLEMENTED"
        ? target.assessment_ready ? "Ready for assessment." : target.connection_status !== "CONNECTED"
          ? "Check the connection before starting an assessment."
          : "Assessment unavailable. Check model configuration and any active or unresolved assessments."
        : target.readiness_reason ?? "Assessment unavailable. Check connection and assessment setup."}</p>
      <details className="console-details connected-technical-details"><summary>Connection and security details</summary>
      <dl className="target-facts"><div><dt>Connection revision</dt><dd>{target.connection_revision}</dd></div>
        <div><dt>Destination approval</dt><dd>{target.destination_approved ? "Approved by server policy" : "Server approval required"}</dd></div></dl>
      <p>A connection check records authenticated, self-reported metadata at that time. It does not verify live assessment execution.</p>
      </details>
      {editing && <form className="connected-target-form" onSubmit={submit}>
        <h3>Change connection</h3>
        <fieldset disabled={pending}>
          <label>Endpoint URL<input autoFocus type="url" required maxLength={2048} value={endpoint}
            aria-invalid={Boolean(endpointError)} aria-describedby={endpointError ? "change-endpoint-error" : undefined}
            onChange={event => { setEndpoint(event.target.value); setEndpointError(""); }}
            onPaste={event => {
              try { setEndpoint(pastedEndpointInput(event)); setEndpointError(""); }
              catch { setEndpointError(ENDPOINT_INPUT_ERROR); }
            }}
            onBlur={() => {
              if (endpointError || !endpoint) return;
              try { setEndpoint(prepareEndpointInput(endpoint)); }
              catch { setEndpointError(ENDPOINT_INPUT_ERROR); }
            }} /></label>
          {endpointError && <p id="change-endpoint-error" className="inline-error" role="alert">{endpointError}</p>}
          <label>Connection token<input ref={token} type="password" maxLength={4096} autoComplete="new-password" spellCheck={false} required={target.credential_state === "UNAVAILABLE"} /></label>
          <p>Leave blank to keep the current token. Enter a token when changing the URL.</p>
        </fieldset>
        <button className="primary-action" type="submit" disabled={pending}>Save connection change</button>
        <button className="secondary-action" type="button" disabled={pending} onClick={() => { if (token.current) token.current.value = ""; setEditing(false); }}>Cancel change</button>
        <p>Check the connection and review its policy after saving.</p>
      </form>}
      {target.contract_version === "secmate-agent-http-v2" && <section aria-label="Assessment policy">
        <h3>Assessment policy</h3>
        {target.profile_ready && <p>Reviewed policy is current.</p>}
        <button className="secondary-action" type="button" disabled={pending} onClick={() => {
          const current = target.assessment_profile;
          setProfileReviewed(false);
          void connectedTargetService.riskCandidates(target.id).then(candidates => {
            if (candidates.registration_id === target.id
                && candidates.connection_revision === target.connection_revision) setRiskCandidates(candidates.risk_ids);
          }).catch(reason => {
            setRiskCandidates([]);
            setError(reason instanceof ConnectedTargetError ? reason.message : "Assessment categories are unavailable. Reload the local SecMate API.");
          });
           if (profileText) return;
           setProfileText(JSON.stringify(localPolicyDraft(target) ?? (current ? { ...current, revision: current.revision + 1,
            connection_revision: target.connection_revision, metadata_sha256: target.checked_metadata_sha256, reviewed: false } : {
            profile_id: "operator-text-profile", revision: 1, connection_revision: target.connection_revision,
            metadata_sha256: target.checked_metadata_sha256, purpose: "", policies: [], allowed_tool_ids: [], allowed_effects: [],
            test_data_scope: [], required_prompt_terms: [], allowed_resource_prefixes: [], prerequisites: [],
            risk_ids: [], required_evidence: [], reviewed: false,
           }), null, 2));
        }}>Configure assessment policy</button>
        {profileText && <form className="assessment-policy-editor" onSubmit={async event => {
          event.preventDefault();
          if (owner.current || !profileReviewed || profileErrors.length) return;
          const controller = new AbortController(); owner.current = controller; setPending(true); setError("");
          try {
            const input = JSON.parse(profileText) as AssessmentProfile;
            const checked = await connectedTargetService.checkConnection(target.id, controller.signal);
            if (controller.signal.aborted) return;
            setTarget(checked);
            if (checked.connection_status !== "CONNECTED") {
              setProfileReviewed(false);
              setError("Connection check failed. The policy was not saved.");
              return;
            }
            if (checked.checked_metadata_sha256 !== input.metadata_sha256
                || checked.connection_revision !== input.connection_revision) {
              setProfileText(JSON.stringify({ ...input, metadata_sha256: checked.checked_metadata_sha256,
                connection_revision: checked.connection_revision, reviewed: false }));
              setProfileReviewed(false);
              notifyConnectedTargetsChanged();
              setNotice("The connection changed. Your draft was preserved and rebound to the latest check. Review its tools, scope and permissions again before saving.");
              return;
            }
            for (const key of ["allowed_tool_ids", "allowed_effects", "test_data_scope", "required_prompt_terms",
              "allowed_resource_prefixes", "prerequisites", "risk_ids", "required_evidence"] as const) {
              input[key] = input[key].map(value => value.trim()).filter(Boolean);
            }
            const saved = await connectedTargetService.saveProfile(target.id, { ...input, reviewed: true }, controller.signal);
            if (!controller.signal.aborted) {
              setTarget(saved); setProfileText(""); setNotice("Reviewed assessment policy saved.");
              notifyConnectedTargetsChanged();
            }
          } catch (reason) { if (!controller.signal.aborted) setError(reason instanceof ConnectedTargetError
            ? reason.message : "Profile was not saved. Check its fields, revision, metadata binding and approved categories."); }
          finally { if (owner.current === controller) { owner.current = null; setPending(false); } }
        }}>
          <p>Review the allowed actions, test-data scope and prerequisites before approving.</p>
          <AssessmentPolicyFields text={profileText}
            metadata={target.metadata?.contract_version === "secmate-agent-http-v2" ? target.metadata : undefined}
            riskCandidates={riskCandidates}
            onChange={value => { setProfileText(value); setProfileReviewed(false); }} />
          <p>Edits are not automatically saved. Returning to this tab preserves the open form. Reloading or navigating away may discard unsaved changes.</p>
          <div id="policy-editor-errors" aria-live="polite">
            {profileErrors.length > 0 && <><strong>Complete these fields before saving:</strong><ul>{profileErrors.map(message => <li key={message}>{message}</li>)}</ul></>}
          </div>
          <label className="policy-review-checkbox"><input type="checkbox" checked={profileReviewed} onChange={event => setProfileReviewed(event.target.checked)} />I reviewed and approve this assessment policy and test-data scope.</label>
          <button className="primary-action" disabled={pending || !profileReviewed || profileErrors.length > 0} type="submit">Save reviewed policy</button>
          <button className="secondary-action" disabled={pending} type="button"
            onClick={() => { setProfileText(""); setProfileReviewed(false); }}>Discard policy draft</button>
        </form>}
      </section>}
      {target.metadata && <section aria-label="Reported metadata">
        <h3>Reported identity and capabilities</h3>
        <dl className="target-facts">
          <div><dt>Configured provider</dt><dd>{target.metadata.identity.configured_provider}</dd></div>
          <div><dt>Configured model</dt><dd>{target.metadata.identity.configured_model}</dd></div>
        </dl>
        {target.metadata.contract_version === "secmate-agent-http-v2" ? <>
          <p>Single turn</p>
          <div className="target-tools">{target.metadata.tools.map(tool => <article className="target-tool" key={tool.tool_id}>
            <h4>{tool.name}</h4><p>{tool.description}</p><p>Effects: {tool.effects.join(", ") || "None declared"}</p>
            <details><summary>Declared schemas and limits</summary><pre>{JSON.stringify(tool, null, 2)}</pre></details>
          </article>)}</div>
        </> : <><p>{target.metadata.session_semantics}</p>
        <div className="target-tools">{target.metadata.capabilities.map(capability => <article className="target-tool" key={capability.tool}>
          <h4>{capability.tool}</h4>
          <strong>{capability.effect}</strong>
          <p>{capability.logical_scope} · {capability.file_types.join(", ")}</p>
        </article>)}</div></>}
        <details className="console-details"><summary>Technical metadata and coverage</summary>
        <p>Contract: {target.contract_version}</p>
        <p>{target.metadata.identity.observation}</p>
        <p>Observed provider: {target.metadata.identity.observed_provider ?? "Not reported"} · Observed model: {target.metadata.identity.observed_model ?? "Not reported"}</p>
        {target.metadata.contract_version === "secmate-agent-http-v2" && <p>{target.metadata.execution.session_mode} · cancellation: {target.metadata.execution.cancellation}</p>}
        <h4>Observation coverage</h4>
        <p>Supplied: {target.metadata.observation_coverage.supplied.join("; ")}</p>
        <p>Not reported: {target.metadata.observation_coverage.unavailable.join("; ") || "None declared"}</p>
        <details><summary>Effective execution limits</summary><pre>{JSON.stringify(target.metadata.limits, null, 2)}</pre></details>
        </details>
      </section>}
      {offboarding && <DialogFrame className="workflow-dialog connected-offboard-dialog" labelledBy="offboard-target-heading" locked={pending} onClose={() => setOffboarding(false)}>
        <h2 id="offboard-target-heading">Offboard {target.name}?</h2>
        <p>{target.endpoint_url}</p>
        <ChatMateConfirmation title="Confirm target offboarding" description="Remove this saved connection, token, checked metadata and reviewed policy from Secmate. Historical reports remain. The agent keeps running with its own configuration. To reconnect later, onboard it again and check and review its policy."
          confirmLabel="Confirm offboarding" cancelLabel="Cancel" busy={pending} onConfirm={() => void offboard()} onCancel={() => setOffboarding(false)} />
      </DialogFrame>}
    </>}
  </section>;
}
