import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { COMPANY_ID } from "./auth";
import type { Session } from "./auth";

type LoginPageProps = {
  onLogin: (email: string, password: string, organization: string) => Session | null;
};

type IconProps = {
  children: ReactNode;
  className?: string;
  viewBox?: string;
};

function Icon({ children, className = "", viewBox = "0 0 24 24" }: IconProps) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox={viewBox}
      xmlns="http://www.w3.org/2000/svg"
    >
      {children}
    </svg>
  );
}

function ShieldLogo() {
  return (
    <Icon className="brand-shield" viewBox="0 0 54 64">
      <path d="M27 2 50 10v17c0 15.5-9.2 27.2-23 34C13.2 54.2 4 42.5 4 27V10L27 2Z" fill="rgba(0,145,255,.13)" stroke="#159bff" strokeWidth="3" />
      <path d="m27 10 15 5.1v12.2c0 10.4-5.8 18.8-15 24.4V10Z" fill="#087ff0" opacity=".75" />
      <path d="M27 10 12 15.1v12.2c0 10.4 5.8 18.8 15 24.4V10Z" fill="#159bff" opacity=".38" />
      <path d="M27 10 42 15.1v12.2c0 10.4-5.8 18.8-15 24.4-9.2-5.6-15-14-15-24.4V15.1L27 10Z" stroke="#42b8ff" strokeWidth="1.5" />
    </Icon>
  );
}

export function LoginPage({ onLogin }: LoginPageProps) {
  const [organization, setOrganization] = useState(COMPANY_ID);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");

    const normalizedEmail = email.trim();

    if (!normalizedEmail || !password) {
      setError("Enter your work email and password to continue.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      setError("Enter a valid work email address.");
      return;
    }

    if (!onLogin(normalizedEmail, password, organization)) {
      setError("The email or password you entered is incorrect.");
    }
  };

  const showUnavailableMessage = () => {
    setError("Enterprise SSO is not connected in this preview yet.");
  };

  return (
    <main className="login-screen">
      <section className="brand-section" aria-label="SecMate introduction">
        <div className="brand-lockup">
          <ShieldLogo />
          <div>
            <div className="brand-name">SecMate</div>
            <div className="brand-tagline">Secure AI. Trust What Runs.</div>
          </div>
        </div>

        <div className="environment-pills" aria-label="Environment status">
          <span className="status-pill"><span className="status-dot" />Production</span>
          <span className="gateway-pill">Enterprise Gateway</span>
        </div>

        <div className="hero-copy">
          <h1>
            Adversarial testing for
            <span>AI agents, built for enterprise.</span>
          </h1>
          <p>
            SecMate helps you identify vulnerabilities, validate guardrails,
            and ensure policy compliance before you deploy AI agents in production.
          </p>
        </div>
      </section>

      <section className="login-panel" aria-labelledby="login-heading">
        <a className="support-link" href="mailto:support@paramountcs.com">
          <Icon className="support-icon">
            <path d="M4 13v-1a8 8 0 0 1 16 0v1" stroke="currentColor" strokeLinecap="round" strokeWidth="1.8" />
            <path d="M5 12H4a2 2 0 0 0-2 2v3a2 2 0 0 0 2 2h2v-7H5Zm14 0h1a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-2v-7h1ZM18 19c-.5 1.3-1.6 2-3.2 2H13" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" />
          </Icon>
          <span>Need help? <strong>Contact support</strong></span>
        </a>

        <header className="login-heading">
          <h2 id="login-heading">Welcome back</h2>
          <p>Sign in to your SecMate account</p>
        </header>

        <form onSubmit={submit} className="login-form" noValidate>
          <label>
            <span>Organization</span>
            <div className="input-shell select-shell">
              <Icon className="field-icon">
                <path d="M4 21h16M6 21V7l6-4 6 4v14M9 10h1m4 0h1m-6 4h1m4 0h1m-6 4h1m4 0h1" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" />
              </Icon>
              <select value={organization} onChange={(event) => setOrganization(event.target.value)}>
                <option value={COMPANY_ID}>{COMPANY_ID}</option>
              </select>
            </div>
          </label>

          <label>
            <span>Work email</span>
            <div className="input-shell">
              <Icon className="field-icon">
                <rect x="3" y="5" width="18" height="14" rx="2" stroke="currentColor" strokeWidth="1.7" />
                <path d="m4 7 8 6 8-6" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" />
              </Icon>
              <input
                aria-invalid={Boolean(error)}
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@company.com"
                autoComplete="email"
              />
            </div>
          </label>

          <label>
            <span>Password</span>
            <div className="input-shell password-field">
              <Icon className="field-icon">
                <rect x="4" y="10" width="16" height="11" rx="2" stroke="currentColor" strokeWidth="1.7" />
                <path d="M8 10V7a4 4 0 0 1 8 0v3" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
              </Icon>
              <input
                aria-invalid={Boolean(error)}
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
              />
              <button
                aria-label={showPassword ? "Hide password" : "Show password"}
                className="password-toggle"
                type="button"
                onClick={() => setShowPassword((value) => !value)}
              >
                <Icon>
                  <path d="M2.5 12s3.5-5 9.5-5 9.5 5 9.5 5-3.5 5-9.5 5-9.5-5-9.5-5Z" stroke="currentColor" strokeLinejoin="round" strokeWidth="1.7" />
                  <circle cx="12" cy="12" r="2.5" stroke="currentColor" strokeWidth="1.7" />
                </Icon>
              </button>
            </div>
          </label>

          <a className="forgot-link" href="mailto:security-admin@paramountcs.com">Forgot password?</a>

          {error && <div className="form-error" role="alert">{error}</div>}

          <button className="primary-button" type="submit">Sign In</button>

          <div className="divider"><span>or</span></div>

          <button className="sso-button" type="button" onClick={showUnavailableMessage}>
            <Icon className="sso-icon">
              <path d="M4 21h16M6 21V7l6-4 6 4v14M9 10h1m4 0h1m-6 4h1m4 0h1m-6 4h1m4 0h1" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" />
            </Icon>
            <span className="sso-copy">
              <strong>Sign in with SSO</strong>
              <small>Recommended for enterprise organizations</small>
            </span>
          </button>
        </form>

        <p className="admin-note">New to SecMate? <a href="mailto:security-admin@paramountcs.com">Contact your administrator</a></p>
      </section>
    </main>
  );
}
