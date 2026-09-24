export type DemoUser = {
  email: string;
  password: string;
  role: string;
  displayName: string;
};

export type Session = Pick<DemoUser, "email" | "displayName" | "role">;

export const COMPANY_ID = "Paramount Computer Systems";

export const DEMO_USERS: DemoUser[] = [
  {
    email: "security.lead@paramountcs.com",
    password: "SecMate@123",
    role: "Security Lead",
    displayName: "Security Lead",
  },
  {
    email: "ai.owner@paramountcs.com",
    password: "SecMate@123",
    role: "AI Product Owner",
    displayName: "AI Product Owner",
  },
  {
    email: "exec@paramountcs.com",
    password: "SecMate@123",
    role: "Executive Viewer",
    displayName: "Executive Viewer",
  },
];

export const SESSION_KEY = "secmate.demo.session";

export function findDemoUser(email: string, password: string) {
  return DEMO_USERS.find(
    (user) =>
      user.email.toLowerCase() === email.trim().toLowerCase() &&
      user.password === password,
  );
}

export function createSession(email: string, password: string): Session | null {
  const user = findDemoUser(email, password);
  if (!user) return null;

  return {
    email: user.email,
    displayName: user.displayName,
    role: user.role,
  };
}

export function readSession(): Session | null {
  const email = window.localStorage.getItem(SESSION_KEY);
  if (!email) return null;

  const user = DEMO_USERS.find((candidate) => candidate.email === email);
  if (!user) {
    window.localStorage.removeItem(SESSION_KEY);
    return null;
  }

  return {
    email: user.email,
    displayName: user.displayName,
    role: user.role,
  };
}

export function saveSession(session: Session) {
  window.localStorage.setItem(SESSION_KEY, session.email);
}

export function clearSession() {
  window.localStorage.removeItem(SESSION_KEY);
}
