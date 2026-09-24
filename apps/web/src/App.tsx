import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import {
  BrowserRouter,
  Navigate,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import { clearSession, createSession, readSession, saveSession } from "./auth";
import type { Session } from "./auth";
import { dashboardService } from "./dashboardService";
import type { DashboardData, DateRange, Notification, SearchResult } from "./dashboardService";
import { LoginPage } from "./LoginPage";
import { AssessmentsPage, FindingsPage, ReportsPage, TargetsPage } from "./ModulePages";
import { platformService } from "./platformService";

type PageKey = "dashboard" | "targets" | "assessments" | "findings" | "reports";

const pageLabels: Record<PageKey, string> = {
  dashboard: "Executive Dashboard",
  targets: "Targets",
  assessments: "Assessments",
  findings: "Findings",
  reports: "Reports",
};

const pageDescriptions: Record<PageKey, string> = {
  dashboard: "Monitor Target risk, assessment coverage, and advisory outcomes.",
  targets: "Onboard and manage versioned AI-agent Target profiles.",
  assessments: "Plan and review controlled adversarial assessments.",
  findings: "Triage evidence-backed policy and security findings.",
  reports: "Export redacted assurance evidence for internal stakeholders.",
};

export function App() {
  return <BrowserRouter><AppRoutes /></BrowserRouter>;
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
      {(Object.keys(pageLabels) as PageKey[]).map((page) => (
        <Route
          key={page}
          path={`/${page}`}
          element={session ? <AuthenticatedRoute page={page} session={session} onLogout={logout} /> : <RequireLogin />}
        />
      ))}
      <Route path="*" element={<Navigate replace to={session ? "/dashboard" : "/login"} />} />
    </Routes>
  );
}

function LoginRoute({ session, onLogin }: { session: Session | null; onLogin: (email: string, password: string) => Session | null }) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const requestedPath = searchParams.get("returnTo");
  const returnTo = requestedPath?.startsWith("/") && !requestedPath.startsWith("//") ? requestedPath : "/dashboard";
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

function AuthenticatedRoute({ page, session, onLogout }: { page: PageKey; session: Session; onLogout: () => void }) {
  return <AuthenticatedShell activePage={page} session={session} onLogout={onLogout} />;
}

type IconName = PageKey | "bell" | "moon" | "sun" | "settings" | "search" | "arrow" | "shield" | "activity" | "check" | "close";

function AppIcon({ name, className = "" }: { name: IconName; className?: string }) {
  const paths: Record<IconName, ReactNode> = {
    dashboard: <><rect x="3" y="3" width="7" height="7" rx="2" /><rect x="14" y="3" width="7" height="7" rx="2" /><rect x="3" y="14" width="7" height="7" rx="2" /><rect x="14" y="14" width="7" height="7" rx="2" /></>,
    targets: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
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
    close: <path d="m6 6 12 12M18 6 6 18" />,
  };
  return <svg aria-hidden="true" className={className} fill="none" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><g stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8">{paths[name]}</g></svg>;
}

function AidaMark() {
  return (
    <svg aria-hidden="true" className="aida-mark" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
      <rect x="1" y="1" width="46" height="46" rx="14" fill="currentColor" opacity=".12" />
      <path d="M13 34 23.8 11 35 34M17.2 27h13.5" fill="none" stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="3.2" />
      <circle cx="24" cy="11" r="2.6" fill="currentColor" /><circle cx="13" cy="34" r="2.6" fill="currentColor" /><circle cx="35" cy="34" r="2.6" fill="currentColor" />
    </svg>
  );
}

