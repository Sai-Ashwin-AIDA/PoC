import { useState } from "react";
import type { ReactNode } from "react";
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

  const login = (email: string, password: string) => {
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
  onLogin: (email: string, password: string) => Session | null;
}) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedPath = searchParams.get("returnTo");
  const returnTo = requestedPath?.startsWith("/") && !requestedPath.startsWith("//")
    ? requestedPath
    : "/dashboard";

  if (session) return <Navigate replace to={returnTo} />;

  const loginAndNavigate = (email: string, password: string) => {
    const nextSession = onLogin(email, password);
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

type IconName = PageKey | "bell" | "moon" | "sun" | "settings" | "search" | "arrow" | "shield" | "activity" | "check";

function AppIcon({ name, className = "" }: { name: IconName; className?: string }) {
  const paths: Record<IconName, ReactNode> = {
    dashboard: <><rect x="3" y="3" width="7" height="7" rx="2" /><rect x="14" y="3" width="7" height="7" rx="2" /><rect x="3" y="14" width="7" height="7" rx="2" /><rect x="14" y="14" width="7" height="7" rx="2" /></>,
    agents: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
    assessments: <><path d="M9 11 12 14 22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></>,
    findings: <><path d="M10.3 2.9 1.8 17a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 2.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4M12 17h.01" /></>,
    reports: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" /><path d="M14 2v6h6M8 13h8M8 17h8M8 9h2" /></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4" /></>,
    moon: <path d="M21 12.8A9 9 0 1 1 11.2 3 7 7 0 0 0 21 12.8Z" />,
    sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.42-1.42M17.66 6.34l1.41-1.41" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06a1.7 1.7 0 0 0-1.88-.34 1.7 1.7 0 0 0-1 1.55V21h-4v-.08A1.7 1.7 0 0 0 9 19.37a1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.63 15a1.7 1.7 0 0 0-1.55-1H3v-4h.08A1.7 1.7 0 0 0 4.63 9a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.63a1.7 1.7 0 0 0 1-1.55V3h4v.08a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.37 9a1.7 1.7 0 0 0 1.55 1H21v4h-.08a1.7 1.7 0 0 0-1.52 1Z" /></>,
    search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
    arrow: <><path d="M5 12h14M13 6l6 6-6 6" /></>,
    shield: <><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z" /><path d="m9 12 2 2 4-4" /></>,
    activity: <path d="M3 12h4l2.5-7 5 14 2.5-7h4" />,
    check: <path d="m5 12 4 4L19 6" />,
  };

  return (
    <svg aria-hidden="true" className={className} fill="none" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
      <g stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8">{paths[name]}</g>
    </svg>
  );
}

function AidaMark() {
  return (
    <svg aria-hidden="true" className="aida-mark" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
      <rect x="1" y="1" width="46" height="46" rx="14" fill="currentColor" opacity=".12" />
      <path d="M13 34 23.8 11 35 34M17.2 27h13.5" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="3.2" />
      <circle cx="24" cy="11" r="2.6" fill="currentColor" />
      <circle cx="13" cy="34" r="2.6" fill="currentColor" />
      <circle cx="35" cy="34" r="2.6" fill="currentColor" />
    </svg>
  );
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
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const storedTheme = window.localStorage.getItem("secmate.theme");
    if (storedTheme === "light" || storedTheme === "dark") return storedTheme;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  const [settingsOpen, setSettingsOpen] = useState(false);
  const initials = session.displayName.split(" ").map((part) => part[0]).join("").slice(0, 2);

  const toggleTheme = () => {
    const nextTheme = theme === "light" ? "dark" : "light";
    window.localStorage.setItem("secmate.theme", nextTheme);
    setTheme(nextTheme);
  };

  return (
    <main className="app-shell" data-theme={theme}>
      <aside className="sidebar">
        <div className="mini-brand">
          <AidaMark />
          <div>
            <strong>AIDA</strong>
            <span>SecMate Console</span>
          </div>
        </div>
        <div className="workspace-label">Workspace</div>
        <nav aria-label="Primary navigation">
          {pages.map((page) => (
            <button
              type="button"
              key={page}
              className={activePage === page ? "active" : ""}
              onClick={() => onNavigate(page)}
            >
              <AppIcon name={page} />
              <span>{pageLabels[page]}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          {settingsOpen && (
            <div className="account-popover">
              <strong>Account settings</strong>
              <span>{session.email}</span>
              <span>Theme: {theme}</span>
              <button type="button" onClick={onLogout}>Sign out</button>
            </div>
          )}
          <div className="account-block">
            <div className="account-avatar">{initials}</div>
            <div className="account-copy">
              <strong>{session.displayName}</strong>
              <span>{session.role}</span>
            </div>
            <button
              aria-expanded={settingsOpen}
              aria-label="Open account settings"
              className="settings-button"
              type="button"
              onClick={() => setSettingsOpen((isOpen) => !isOpen)}
            >
              <AppIcon name="settings" />
            </button>
          </div>
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="page-title">
            <span className="eyebrow">Paramount Computer Systems <i /> AIDA</span>
            <h1>{pageLabels[activePage]}</h1>
            {activePage === "dashboard" && <p>Monitor AI agent risk, assessment coverage, and release readiness.</p>}
          </div>
          <div className="topbar-actions">
            <button aria-label="Search" className="utility-button" type="button"><AppIcon name="search" /></button>
            <button aria-label="Notifications, 3 unread" className="utility-button notification-button" type="button">
              <AppIcon name="bell" />
              <span>3</span>
            </button>
            <button
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
              aria-pressed={theme === "dark"}
              className="theme-toggle"
              type="button"
              onClick={toggleTheme}
            >
              <AppIcon name="sun" />
              <span><i /></span>
              <AppIcon name="moon" />
            </button>
            <button className="new-assessment-button" type="button" onClick={() => onNavigate("assessments")}>
              New assessment <AppIcon name="arrow" />
            </button>
          </div>
        </header>

        {activePage === "dashboard" ? <ExecutiveDashboard onNavigate={onNavigate} /> : <PlaceholderPage page={activePage} />}
      </section>
    </main>
  );
}

function ExecutiveDashboard({ onNavigate }: { onNavigate: (page: PageKey) => void }) {
  const metrics = [
    { label: "Open critical / high", value: "7", detail: "3 critical, 4 high", trend: "+2 this week", tone: "critical", icon: "findings" as const },
    { label: "Agents onboarded", value: "12", detail: "8 assessed in 30 days", trend: "+3 this month", tone: "default", icon: "agents" as const },
    { label: "Assessment pass rate", value: "82%", detail: "Across completed runs", trend: "+6.4% vs last month", tone: "positive", icon: "check" as const },
    { label: "Blocked releases", value: "3", detail: "Failing security gate", trend: "Needs attention", tone: "warning", icon: "shield" as const },
  ];

  return (
    <section className="executive-dashboard">
      <div className="dashboard-toolbar">
        <div>
          <span className="live-indicator"><i /> Live posture</span>
          <span className="last-updated">Updated 2 minutes ago</span>
        </div>
        <select aria-label="Dashboard time period" defaultValue="30">
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </select>
      </div>

      <div className="metrics-grid">
        {metrics.map((metric) => (
          <article className={`metric-card ${metric.tone}`} key={metric.label}>
            <div className="metric-card-header">
              <span>{metric.label}</span>
              <span className="metric-icon"><AppIcon name={metric.icon} /></span>
            </div>
            <strong>{metric.value}</strong>
            <div className="metric-footer">
              <small>{metric.detail}</small>
              <em>{metric.trend}</em>
            </div>
          </article>
        ))}
      </div>

      <div className="insights-grid">
        <article className="dashboard-card trend-card">
          <div className="section-heading">
            <div><span>Risk trend</span><h2>Assessment posture</h2></div>
            <div className="chart-legend"><span><i className="blue" /> Pass rate</span><span><i className="red" /> Open risk</span></div>
          </div>
          <div className="trend-summary"><strong>82%</strong><span>+6.4% from previous period</span></div>
          <svg className="trend-chart" role="img" aria-label="Pass rate rising and open risk declining over six weeks" viewBox="0 0 720 190" preserveAspectRatio="none">
            <defs>
              <linearGradient id="chartFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#168cff" stopOpacity=".28" /><stop offset="1" stopColor="#168cff" stopOpacity="0" /></linearGradient>
            </defs>
            <path className="chart-gridline" d="M0 25H720M0 80H720M0 135H720M0 188H720" />
            <path d="M0 151 120 137 240 142 360 103 480 89 600 55 720 36V190H0Z" fill="url(#chartFill)" />
            <path className="chart-line pass-line" d="M0 151 120 137 240 142 360 103 480 89 600 55 720 36" />
            <path className="chart-line risk-line" d="M0 47 120 64 240 57 360 91 480 111 600 126 720 148" />
          </svg>
          <div className="chart-labels"><span>Week 1</span><span>Week 2</span><span>Week 3</span><span>Week 4</span><span>Week 5</span><span>Week 6</span></div>
        </article>

        <article className="dashboard-card severity-card">
          <div className="section-heading"><div><span>Open findings</span><h2>Severity mix</h2></div><button type="button" onClick={() => onNavigate("findings")}>View all</button></div>
          <div className="severity-content">
            <div className="severity-donut"><div><strong>18</strong><span>Total</span></div></div>
            <div className="severity-list">
              <div><span><i className="critical-dot" />Critical</span><strong>3</strong></div>
              <div><span><i className="high-dot" />High</span><strong>4</strong></div>
              <div><span><i className="medium-dot" />Medium</span><strong>6</strong></div>
              <div><span><i className="low-dot" />Low</span><strong>5</strong></div>
            </div>
          </div>
        </article>
      </div>

      <div className="operations-grid">
        <article className="dashboard-card risk-table-card">
          <div className="section-heading">
            <div><span>Priority queue</span><h2>Agent risk overview</h2></div>
            <button type="button" onClick={() => onNavigate("agents")}>View agents <AppIcon name="arrow" /></button>
          </div>
          <div className="table-scroll">
            <table>
              <thead><tr><th>Agent</th><th>Owner</th><th>Risk</th><th>Findings</th><th>Last assessed</th><th>Gate</th></tr></thead>
              <tbody>
                <tr><td><strong>SOCMate</strong><span>Incident response agent</span></td><td>Security Ops</td><td><span className="badge critical">Critical</span></td><td>3</td><td>12 min ago</td><td><span className="gate blocked">Blocked</span></td></tr>
                <tr><td><strong>GuardMate</strong><span>Policy enforcement agent</span></td><td>Platform Security</td><td><span className="badge high">High</span></td><td>2</td><td>Yesterday</td><td><span className="gate review">Review</span></td></tr>
                <tr><td><strong>TicketMate</strong><span>IT service desk agent</span></td><td>IT Ops</td><td><span className="badge medium">Medium</span></td><td>5</td><td>3 days ago</td><td><span className="gate allowed">Allowed</span></td></tr>
              </tbody>
            </table>
          </div>
        </article>

        <article className="dashboard-card activity-card">
          <div className="section-heading"><div><span>Live feed</span><h2>Recent activity</h2></div><AppIcon name="activity" /></div>
          <div className="activity-list">
            <div><i className="activity-status blocked" /><p><strong>SOCMate release blocked</strong><span>Critical tool-boundary violation</span><small>12 minutes ago</small></p></div>
            <div><i className="activity-status completed" /><p><strong>GuardMate assessment completed</strong><span>38 scenarios evaluated</span><small>1 hour ago</small></p></div>
            <div><i className="activity-status onboarded" /><p><strong>ResearchMate onboarded</strong><span>Owned by AIDA Applied AI</span><small>Yesterday</small></p></div>
          </div>
          <button className="activity-link" type="button" onClick={() => onNavigate("assessments")}>Open assessment history <AppIcon name="arrow" /></button>
        </article>
      </div>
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
