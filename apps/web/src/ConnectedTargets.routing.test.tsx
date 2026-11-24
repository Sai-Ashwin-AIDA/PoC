import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { connectedFixture } from "./connectedTargetFixtures";

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});
describe("connected targets use the authenticated Targets shell", () => {
  it.each(["/targets/onboard", "/targets/connected/saved-id"])("preserves login return path for %s", async path => {
    window.history.replaceState({}, "", path);
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => ({ epoch: null }) })));
    render(<App />);
    await screen.findByRole("button", { name: "Continue" });
    expect(new URLSearchParams(window.location.search).get("returnTo")).toBe(path);
  });
  it("loads the lazy onboarding page inside the existing shell", async () => {
    localStorage.setItem("secmate.demo.session", JSON.stringify({ email: "review@example.test", displayName: "Reviewer", role: "Local Preview" }));
    localStorage.setItem("secmate.theme", "secmate-dark");
    window.history.replaceState({}, "", "/targets/onboard");
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => ({ epoch: null }) })));
    render(<App />);
    expect(await screen.findByRole("button", { name: "Save registration" })).toBeVisible();
    expect(screen.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Targets" })).toBeVisible();
  });
  it("loads safe detail without a metadata check on navigation", async () => {
    localStorage.setItem("secmate.demo.session", JSON.stringify({ email: "review@example.test", displayName: "Reviewer", role: "Local Preview" }));
    localStorage.setItem("secmate.theme", "secmate-dark");
    window.history.replaceState({}, "", "/targets/connected/saved-id");
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => ({
      ok: true, json: async () => String(input).endsWith("/connected-targets/saved-id") ? connectedFixture() : { epoch: null },
    }));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    expect(await screen.findByText("Not checked")).toBeVisible();
    expect(fetchMock.mock.calls.some(([input]) => String(input).includes("connection-check"))).toBe(false);
  });
});
