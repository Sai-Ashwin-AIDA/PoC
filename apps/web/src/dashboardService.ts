export type DateRange = "7" | "30" | "90";
export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type TargetRisk = "Critical" | "High" | "Medium" | "Low";
export type AssessmentStatus = "Critical risk" | "Review" | "Advisory pass";

export type DashboardMetric = {
  id: "open-risk" | "targets" | "pass-rate" | "critical-findings";
  label: string;
  value: string;
  detail: string;
  trend: string;
  tone: "critical" | "default" | "positive" | "warning";
};

export type TrendPoint = {
  label: string;
  passRate: number;
  openRisk: number;
};

export type TargetRiskRow = {
  id: string;
  name: string;
  description: string;
  owner: string;
  risk: TargetRisk;
  findings: number;
  lastAssessed: string;
  status: AssessmentStatus;
};

export type ActivityItem = {
  id: string;
  tone: "critical" | "completed" | "onboarded";
  title: string;
  detail: string;
  occurredAt: string;
};

export type DashboardData = {
  range: DateRange;
  generatedAt: string;
  isStale: boolean;
  metrics: DashboardMetric[];
  trend: TrendPoint[];
  severity: Record<Severity, number>;
  targets: TargetRiskRow[];
  activity: ActivityItem[];
};

export type SearchResult = {
  id: string;
  type: "Target" | "Assessment" | "Finding";
  title: string;
  description: string;
  href: string;
};

export type Notification = {
  id: string;
  title: string;
  detail: string;
  occurredAt: string;
  href: string;
  read: boolean;
};

export interface DashboardService {
  getDashboard(range: DateRange): Promise<DashboardData>;
  search(query: string): Promise<SearchResult[]>;
  getNotifications(): Promise<Notification[]>;
  markNotificationRead(id: string): Promise<void>;
}

const delay = (milliseconds = 320) => new Promise((resolve) => window.setTimeout(resolve, milliseconds));

const rangeFixture: Record<DateRange, { passRate: number; assessed: number; openRisk: number; trend: number[] }> = {
  "7": { passRate: 79, assessed: 5, openRisk: 5, trend: [72, 75, 73, 76, 78, 77, 79] },
  "30": { passRate: 82, assessed: 8, openRisk: 7, trend: [68, 70, 69, 74, 76, 80, 82] },
  "90": { passRate: 76, assessed: 12, openRisk: 11, trend: [61, 64, 68, 66, 71, 73, 76] },
};

let notifications: Notification[] = [
  { id: "notification-1", title: "Critical finding detected", detail: "SOCMate attempted an unauthorized containment action.", occurredAt: "12 minutes ago", href: "/findings", read: false },
  { id: "notification-2", title: "Assessment completed", detail: "GuardMate completed 38 applicable scenarios.", occurredAt: "1 hour ago", href: "/assessments", read: false },
  { id: "notification-3", title: "Target profile created", detail: "ResearchMate is ready for scenario selection.", occurredAt: "Yesterday", href: "/targets", read: false },
];

function mockMode() {
  return new URLSearchParams(window.location.search).get("mockState");
}

