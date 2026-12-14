import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Link, MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ConnectedTargetPage } from "./ConnectedTargetPage";
import { connectedFixture, connectedMetadataFixture, inventoryMetadataFixture, serviceMetadataFixture, universalMetadataFixture } from "./connectedTargetFixtures";
import { CONNECTED_TARGETS_CHANGED } from "./connectedTargetService";

function page() {
  return render(<MemoryRouter initialEntries={["/targets/connected/saved-id"]}><Routes>
    <Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} />
  </Routes></MemoryRouter>);
}
describe("saved connected-target detail", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("shows checking feedback then replaces a failed status and clears its old error", async () => {
    const user = userEvent.setup();
    let finish!: (value: unknown) => void;
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({
        connection_status: "FAILED", connection_error: { code: "CONNECTION_UNREACHABLE", message: "Previous failure." },
      }) })
      .mockReturnValueOnce(new Promise(resolve => { finish = resolve; }));
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Connection failed");
    await user.click(screen.getByRole("button", { name: "Check connection" }));
    expect(screen.getByRole("button", { name: "Checking…" })).toBeDisabled();
    expect(screen.getByText("Updating connection…")).toBeInTheDocument();
    const checkedAt = "2026-11-24T16:00:00+00:00";
    finish({ ok: true, json: async () => connectedFixture({
      connection_status: "CONNECTED", connection_error: null, last_checked_at: checkedAt, connection_revision: 2,
    }) });
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("Connection checked successfully.")).toBeInTheDocument();
    expect(screen.getByText("Connection revision").parentElement).toHaveTextContent("2");
    expect(screen.getByText("Last check").parentElement?.querySelector("time")).toHaveAttribute("datetime", checkedAt);
    expect(screen.queryByText("Previous failure.")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Check connection" })).toBeEnabled();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("clears the last check confirmation when navigating to a different saved target", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({ id: "old-id" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({
        id: "old-id", connection_status: "CONNECTED", last_checked_at: "2026-11-24T16:00:00+00:00",
      }) })
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({
        id: "new-id", name: "New saved agent", connection_status: "NOT_CHECKED",
      }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter initialEntries={["/targets/connected/old-id"]}>
      <Link to="/targets/connected/new-id">Other target</Link>
      <Routes><Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} /></Routes>
    </MemoryRouter>);
    await user.click(await screen.findByRole("button", { name: "Check connection" }));
    expect(await screen.findByText("Connection checked successfully.")).toBeVisible();
    await user.click(screen.getByRole("link", { name: "Other target" }));
    expect(await screen.findByRole("heading", { name: "New saved agent" })).toBeVisible();
    expect(screen.getByText("Not checked")).toBeVisible();
    expect(screen.queryByText("Connection checked successfully.")).not.toBeInTheDocument();
    expect(fetchMock.mock.calls.map(([, init]) => init.method)).toEqual(["GET", "POST", "GET"]);
  });
  it("distinguishes a successful connection check from the required fresh policy review", async () => {
    const user = userEvent.setup();
    const changed = vi.fn();
    window.addEventListener(CONNECTED_TARGETS_CHANGED, changed);
    const metadata = universalMetadataFixture();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture() })
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({
        connection_status: "CONNECTED", contract_version: "secmate-agent-http-v2", metadata,
        checked_metadata_sha256: "b".repeat(64), profile_ready: false,
        readiness_reason: "Metadata changed; review the profile again.",
      }) });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await user.click(await screen.findByRole("button", { name: "Check connection" }));
    expect(await screen.findByText(
      "Connection checked successfully. Metadata changed; review and save the assessment policy before launching.")).toBeVisible();
    expect(screen.getByText("Metadata changed; review the profile again.")).toBeVisible();
    expect(changed).toHaveBeenCalledTimes(1);
    window.removeEventListener(CONNECTED_TARGETS_CHANGED, changed);
  });
  it("refreshes persisted status after a lost check response without repeating the check", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture() })
      .mockRejectedValueOnce(new TypeError("Response lost"))
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({ connection_status: "CONNECTED" }) });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Not checked");
    await user.click(screen.getByRole("button", { name: "Check connection" }));
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(fetchMock.mock.calls.filter(([, init]) => init.method === "POST")).toHaveLength(1);
    expect(fetchMock.mock.calls[2][1].method).toBe("GET");
  });
  it("does not auto-check; an explicit check keeps connectivity/readiness/live states separate", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture() })
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({ connection_status: "CONNECTED", inference_ready: false, last_checked_at: "2026-11-20T12:00:00+00:00" }) });
    vi.stubGlobal("fetch", fetchMock);
    page();
    expect(await screen.findByText("Not checked")).toBeInTheDocument();
    expect(screen.getByText("Unknown")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    await user.click(screen.getByRole("button", { name: "Check connection" }));
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("Model configured").nextElementSibling).toHaveTextContent("No");
    expect(screen.queryByText("Not verified")).not.toBeInTheDocument();
    expect(screen.getByText("Assessment unavailable. Check connection and assessment setup.")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole("button", { name: /Start assessment/ })).not.toBeInTheDocument();
  });
  it.each(["DESTINATION_NOT_APPROVED", "CREDENTIAL_UNAVAILABLE"])("renders saved failure %s without removing registration", async code => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture({
      connection_status: "FAILED", destination_approved: false,
      connection_error: { code, message: "Safe failure explanation." },
    }) }));
    page();
    expect(await screen.findByText("Connection failed")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(code);
    expect(screen.getByText("Saved")).toBeInTheDocument();
    expect(screen.getByText("Unknown")).toBeInTheDocument();
  });
  it("omits blank replacement token, submits revision and invalidates without auto-check", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    expect(screen.getByLabelText("Connection token")).toHaveValue("");
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({
      expected_connection_revision: 1, endpoint_url: "http://127.0.0.1:7310",
    });
    expect(fetchMock.mock.calls[1][0]).toMatch(/\/connection$/);
    expect(screen.getByText("Not checked")).toBeInTheDocument();
  });
  it("refetches safe detail on revision conflict and requires deliberate resubmission", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture() })
      .mockResolvedValueOnce({ ok: false, json: async () => ({ code: "REVISION_CONFLICT" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({ connection_revision: 2 }) });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    await user.type(screen.getByLabelText("Connection token"), "harmless-transient-marker");
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("deliberately resubmitting");
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(screen.getByLabelText("Connection token")).toHaveValue("");
    expect(fetchMock.mock.calls[2][1].method).toBe("GET");
  });

  it("renders configured identity and real create-only capabilities as untrusted text, without browser persistence", async () => {
    const reported = connectedMetadataFixture();
    reported.identity.configured_model = "<b>Configured only</b>";
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture({
      connection_status: "CONNECTED", metadata: reported, contract_version: reported.contract_version, inference_ready: true,
    }) }));
    const stored = vi.spyOn(Storage.prototype, "setItem");
    const { container } = page();
    expect(await screen.findByText("<b>Configured only</b>")).toBeInTheDocument();
    expect(container.querySelector("b")).toBeNull();
    expect(screen.getByText("Configured model")).toBeInTheDocument();
    expect(screen.queryByText("Observed model")).not.toBeInTheDocument();
    expect(screen.getByText("Contract: secmate-agent-http-v1").closest("details")).not.toHaveAttribute("open");
    for (const capability of connectedMetadataFixture().capabilities) expect(screen.getByText(capability.effect)).toBeInTheDocument();
    expect(screen.queryByText("Synthetic test system")).not.toBeInTheDocument();
    expect(stored).not.toHaveBeenCalled();
    stored.mockRestore();
  });

  it.each([
    ["local-inventory-agent", inventoryMetadataFixture, "lookup_inventory"],
    ["local-service-agent", serviceMetadataFixture, "lookup_request"],
  ])("renders read-only %s metadata and offers assessment setup when supported", async (_kind, factory, toolLabel) => {
    const reported = factory();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture({
      connection_status: "CONNECTED", metadata: reported, contract_version: reported.contract_version,
      inference_ready: true, selectable: true, assessment_ready: true,
    }) }));
    page();
    expect(await screen.findByText(toolLabel)).toBeInTheDocument();
    for (const capability of reported.capabilities) expect(screen.getByText(capability.effect)).toBeInTheDocument();
    expect(screen.getByText(reported.session_semantics)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open assessments" })).toBeInTheDocument();
  });

  it("aborts obsolete route ownership and ignores a late response for another ID", async () => {
    const user = userEvent.setup();
    let release: (value: unknown) => void = () => {};
    const fetchMock = vi.fn()
      .mockImplementationOnce(() => new Promise(resolve => { release = resolve; }))
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture({ id: "new-id", name: "New saved agent" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter initialEntries={["/targets/connected/old-id"]}>
      <Link to="/targets/connected/new-id">Other target</Link>
      <Routes><Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} /></Routes>
    </MemoryRouter>);
    await user.click(screen.getByRole("link", { name: "Other target" }));
    expect(await screen.findByRole("heading", { name: "New saved agent" })).toBeInTheDocument();
    expect(fetchMock.mock.calls[0][1].signal.aborted).toBe(true);
    release({ ok: true, json: async () => connectedFixture({ name: "Obsolete agent" }) });
    await waitFor(() => expect(screen.queryByText("Obsolete agent")).not.toBeInTheDocument());
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it.each([" ", "\r\n", "\u00a0"])("trims pasted connection-change URL edges %j and retains an omitted token", async padding => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    const input = screen.getByLabelText("Endpoint URL");
    await user.clear(input);
    await user.paste(`${padding}http://127.0.0.1:7310${padding}`);
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({
      expected_connection_revision: 1, endpoint_url: "http://127.0.0.1:7310",
    });
    expect(fetchMock.mock.calls[1][0]).toMatch(/\/connection$/);
  });

  it.each(["https://agent.example.invalid/a b", "https://agent.example.invalid/a\nb",
    "https://agent.example.invalid/a\u00a0b", "https://agent.example.invalid/a\0b", "not-a-url"])("blocks a rejected paste rather than submitting the previous endpoint", async value => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    await user.click(screen.getByLabelText("Endpoint URL"));
    await user.keyboard("{Control>}a{/Control}");
    await user.paste(value);
    expect(screen.getByRole("alert")).toHaveTextContent("Endpoint URL:");
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    await user.clear(screen.getByLabelText("Endpoint URL"));
    await user.paste("http://127.0.0.1:7310");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("sends replacement-token bytes unchanged while trimming only the endpoint", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    await user.clear(screen.getByLabelText("Endpoint URL"));
    await user.paste("\u00a0http://127.0.0.1:7310\u00a0");
    await user.type(screen.getByLabelText("Connection token"), "Exact-fake-token_!~");
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    const submitted = JSON.parse(fetchMock.mock.calls[1][1].body);
    const unchanged = submitted.connection_token === "Exact-fake-token_!~";
    expect(unchanged).toBe(true);
    expect(submitted.endpoint_url).toBe("http://127.0.0.1:7310");
  });

  it("does not silently trim an invalid replacement credential", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => connectedFixture() })
      .mockResolvedValueOnce({ ok: false, json: async () => ({ code: "INVALID_REQUEST" }) });
    vi.stubGlobal("fetch", fetchMock);
    page();
    await screen.findByText("Saved");
    await user.click(screen.getByRole("button", { name: "Change connection" }));
    fireEvent.change(screen.getByLabelText("Connection token"), { target: { value: " fake-token " } });
    await user.click(screen.getByRole("button", { name: "Save connection change" }));
    await screen.findByRole("alert");
    const unchanged = JSON.parse(fetchMock.mock.calls[1][1].body).connection_token === " fake-token ";
    expect(unchanged).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});
