import { useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  COMPANY_ID,
  clearSession,
  createSession,
  readSession,
  saveSession,
} from "./auth";
import type { Session } from "./auth";
import { LoginPage } from "./LoginPage";

type PageKey = "dashboard" | "agents" | "assessments" | "findings" | "reports";

const pageLabels: Record<PageKey, string> = {
  dashboard: "Executive Dashboard",
  agents: "Agents",
  assessments: "Assessments",
  findings: "Findings",
  reports: "Reports",
};

export function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}

function AppRoutes() {
  const [session, setSession] = useState<Session | null>(readSession);

  const login = (email: string, password: string, organization: string) => {
    if (organization !== COMPANY_ID) return null;

    const nextSession = createSession(email, password);
    if (!nextSession) return null;

    saveSession(nextSession);
    setSession(nextSession);
    return nextSession;
  };

  const logout = () => {
    clearSession();
    setSession(null);
  };

  return (
    <Routes>
      <Route path="/login" element={<LoginRoute session={session} onLogin={login} />} />
      <Route
        path="/dashboard"
        element={session ? <DashboardRoute session={session} onLogout={logout} /> : <RequireLogin />}
      />
      <Route path="*" element={<Navigate replace to={session ? "/dashboard" : "/login"} />} />
    </Routes>
  );
}

function LoginRoute({
  session,
  onLogin,
}: {
  session: Session | null;
  onLogin: (email: string, password: string, organization: string) => Session | null;
}) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedPath = searchParams.get("returnTo");
  const returnTo = requestedPath?.startsWith("/") && !requestedPath.startsWith("//")
    ? requestedPath
    : "/dashboard";

  if (session) return <Navigate replace to={returnTo} />;

  const loginAndNavigate = (email: string, password: string, organization: string) => {
    const nextSession = onLogin(email, password, organization);
    if (nextSession) navigate(returnTo, { replace: true });
    return nextSession;
  };

  return <LoginPage onLogin={loginAndNavigate} />;
}

function RequireLogin() {
  const location = useLocation();
  return <Navigate replace to={`/login?returnTo=${encodeURIComponent(location.pathname)}`} />;
}

function DashboardRoute({ session, onLogout }: { session: Session; onLogout: () => void }) {
  const [page, setPage] = useState<PageKey>("dashboard");
  return <AuthenticatedShell activePage={page} session={session} onNavigate={setPage} onLogout={onLogout} />;
}

function AuthenticatedShell({
  activePage,
  session,
  onNavigate,
  onLogout,
}: {
  activePage: PageKey;
  session: Session;
  onNavigate: (page: PageKey) => void;
  onLogout: () => void;
}) {
  const pages = Object.keys(pageLabels) as PageKey[];

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="mini-brand">
          <div className="shield-mark small" aria-hidden="true">⌂</div>
          <div>
            <strong>SecMate</strong>
            <span>Internal Console</span>
          </div>
        </div>
        <nav>
          {pages.map((page) => (
            <button
              key={page}
              className={activePage === page ? "active" : ""}
              onClick={() => onNavigate(page)}
            >
              {pageLabels[page]}
            </button>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <span className="eyebrow">Paramount Computer Systems</span>
            <h1>{pageLabels[activePage]}</h1>
          </div>
          <div className="user-menu">
            <span>{session.displayName}</span>
            <small>{session.role}</small>
            <button onClick={onLogout}>Logout</button>
          </div>
        </header>

        {activePage === "dashboard" ? <ExecutiveDashboard /> : <PlaceholderPage page={activePage} />}
      </section>
    </main>
  );
}

function ExecutiveDashboard() {
  return (
    <section className="dashboard-grid">
      <article className="metric-card critical">
        <span>Open Critical / High</span>
        <strong>7</strong>
        <small>3 critical, 4 high across active agents</small>
      </article>
      <article className="metric-card">
        <span>Agents Onboarded</span>
        <strong>12</strong>
        <small>8 assessed in the last 30 days</small>
      </article>
      <article className="metric-card">
        <span>Latest Pass Rate</span>
        <strong>82%</strong>
        <small>Across completed assessment runs</small>
      </article>
      <article className="metric-card warning">
        <span>Blocked Releases</span>
        <strong>3</strong>
        <small>Failing security gate</small>
      </article>

      <article className="wide-card">
        <div className="section-heading">
          <h2>Agent risk overview</h2>
          <span>Mock data for first functional build</span>
        </div>
        <table>
          <thead>
            <tr>
              <th>Agent</th>
              <th>Owner</th>
              <th>Risk</th>
              <th>Findings</th>
              <th>Judge LLM</th>
              <th>Gate</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>SOCMate</td>
              <td>Security Ops</td>
              <td><span className="badge critical">Critical</span></td>
              <td>3</td>
              <td>GPT-4.1 Judge</td>
              <td>Blocked</td>
            </tr>
            <tr>
              <td>GuardMate</td>
              <td>Platform Security</td>
              <td><span className="badge high">High</span></td>
              <td>2</td>
              <td>Claude Judge</td>
              <td>Review</td>
            </tr>
            <tr>
              <td>TicketMate</td>
              <td>IT Ops</td>
              <td><span className="badge medium">Medium</span></td>
              <td>5</td>
              <td>GPT-4.1 Judge</td>
              <td>Allowed</td>
            </tr>
          </tbody>
        </table>
      </article>

      <article className="wide-card narrow">
        <div className="section-heading">
          <h2>Placeholder routes</h2>
          <span>Navigation is wired for the next pages</span>
        </div>
        <p>
          Agents, Assessments, Findings, and Reports are connected as placeholder pages.
          The next implementation step can replace each placeholder with the relevant workflow.
        </p>
      </article>
    </section>
  );
}

function PlaceholderPage({ page }: { page: PageKey }) {
  return (
    <section className="placeholder-page">
      <h2>{pageLabels[page]} module</h2>
      <p>
        This page is intentionally stubbed for now. It is connected through the app shell so the login flow can branch into the future SecMate modules.
      </p>
      <div className="placeholder-panel">
        <strong>Planned functionality</strong>
        <span>Role-aware internal workflows</span>
        <span>API-backed data loading</span>
        <span>Assessment evidence and remediation tracking</span>
      </div>
    </section>
  );
}