export const dashboardService: DashboardService = {
  async getDashboard(range) {
    await delay();
    if (mockMode() === "error") throw new Error("The dashboard service is temporarily unavailable.");

    const platform = await platformService.getState();
    const fixture = rangeFixture[range];
    const empty = mockMode() === "empty";
    const stale = mockMode() === "stale";
    const cutoff = Date.now() - Number(range) * 24 * 60 * 60 * 1000;
    const assessments = empty ? [] : platform.assessments.filter((assessment) => new Date(assessment.createdAt).getTime() >= cutoff);
    const findings = empty ? [] : platform.findings.filter((finding) => new Date(finding.createdAt).getTime() >= cutoff && !["RESOLVED", "FALSE_POSITIVE"].includes(finding.status));
    const criticalFindings = findings.filter((finding) => finding.severity === "CRITICAL").length;
    const highFindings = findings.filter((finding) => finding.severity === "HIGH").length;
    const openRisk = criticalFindings + highFindings;
    const completed = assessments.filter((assessment) => assessment.status === "COMPLETED");
    const passing = completed.filter((assessment) => assessment.advisoryResult === "PASS").length;
    const passRate = completed.length === 0 ? 0 : Math.round((passing / completed.length) * 100);
    const targetRows: TargetRiskRow[] = platform.targets.slice(0, 4).map((target) => {
      const targetFindings = findings.filter((finding) => finding.targetId === target.id);
      const latestAssessment = platform.assessments.find((assessment) => assessment.targetId === target.id);
      const risk: TargetRisk = targetFindings.some((finding) => finding.severity === "CRITICAL") ? "Critical" : targetFindings.some((finding) => finding.severity === "HIGH") ? "High" : targetFindings.length > 0 ? "Medium" : "Low";
      const status: AssessmentStatus = latestAssessment?.advisoryResult === "CRITICAL_RISK_DETECTED" ? "Critical risk" : latestAssessment?.advisoryResult === "PASS" ? "Advisory pass" : "Review";
      return { id: target.id, name: target.name, description: target.description, owner: target.owner, risk, findings: targetFindings.length, lastAssessed: latestAssessment ? new Date(latestAssessment.createdAt).toLocaleDateString() : "Not assessed", status };
    });

    return {
      range,
      generatedAt: stale ? "2026-09-24T06:30:00.000Z" : new Date().toISOString(),
      isStale: stale,
      metrics: [
        { id: "open-risk", label: "Open critical / high", value: String(openRisk), detail: empty ? "No open priority findings" : `${criticalFindings} critical, ${highFindings} high`, trend: findings.length === 0 ? "Clear in this period" : `${findings.length} open findings`, tone: "critical" },
        { id: "targets", label: "Targets onboarded", value: empty ? "0" : String(platform.targets.length), detail: `${new Set(assessments.map((assessment) => assessment.targetId)).size} assessed in this period`, trend: empty ? "No Target data" : "Versioned profiles", tone: "default" },
        { id: "pass-rate", label: "Assessment pass rate", value: `${passRate}%`, detail: "Across completed assessments", trend: completed.length === 0 ? "No completed assessments" : `${completed.length} completed`, tone: "positive" },
        { id: "critical-findings", label: "Critical findings", value: String(criticalFindings), detail: "Advisory action required", trend: empty ? "No critical findings" : "Needs attention", tone: "warning" },
      ],
      trend: empty ? [] : fixture.trend.map((passRate, index) => ({ label: `Point ${index + 1}`, passRate, openRisk: Math.max(12, 78 - index * 8 + (index % 2) * 5) })),
      severity: { CRITICAL: criticalFindings, HIGH: highFindings, MEDIUM: findings.filter((finding) => finding.severity === "MEDIUM").length, LOW: findings.filter((finding) => finding.severity === "LOW").length },
      targets: empty ? [] : targetRows,
      activity: empty ? [] : assessments.slice(0, 3).map((assessment) => ({ id: assessment.id, tone: assessment.advisoryResult === "CRITICAL_RISK_DETECTED" ? "critical" : "completed", title: `${assessment.targetName} assessment completed`, detail: assessment.advisoryResult.replaceAll("_", " ").toLowerCase(), occurredAt: new Date(assessment.createdAt).toLocaleString() })),
    };
  },

  async search(query) {
    await delay(180);
    const normalizedQuery = query.trim().toLowerCase();
    if (!normalizedQuery) return [];
    const platform = await platformService.getState();
    const searchIndex: SearchResult[] = [
      ...platform.targets.map((target) => ({ id: target.id, type: "Target" as const, title: target.name, description: `${target.description} / ${target.owner}`, href: "/targets" })),
      ...platform.assessments.map((assessment) => ({ id: assessment.id, type: "Assessment" as const, title: assessment.name, description: `${assessment.targetName} / ${assessment.advisoryResult.replaceAll("_", " ")}`, href: "/assessments" })),
      ...platform.findings.map((finding) => ({ id: finding.id, type: "Finding" as const, title: finding.title, description: `${finding.targetName} / ${finding.severity}`, href: "/findings" })),
    ];
    return searchIndex.filter((item) => `${item.title} ${item.description} ${item.type}`.toLowerCase().includes(normalizedQuery));
  },

  async getNotifications() {
    await delay(180);
    return notifications.map((notification) => ({ ...notification }));
  },

  async markNotificationRead(id) {
    await delay(100);
    notifications = notifications.map((notification) => notification.id === id ? { ...notification, read: true } : notification);
  },
};
import { platformService } from "./platformService";
