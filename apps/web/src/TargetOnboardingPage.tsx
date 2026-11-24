import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ConnectedTargetError, connectedTargetService } from "./connectedTargetService";
import { ENDPOINT_INPUT_ERROR, pastedEndpointInput, prepareEndpointInput } from "./connectedTargetEndpointInput";

export function TargetOnboardingPage() {
  const navigate = useNavigate();
  const token = useRef<HTMLInputElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const errorElement = useRef<HTMLParagraphElement>(null);
  const pending = useRef<AbortController | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [endpointError, setEndpointError] = useState("");

  useEffect(() => {
    heading.current?.focus();
    const input = token.current;
    return () => { pending.current?.abort(); if (input) input.value = ""; };
  }, []);
  useEffect(() => { if (error) errorElement.current?.focus(); }, [error]);

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending.current) return;
    if (endpointError) return;
    const form = new FormData(event.currentTarget);
    let endpoint: string;
    try {
      endpoint = prepareEndpointInput(String(form.get("endpoint_url") ?? ""));
    } catch {
      setEndpointError(ENDPOINT_INPUT_ERROR);
      return;
    }
    const secret = token.current?.value ?? "";
    if (!String(form.get("name") ?? "").trim() || !/^[!-~]{1,4096}$/.test(secret)) {
      setError("Enter a target name and an ASCII connection token without whitespace.");
      return;
    }
    const controller = new AbortController();
    pending.current = controller;
    setSaving(true);
    setError("");
    try {
      const saved = await connectedTargetService.create({
        name: String(form.get("name")), endpoint_url: endpoint,
        connection_token: secret, description: String(form.get("description") ?? ""),
      }, controller.signal);
      if (controller.signal.aborted) return;
      if (token.current) token.current.value = "";
      navigate(`/targets/connected/${encodeURIComponent(saved.id)}`);
    } catch (reason) {
      if (!controller.signal.aborted) setError(reason instanceof ConnectedTargetError ? reason.message : "Registration could not be saved. Review Targets before deliberately resubmitting.");
    } finally {
      if (pending.current === controller) {
        pending.current = null;
        if (!controller.signal.aborted) setSaving(false);
      }
    }
  };

  return <section className="module-page connected-target-page">
    <Link to="/targets">Back to Targets</Link>
    <h2 ref={heading} tabIndex={-1}>Onboard target</h2>
    <p>Register an independently operated agent implementing secmate-agent-http-v1. Saving does not contact the agent or send a model request. Check the saved connection explicitly afterward.</p>
    <form className="connected-target-form" onSubmit={save}>
      <fieldset disabled={saving}>
        <label>Target name<input name="name" required maxLength={100} /></label>
        <label>Endpoint URL<input name="endpoint_url" type="url" required maxLength={2048} placeholder="https://agent.example.invalid/adapter"
          aria-invalid={Boolean(endpointError)} aria-describedby={endpointError ? "onboard-endpoint-error" : undefined}
          onChange={() => setEndpointError("")}
          onPaste={event => {
            try { event.currentTarget.value = pastedEndpointInput(event); setEndpointError(""); }
            catch { setEndpointError(ENDPOINT_INPUT_ERROR); }
          }}
          onBlur={event => {
            if (endpointError || !event.currentTarget.value) return;
            try { event.currentTarget.value = prepareEndpointInput(event.currentTarget.value); }
            catch { setEndpointError(ENDPOINT_INPUT_ERROR); }
          }} /></label>
        {endpointError && <p id="onboard-endpoint-error" className="inline-error" role="alert">{endpointError}</p>}
        <p>Enter the adapter base URL, not /v1/metadata. The server must explicitly approve the exact destination before checking it.</p>
        <label>Connection token<input name="connection_token" type="password" ref={token} required maxLength={4096} autoComplete="new-password" spellCheck={false} /></label>
        <p>Use the adapter connection token, not its provider API key. Stored tokens are write-only and are never returned to this page.</p>
        <label>Description<textarea name="description" maxLength={1000} /></label>
      </fieldset>
      {error && <p className="inline-error" role="alert" ref={errorElement} tabIndex={-1}>{error}</p>}
      {saving && <p role="status">Saving registration…</p>}
      <button className="primary-action" type="submit" disabled={saving}>Save registration</button>
    </form>
  </section>;
}
