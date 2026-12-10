import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { ConnectedTargetPage } from "./ConnectedTargetPage";
import { connectedFixture, universalMetadataFixture } from "./connectedTargetFixtures";
import { CONNECTED_TARGETS_CHANGED } from "./connectedTargetService";

const target = () => connectedFixture({ id: "connected-disposable", name: "Disposable renamed assistant", connection_revision: 7 });
function page() {
  return render(<MemoryRouter initialEntries={["/targets/connected/connected-disposable"]}><Routes>
    <Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} />
    <Route path="/targets" element={<h2>Refreshed Targets</h2>} />
  </Routes></MemoryRouter>);
}
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); window.localStorage.clear(); });

it("identifies the disposable target, defaults focus to cancel, traps focus, and cancels without deletion", async () => {
  const user = userEvent.setup();
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => target() }); vi.stubGlobal("fetch", fetch);
  page();
  const trigger = await screen.findByRole("button", { name: "Offboard target" });
  await user.click(trigger);
  const dialog = screen.getByRole("dialog", { name: "Offboard Disposable renamed assistant?" });
  expect(within(dialog).getByText(/Historical reports remain/)).toBeInTheDocument();
  expect(within(dialog).getByText(target().endpoint_url)).toBeInTheDocument();
  await waitFor(() => expect(within(dialog).getByRole("button", { name: "Cancel" })).toHaveFocus());
  await user.tab({ shift: true });
  expect(within(dialog).getByRole("button", { name: "Confirm offboarding" })).toHaveFocus();
  await user.keyboard("{Escape}");
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(trigger).toHaveFocus();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("sends one revision-guarded request despite duplicate clicks, locks dialog and invalidates selectors", async () => {
  const user = userEvent.setup();
  let finish!: (result: unknown) => void;
  const fetch = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => target() })
    .mockReturnValueOnce(new Promise(resolve => { finish = resolve; })); vi.stubGlobal("fetch", fetch);
  const changed = vi.fn(); window.addEventListener(CONNECTED_TARGETS_CHANGED, changed);
  page(); await user.click(await screen.findByRole("button", { name: "Offboard target" }));
  const confirm = screen.getByRole("button", { name: "Confirm offboarding" });
  fireEvent.click(confirm); fireEvent.click(confirm);
  expect(screen.getByRole("button", { name: "Working..." })).toBeDisabled();
  expect(screen.getByRole("status")).toHaveTextContent("Offboarding target…");
  expect(screen.queryByRole("button", { name: "Checking…" })).not.toBeInTheDocument();
  await user.keyboard("{Escape}"); expect(screen.getByRole("dialog")).toBeInTheDocument();
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls[1][1]).toMatchObject({ method: "DELETE", cache: "no-store",
    headers: { "X-SecMate-Local-Run": "confirmed" }, body: JSON.stringify({ expected_connection_revision: 7 }) });
  finish({ ok: true, status: 204 });
  expect(await screen.findByRole("heading", { name: "Refreshed Targets" })).toBeVisible();
  expect(changed).toHaveBeenCalledTimes(1);
  expect(JSON.stringify(window.localStorage)).not.toContain(target().endpoint_url);
  window.removeEventListener(CONNECTED_TARGETS_CHANGED, changed);
});

it.each(["REVISION_CONFLICT", "CONNECTION_EXECUTION_ACTIVE", "OFFBOARDING_INCOMPLETE"])("shows actionable %s and reconciles without repeating deletion", async code => {
  const user = userEvent.setup();
  const fetch = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => target() })
    .mockResolvedValueOnce({ ok: false, json: async () => ({ code, detail: "unsafe echoed text" }) })
    .mockResolvedValueOnce({ ok: true, json: async () => ({ ...target(), connection_revision: 8 }) });
  vi.stubGlobal("fetch", fetch); page();
  await user.click(await screen.findByRole("button", { name: "Offboard target" }));
  await user.click(screen.getByRole("button", { name: "Confirm offboarding" }));
  expect(await screen.findByRole("alert")).toHaveFocus();
  expect(screen.getByRole("alert")).not.toHaveTextContent("unsafe echoed text");
  expect(fetch.mock.calls.map(([, init]) => init.method)).toEqual(["GET", "DELETE", "GET"]);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

it("refreshes a stale detail on cross-tab invalidation without recreating it", async () => {
  const fetch = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => target() })
    .mockResolvedValue({ ok: false, json: async () => ({ code: "TARGET_NOT_FOUND" }) });
  vi.stubGlobal("fetch", fetch); page(); await screen.findByRole("button", { name: "Offboard target" });
  fireEvent(window, new StorageEvent("storage", { key: CONNECTED_TARGETS_CHANGED, newValue: "nonsecret-epoch" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Connected target not found.");
  expect(screen.queryByRole("button", { name: "Offboard target" })).not.toBeInTheDocument();
  expect(fetch.mock.calls.every(([, init]) => init.method === "GET")).toBe(true);
});

it("keeps configured identity distinct from unknown observations under collapsed diagnostics", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture({
    metadata: universalMetadataFixture(), contract_version: "secmate-agent-http-v2", profile_ready: false,
    readiness_reason: "Review the current policy.", inference_ready: true,
  }) }));
  page(); await screen.findByText("Token saved");
  expect(screen.queryByText("Live execution")).not.toBeInTheDocument();
  expect(screen.getByText("Model configured").parentElement).toHaveTextContent("Yes");
  expect(screen.getByText("Single turn")).toBeVisible();
  expect(screen.getByText("Connection revision").closest("details")).not.toHaveAttribute("open");
  expect(screen.getByText(/Observed provider: Not reported/).closest("details")).not.toHaveAttribute("open");
  expect(screen.getAllByText("Review the current policy.")).toHaveLength(1);
  expect(screen.queryByText(/worker gateway not implemented/i)).not.toBeInTheDocument();
});