function AuthenticatedShell({ activePage, session, onLogout }: { activePage: PageKey; session: Session; onLogout: () => void }) {
  const navigate = useNavigate();
  const pages = Object.keys(pageLabels) as PageKey[];
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const storedTheme = window.localStorage.getItem("secmate.theme");
    if (storedTheme === "light" || storedTheme === "dark") return storedTheme;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  });
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const initials = session.displayName.split(" ").map((part) => part[0]).join("").slice(0, 2);
  const unreadCount = notifications.filter((notification) => !notification.read).length;

  useEffect(() => {
    dashboardService.getNotifications().then(setNotifications);
  }, []);

  const toggleTheme = () => {
    const nextTheme = theme === "light" ? "dark" : "light";
    window.localStorage.setItem("secmate.theme", nextTheme);
    setTheme(nextTheme);
  };

  const openNotification = async (notification: Notification) => {
    await dashboardService.markNotificationRead(notification.id);
    setNotifications((current) => current.map((item) => item.id === notification.id ? { ...item, read: true } : item));
    setNotificationsOpen(false);
    navigate(notification.href);
  };

  return (
    <main className="app-shell" data-theme={theme}>
      <aside className="sidebar">
        <div className="mini-brand"><AidaMark /><div><strong>AIDA</strong><span>SecMate Console</span></div></div>
        <div className="workspace-label">Workspace</div>
        <nav aria-label="Primary navigation">
          {pages.map((page) => <NavLink key={page} to={`/${page}`}><AppIcon name={page} /><span>{pageLabels[page]}</span></NavLink>)}
        </nav>
        <div className="sidebar-footer">
          {settingsOpen && <div className="account-popover"><strong>Account settings</strong><span>{session.email}</span><span>Theme: {theme}</span><button className="reset-demo-button" type="button" onClick={async () => { await platformService.resetDemo(); window.location.reload(); }}>Reset demo data</button><button type="button" onClick={onLogout}>Sign out</button></div>}
          <div className="account-block">
            <div className="account-avatar">{initials}</div>
            <div className="account-copy"><strong>{session.displayName}</strong><span>{session.role}</span></div>
            <button aria-expanded={settingsOpen} aria-label="Open account settings" className="settings-button" type="button" onClick={() => setSettingsOpen((isOpen) => !isOpen)}><AppIcon name="settings" /></button>
          </div>
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="page-title"><span className="eyebrow">Paramount Computer Systems <i /> AIDA</span><h1>{pageLabels[activePage]}</h1><p>{pageDescriptions[activePage]}</p></div>
          <div className="topbar-actions">
            <button aria-label="Search Targets, Assessments, and Findings" className="utility-button" type="button" onClick={() => setSearchOpen(true)}><AppIcon name="search" /></button>
            <div className="panel-anchor">
              <button aria-expanded={notificationsOpen} aria-label={`Notifications, ${unreadCount} unread`} className="utility-button notification-button" type="button" onClick={() => setNotificationsOpen((open) => !open)}><AppIcon name="bell" />{unreadCount > 0 && <span>{unreadCount}</span>}</button>
              {notificationsOpen && <NotificationPanel notifications={notifications} onClose={() => setNotificationsOpen(false)} onOpen={openNotification} />}
            </div>
            <button aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`} aria-pressed={theme === "dark"} className="theme-toggle" type="button" onClick={toggleTheme}><AppIcon name="sun" /><span><i /></span><AppIcon name="moon" /></button>
            <button className="new-assessment-button" type="button" onClick={() => navigate("/assessments")}>New assessment <AppIcon name="arrow" /></button>
          </div>
        </header>

        {activePage === "dashboard" && <ExecutiveDashboard />}
        {activePage === "targets" && <TargetsPage />}
        {activePage === "assessments" && <AssessmentsPage />}
        {activePage === "findings" && <FindingsPage />}
        {activePage === "reports" && <ReportsPage />}
      </section>
      {searchOpen && <GlobalSearch onClose={() => setSearchOpen(false)} />}
    </main>
  );
}

function GlobalSearch({ onClose }: { onClose: () => void }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const timeout = window.setTimeout(async () => {
      setLoading(true);
      setResults(await dashboardService.search(query));
      setLoading(false);
    }, 180);
    return () => window.clearTimeout(timeout);
  }, [query]);

  const openResult = (result: SearchResult) => {
    onClose();
    navigate(result.href);
  };

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section aria-label="Global search" aria-modal="true" className="search-dialog" role="dialog" onMouseDown={(event) => event.stopPropagation()}>
        <div className="search-field"><AppIcon name="search" /><input autoFocus aria-label="Search" placeholder="Search Targets, Assessments, and Findings" value={query} onChange={(event) => setQuery(event.target.value)} /><button aria-label="Close search" type="button" onClick={onClose}><AppIcon name="close" /></button></div>
        <div className="search-results" aria-live="polite">
          {!query.trim() && <p>Start typing to search across the assurance workspace.</p>}
          {loading && <p>Searching...</p>}
          {!loading && query.trim() && results.length === 0 && <p>No matching records found.</p>}
          {!loading && results.map((result) => <button key={result.id} type="button" onClick={() => openResult(result)}><span>{result.type}</span><strong>{result.title}</strong><small>{result.description}</small></button>)}
        </div>
      </section>
    </div>
  );
}

function NotificationPanel({ notifications, onClose, onOpen }: { notifications: Notification[]; onClose: () => void; onOpen: (notification: Notification) => void }) {
  return (
    <section aria-label="Notifications" className="notification-panel">
      <header><div><strong>Notifications</strong><span>Assessment and Target activity</span></div><button aria-label="Close notifications" type="button" onClick={onClose}><AppIcon name="close" /></button></header>
      <div>{notifications.length === 0 ? <p className="panel-empty">No notifications.</p> : notifications.map((notification) => <button className={notification.read ? "read" : ""} key={notification.id} type="button" onClick={() => onOpen(notification)}><i /><span><strong>{notification.title}</strong><small>{notification.detail}</small><em>{notification.occurredAt}</em></span></button>)}</div>
    </section>
  );
}

function ExecutiveDashboard() {
  const navigate = useNavigate();
  const [range, setRange] = useState<DateRange>("30");
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    dashboardService.getDashboard(range)
      .then((nextData) => { if (active) setData(nextData); })
      .catch((reason: unknown) => { if (active) setError(reason instanceof Error ? reason.message : "Unable to load dashboard data."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [range, reloadKey]);

  if (loading && !data) return <DashboardLoading />;
  if (error && !data) return <DashboardError message={error} onRetry={() => setReloadKey((key) => key + 1)} />;
  if (!data) return null;

  const totalFindings = Object.values(data.severity).reduce((total, count) => total + count, 0);
  const metricIcons = { "open-risk": "findings", targets: "targets", "pass-rate": "check", "critical-findings": "shield" } as const;
  const pathFor = (values: number[], invert = false) => values.map((value, index) => {
    const x = values.length === 1 ? 0 : (index / (values.length - 1)) * 720;
    const normalized = invert ? value : 100 - value;
    const y = 18 + (normalized / 100) * 150;
    return `${index === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(" ");

  return (
    <section className="executive-dashboard" aria-busy={loading}>
      <div className="dashboard-toolbar">
        <div><span className={`live-indicator ${data.isStale ? "stale" : ""}`}><i /> {data.isStale ? "Stale snapshot" : "Current posture"}</span><span className="last-updated">Updated {data.isStale ? "outside freshness threshold" : "just now"}</span>{loading && <span className="refreshing-label">Refreshing...</span>}</div>
        <select aria-label="Dashboard time period" value={range} onChange={(event) => setRange(event.target.value as DateRange)}><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></select>
      </div>
      {error && <div className="inline-error" role="alert">Latest refresh failed. Showing the last available snapshot. <button type="button" onClick={() => setReloadKey((key) => key + 1)}>Retry</button></div>}

      <div className="metrics-grid">
        {data.metrics.map((metric) => <article className={`metric-card ${metric.tone}`} key={metric.id}><div className="metric-card-header"><span>{metric.label}</span><span className="metric-icon"><AppIcon name={metricIcons[metric.id]} /></span></div><strong>{metric.value}</strong><div className="metric-footer"><small>{metric.detail}</small><em>{metric.trend}</em></div></article>)}
      </div>

      <div className="insights-grid">
        <article className="dashboard-card trend-card">
          <div className="section-heading"><div><span>Risk trend</span><h2>Assessment posture</h2></div><div className="chart-legend"><span><i className="blue" /> Pass rate</span><span><i className="red" /> Open risk</span></div></div>
          {data.trend.length === 0 ? <DashboardCardEmpty title="No trend data" detail="Complete an assessment in this period to establish posture history." /> : <><div className="trend-summary"><strong>{data.metrics.find((metric) => metric.id === "pass-rate")?.value}</strong><span>Advisory assessment pass rate</span></div><svg className="trend-chart" role="img" aria-label="Assessment pass rate and open risk trend" viewBox="0 0 720 190" preserveAspectRatio="none"><path className="chart-gridline" d="M0 25H720M0 80H720M0 135H720M0 188H720" /><path className="chart-line pass-line" d={pathFor(data.trend.map((point) => point.passRate))} /><path className="chart-line risk-line" d={pathFor(data.trend.map((point) => point.openRisk), true)} /></svg><div className="chart-labels">{data.trend.map((point) => <span key={point.label}>{point.label}</span>)}</div></>}
        </article>

        <article className="dashboard-card severity-card">
          <div className="section-heading"><div><span>Open findings</span><h2>Severity mix</h2></div><button type="button" onClick={() => navigate("/findings")}>View all</button></div>
          {totalFindings === 0 ? <DashboardCardEmpty title="No open findings" detail="No findings were recorded for this period." /> : <div className="severity-content"><div className="severity-donut"><div><strong>{totalFindings}</strong><span>Total</span></div></div><div className="severity-list"><div><span><i className="critical-dot" />Critical</span><strong>{data.severity.CRITICAL}</strong></div><div><span><i className="high-dot" />High</span><strong>{data.severity.HIGH}</strong></div><div><span><i className="medium-dot" />Medium</span><strong>{data.severity.MEDIUM}</strong></div><div><span><i className="low-dot" />Low</span><strong>{data.severity.LOW}</strong></div></div></div>}
        </article>
      </div>

      <div className="operations-grid">
        <article className="dashboard-card risk-table-card">
          <div className="section-heading"><div><span>Priority queue</span><h2>Target risk overview</h2></div><button type="button" onClick={() => navigate("/targets")}>View targets <AppIcon name="arrow" /></button></div>
          {data.targets.length === 0 ? <DashboardCardEmpty title="No Targets in this period" detail="Onboard a Target to begin controlled assurance testing." /> : <div className="table-scroll"><table><thead><tr><th>Target</th><th>Owner</th><th>Risk</th><th>Findings</th><th>Last assessed</th><th>Advisory result</th></tr></thead><tbody>{data.targets.map((target) => <tr key={target.id}><td><strong>{target.name}</strong><span>{target.description}</span></td><td>{target.owner}</td><td><span className={`badge ${target.risk.toLowerCase()}`}>{target.risk}</span></td><td>{target.findings}</td><td>{target.lastAssessed}</td><td><span className={`gate ${target.status.toLowerCase().replace(" ", "-")}`}>{target.status}</span></td></tr>)}</tbody></table></div>}
        </article>

        <article className="dashboard-card activity-card">
          <div className="section-heading"><div><span>Audit feed</span><h2>Recent activity</h2></div><AppIcon name="activity" /></div>
          {data.activity.length === 0 ? <DashboardCardEmpty title="No recent activity" detail="Assessment and Target events will appear here." /> : <div className="activity-list">{data.activity.map((item) => <div key={item.id}><i className={`activity-status ${item.tone}`} /><p><strong>{item.title}</strong><span>{item.detail}</span><small>{item.occurredAt}</small></p></div>)}</div>}
          <button className="activity-link" type="button" onClick={() => navigate("/assessments")}>Open assessment history <AppIcon name="arrow" /></button>
        </article>
      </div>
    </section>
  );
}

function DashboardLoading() {
  return <section className="dashboard-state" aria-live="polite"><div className="loading-spinner" /><h2>Loading assurance posture</h2><p>Retrieving dashboard data from the mock service contract.</p></section>;
}

function DashboardError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return <section className="dashboard-state error-state" role="alert"><AppIcon name="shield" /><h2>Dashboard unavailable</h2><p>{message}</p><button type="button" onClick={onRetry}>Retry</button></section>;
}

function DashboardCardEmpty({ title, detail }: { title: string; detail: string }) {
  return <div className="card-empty"><strong>{title}</strong><span>{detail}</span></div>;
}
