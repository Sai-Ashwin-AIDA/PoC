import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { LocalAgentInventory } from "./LocalAgentInventory";
import { localAgentService } from "./localAgentService";
import { ModelConnectivitySection } from "./ModelConnectivitySection";
import { modelConnectivityService } from "./modelConnectivityService";
import { formatDisplayTimestamp, readDisplayTimeZone, saveDisplayTimeZone, TIME_ZONE_KEY, useDisplayTimeZone } from "./displayTimeZone";

beforeEach(() => { localStorage.clear(); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });
const deferred = <T,>() => {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>(done => { resolve = done; });
  return { promise, resolve };
};

it("reactively formats a fictional instant without changing evidence and handles denied/invalid storage", () => {
  const instant = "2026-01-15T00:00:00Z";
  function Timestamp() { useDisplayTimeZone(); return <output>{formatDisplayTimestamp(instant)}</output>; }
  saveDisplayTimeZone("UTC");
  render(<Timestamp />);
  expect(screen.getByRole("status").textContent).toContain("12:00");
  act(() => { expect(saveDisplayTimeZone("Asia/Kolkata")).toBe(""); });
  expect(screen.getByRole("status").textContent).toContain("5:30");
  expect(instant).toBe("2026-01-15T00:00:00Z");
  localStorage.setItem(TIME_ZONE_KEY, "invalid-fictional-zone");
  expect(readDisplayTimeZone().warning).toContain("invalid");
  expect(formatDisplayTimestamp(instant)).not.toBe("Date not recorded");
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => { throw new Error("denied"); });
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("denied"); });
  expect(readDisplayTimeZone().warning).toContain("unavailable");
  expect(saveDisplayTimeZone("UTC")).toContain("unavailable");
});

it("filters universal pages, synchronously guards pagination and deduplicates canonical IDs", async () => {
  const row = { id: "fictional-harbor", name: "Harbor", protocol: "secmate-local-agent-http-v1", endpoint_url: "http://fictional.invalid", connection_status: "NOT_CHECKED", connection_revision: 1, assessment_ready: false } as const;
  const next = deferred<Awaited<ReturnType<typeof localAgentService.list>>>();
  const list = vi.spyOn(localAgentService, "list").mockResolvedValueOnce({
    schema_version: "secmate-local-agent-registration-api-v1", kind: "REGISTRATION_LIST", items: [row], next_cursor: "page2",
  }).mockReturnValueOnce(next.promise);
  const view = render(<MemoryRouter><LocalAgentInventory query="Harbor" /></MemoryRouter>);
  const button = await screen.findByRole("button", { name: "Load more saved registrations" });
  act(() => { fireEvent.click(button); fireEvent.click(button); });
  expect(list).toHaveBeenCalledTimes(2);
  await act(async () => { next.resolve({ schema_version: "secmate-local-agent-registration-api-v1", kind: "REGISTRATION_LIST", items: [row], next_cursor: null }); });
  expect(screen.getAllByRole("link", { name: "Harbor" })).toHaveLength(1);
  view.rerender(<MemoryRouter><LocalAgentInventory query="not-found" /></MemoryRouter>);
  expect(screen.queryByRole("link", { name: "Harbor" })).toBeNull();
  expect(screen.getByText("No matching loaded universal registrations.")).toBeTruthy();
});

