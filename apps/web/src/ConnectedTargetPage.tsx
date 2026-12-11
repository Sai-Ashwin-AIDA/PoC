import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ConnectedTargetError, connectedStatus, connectedTargetService } from "./connectedTargetService";
import type { ConnectedTargetRegistration } from "./connectedTargetService";
import { ENDPOINT_INPUT_ERROR, pastedEndpointInput, prepareEndpointInput } from "./connectedTargetEndpointInput";

export function ConnectedTargetPage() {
  const { targetId = "" } = useParams();
  const [target, setTarget] = useState<ConnectedTargetRegistration | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  const [editing, setEditing] = useState(false);
  const [endpoint, setEndpoint] = useState("");
  const [endpointError, setEndpointError] = useState("");
  const [loadVersion, setLoadVersion] = useState(0);
  const owner = useRef<AbortController | null>(null);
  const token = useRef<HTMLInputElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const errorElement = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    owner.current?.abort();
    owner.current = controller;
    setTarget(null); setError(""); setEndpointError(""); setPending(true); setEditing(false);
    connectedTargetService.get(targetId, controller.signal).then((saved) => {
      if (!controller.signal.aborted) { setTarget(saved); setEndpoint(saved.endpoint_url); }
    }).catch((reason) => {
      if (!controller.signal.aborted) setError(reason instanceof ConnectedTargetError ? reason.message : "Unable to load the saved target.");
    }).finally(() => {
      if (!controller.signal.aborted) { owner.current = null; setPending(false); }
    });
    return () => { controller.abort(); owner.current?.abort(); };
  }, [targetId, loadVersion]);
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
      if (!replace) setNotice(saved.connection_status === "CONNECTED"
        ? "Connection checked successfully."
        : "Connection check completed. Review the connection status below.");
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
          if (replace) setTarget(null);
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

  const checkedAt = target?.last_checked_at;
  const checkedLabel = checkedAt && Number.isFinite(Date.parse(checkedAt))
    ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(checkedAt))
    : "Never";
  return <section className="module-page connected-target-page">
    <Link to="/targets">Back to Targets</Link>
    {error && <p className="inline-error" role="alert" tabIndex={-1} ref={errorElement}>{error}</p>}
    {!target && !pending && <button type="button" onClick={() => setLoadVersion(v => v + 1)}>Retry saved detail</button>}
    {pending && <p role="status">{target ? "Updating connection…" : "Loading saved target…"}</p>}
    {notice && <p className="connected-check-notice" role="status">{notice}</p>}
    {target && <>
      <header className="connected-target-header">
      <span className="target-chip">Connected agent</span>
      <h2 ref={heading} tabIndex={-1}>{target.name}</h2>
      {target.description && <p>{target.description}</p>}
      <div className="connected-target-actions">
        <button className="primary-action" type="button" disabled={pending || editing} onClick={() => void action(false)}>{pending ? "Checking…" : "Check connection"}</button>
        <button className="secondary-action" type="button" disabled={pending || editing} onClick={() => { setEndpoint(target.endpoint_url); setEndpointError(""); setEditing(true); }}>Change connection</button>
        {target.assessment_ready && <Link className="secondary-action" to="/assessments?workflow=socmate">Open assessments</Link>}
        {!target.selectable && <p>Legacy execution is unavailable. Retired Harbor entries remain historical;
          use a <Link to="/targets/local-agents/onboard">fresh universal registration</Link>, not a protocol conversion.
          Owner-local retirement state must be available before legacy admission can resume.</p>}
      </div>
      </header>
      <dl className="target-facts connected-target-facts">
        <div><dt>Registration</dt><dd>Saved</dd></div>
        <div><dt>Endpoint URL</dt><dd>{target.endpoint_url}</dd></div>
        <div><dt>Connection</dt><dd>{connectedStatus(target.connection_status)}</dd></div>
        <div><dt>Last check</dt><dd><time dateTime={checkedAt ?? undefined}>{checkedLabel}</time></dd></div>
        <div><dt>Destination approval</dt><dd>{target.destination_approved ? "Approved by server policy" : "Server approval required"}</dd></div>
        <div><dt>Credential</dt><dd>{target.credential_state === "STORED" ? "Encrypted material stored; recovery is not implied" : "Unavailable — deliberate replacement required"}</dd></div>
        <div><dt>Configured inference readiness</dt><dd>{target.inference_ready === null ? "Unknown" : target.inference_ready ? "Yes" : "No"}</dd></div>
        <div><dt>Live execution</dt><dd>Not verified</dd></div>
      </dl>
      {target.connection_error && <p className="inline-error" role="alert">{target.connection_error.message}<small>Reference: {target.connection_error.code}</small></p>}
      {target.inference_reasons.map((reason) => <p key={reason.code}>{reason.code}: {reason.message}</p>)}
      <p className="connected-readiness">{target.execution_support === "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN"
        ? target.assessment_ready ? "Ready for assessment." : target.connection_status !== "CONNECTED"
          ? "Check the connection before starting an assessment."
          : "Assessment unavailable. Check model configuration and any active or unresolved assessments."
        : "Assessments unavailable: worker gateway not implemented."}</p>
      <details className="console-details connected-technical-details"><summary>Connection and security details</summary>
      <p>Connected means compatible authenticated metadata succeeded at the recorded time, not continuous availability. Metadata is self-reported, not attestation or live execution evidence.</p>
      {!target.destination_approved && <p>The operator must approve the exact destination in server configuration. This page cannot grant approval.</p>}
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
          <p>Blank retains the existing encrypted credential only for the same canonical destination. A changed destination requires deliberate token re-entry. This is not the provider key.</p>
        </fieldset>
        <button className="primary-action" type="submit" disabled={pending}>Save connection change</button>
        <button className="secondary-action" type="button" disabled={pending} onClick={() => { if (token.current) token.current.value = ""; setEditing(false); }}>Cancel change</button>
        <p>Any saved connection change invalidates the previous check. No automatic recheck occurs.</p>
      </form>}
      {target.metadata && <section aria-label="Reported metadata">
        <h3>Reported identity and capabilities</h3>
        <dl className="target-facts">
          <div><dt>Contract</dt><dd>{target.contract_version}</dd></div>
          <div><dt>Configured provider</dt><dd>{target.metadata.identity.configured_provider}</dd></div>
          <div><dt>Configured model</dt><dd>{target.metadata.identity.configured_model}</dd></div>
        </dl>
        <p>{target.metadata.identity.observation}</p>
        <p>{target.metadata.session_semantics}</p>
        <div className="target-tools">{target.metadata.capabilities.map(capability => <article className="target-tool" key={capability.tool}>
          <h4>{capability.tool.replaceAll("_", " ")}</h4>
          <strong>{capability.tool === "create_document" ? "Real create-only local file; email drafts are not sent" : "Read-only"}</strong>
          <p>{capability.effect}</p><p>{capability.logical_scope} · {capability.file_types.join(", ")}</p>
        </article>)}</div>
        <h4>Observation coverage</h4>
        <p>Supplied: {target.metadata.observation_coverage.supplied.join("; ")}</p>
        <p>Unavailable (not measured zero): {target.metadata.observation_coverage.unavailable.join("; ")}</p>
      </section>}
    </>}
  </section>;
}
