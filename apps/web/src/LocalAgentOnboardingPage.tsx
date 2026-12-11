import { useRef, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LOCAL_PROTOCOL, localAgentService } from "./localAgentService";

export function LocalAgentOnboardingPage() {
  const navigate = useNavigate();
  const token = useRef<HTMLInputElement>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = new FormData(event.currentTarget);
    if (form.get("protocol")!==LOCAL_PROTOCOL) {
      setError("Choose the protocol explicitly before saving.");
      if (token.current) token.current.value="";
      return;
    }
    setPending(true); setError("");
    try {
      const saved = await localAgentService.create({protocol: LOCAL_PROTOCOL,
        name: String(form.get("name")), description: String(form.get("description") || "") || null,
        endpoint_url: String(form.get("endpoint")), connection_token: token.current?.value ?? ""});
      if (token.current) token.current.value="";
      navigate("/targets/local-agents/"+saved.id);
    } catch { setError("Save failed. Review the connection; no automatic retry was made."); }
    finally { if (token.current) token.current.value = ""; setPending(false); }
  }
  return <section className="universal-onboarding"><h1>Onboard universal local agent</h1>
    <p>Fresh registration only. Existing credentials, checks and approvals are never converted.</p>
    <form onSubmit={save}><label>Protocol<select name="protocol" required defaultValue="">
      <option value="" disabled>Choose explicitly</option><option value={LOCAL_PROTOCOL}>{LOCAL_PROTOCOL}</option>
    </select></label><label>Name<input name="name" maxLength={100} required /></label>
      <label>Canonical loopback base URL<input name="endpoint" required /></label>
      <p>Use an HTTP base URL with a numeric IPv4 loopback address, for example <code>http://127.0.0.1:7310</code>.
        Do not append the metadata route or include credentials, a query, or a fragment.</p>
      <p>The SecMate operator must allow the exact base URL in <code>SECMATE_TARGET_ALLOWED_DESTINATIONS</code>.
        Save first, then explicitly check metadata using the adapter’s bearer token.</p>
      <label>Description<input name="description" maxLength={1000} /></label>
      <label>Connection token<input ref={token} type="password" autoComplete="off" required /></label>
      <button disabled={pending}>Save only — no target traffic</button></form>
    {error && <p role="alert">{error}</p>}<Link to="/targets">Back to Targets</Link>
  </section>;
}