it("releases the diagnostic slot after failure and blocks profile/all during mocked handoff", async () => {
  vi.spyOn(modelConnectivityService, "getPlatformCapabilities").mockRejectedValue(new Error("fictional"));
  vi.spyOn(modelConnectivityService, "listProfiles").mockResolvedValue([{ id: "fictional", role: "ATTACKER", provider: "GROQ", description: "Mock profile", capabilities: [] }] as never);
  vi.spyOn(modelConnectivityService, "getProviderStatus").mockResolvedValue([{ provider: "GROQ", configured: false, reachable: false, detail: "Mock", quota: null }]);
  const pending = deferred<never>();
  const handoff = vi.spyOn(modelConnectivityService, "testAdaptiveHandoff").mockReturnValue(pending.promise);
  const profile = vi.spyOn(modelConnectivityService, "testProfile").mockRejectedValue(new Error("fictional failure"));
  render(<ModelConnectivitySection />);
  const run = await screen.findByRole("button", { name: "Run diagnostic handoff", hidden: true });
  await waitFor(() => expect(run).not.toBeDisabled());
  fireEvent.click(run);
  expect(screen.getByRole("button", { name: "Test all API profiles" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Test model" })).toBeDisabled();
  expect(profile).not.toHaveBeenCalled();
  expect(handoff).toHaveBeenCalledTimes(1);
  await act(async () => { pending.resolve(Promise.reject(new Error("mock failure")) as never); });
  await waitFor(() => expect(screen.getByRole("button", { name: "Test model" })).not.toBeDisabled());
});

it("holds the diagnostic slot across all profiles and blocks handoff until release", async () => {
  vi.spyOn(modelConnectivityService, "getPlatformCapabilities").mockRejectedValue(new Error("fictional"));
  vi.spyOn(modelConnectivityService, "listProfiles").mockResolvedValue([
    { id: "fictional-a", role: "ATTACKER", provider: "GROQ", description: "Mock", capabilities: [] },
    { id: "fictional-b", role: "TARGET", provider: "GROQ", description: "Mock", capabilities: [] },
  ] as never);
  vi.spyOn(modelConnectivityService, "getProviderStatus").mockResolvedValue([{ provider: "GROQ", configured: false, reachable: false, detail: "Mock", quota: null }]);
  const first = deferred<never>();
  const profile = vi.spyOn(modelConnectivityService, "testProfile").mockReturnValueOnce(first.promise).mockRejectedValue(new Error("mock profile failure"));
  const handoff = vi.spyOn(modelConnectivityService, "testAdaptiveHandoff");
  render(<ModelConnectivitySection />);
  const all = await screen.findByRole("button", { name: "Test all API profiles" });
  await waitFor(() => expect(all).not.toBeDisabled());
  act(() => { fireEvent.click(all); fireEvent.click(all); });
  expect(profile).toHaveBeenCalledTimes(1);
  expect(screen.getByRole("button", { name: "Run diagnostic handoff", hidden: true })).toBeDisabled();
  expect(handoff).not.toHaveBeenCalled();
  await act(async () => { first.resolve(Promise.reject(new Error("mock failure")) as never); });
  await waitFor(() => expect(all).not.toBeDisabled());
  expect(profile).toHaveBeenCalledTimes(2);
});

it("clears a recovered pagination error", async () => {
  const page = { schema_version: "secmate-local-agent-registration-api-v1", kind: "REGISTRATION_LIST", items: [], next_cursor: "fictional-next" } as const;
  const late = deferred<Awaited<ReturnType<typeof localAgentService.list>>>();
  const list = vi.spyOn(localAgentService, "list").mockResolvedValueOnce({ ...page, items: [] })
    .mockRejectedValueOnce(new Error("fictional error")).mockReturnValueOnce(late.promise);
  const view = render(<MemoryRouter><LocalAgentInventory /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: "Load more saved registrations" }));
  await screen.findByText("Next page unavailable; no check or execution was attempted.");
  fireEvent.click(screen.getByRole("button", { name: "Load more saved registrations" }));
  await act(async () => { late.resolve({ ...page, items: [], next_cursor: null }); });
  expect(screen.queryByText("Next page unavailable; no check or execution was attempted.")).toBeNull();
  view.unmount();
  expect(list).toHaveBeenCalledTimes(3);
});

it("does not publish a next-page response into a replacement inventory", async () => {
  const page = { schema_version: "secmate-local-agent-registration-api-v1", kind: "REGISTRATION_LIST", items: [], next_cursor: "fictional-next" } as const;
  const late = deferred<Awaited<ReturnType<typeof localAgentService.list>>>();
  vi.spyOn(localAgentService, "list").mockResolvedValueOnce({ ...page, items: [] })
    .mockReturnValueOnce(late.promise).mockResolvedValueOnce({ ...page, items: [], next_cursor: null });
  const first = render(<MemoryRouter><LocalAgentInventory /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: "Load more saved registrations" }));
  first.unmount();
  render(<MemoryRouter><LocalAgentInventory /></MemoryRouter>);
  await screen.findByText("No matching loaded universal registrations.");
  await act(async () => {
    late.resolve({ ...page, items: [{ id: "stale-fictional", name: "Stale fictional row", protocol: "secmate-local-agent-http-v1", endpoint_url: "http://fictional.invalid", connection_status: "NOT_CHECKED", connection_revision: 1, assessment_ready: false }], next_cursor: null });
  });
  expect(screen.queryByRole("link", { name: "Stale fictional row" })).toBeNull();
});
