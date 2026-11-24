import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TargetOnboardingPage } from "./TargetOnboardingPage";
import { connectedFixture } from "./connectedTargetFixtures";

function Destination() {
  const location = useLocation();
  return <output>{location.pathname} {JSON.stringify(location.state)}</output>;
}

describe("save-first onboarding", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("has only four fields; saves once, clears token, navigates without storage or target contact", async () => {
    const user = userEvent.setup();
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    const { container } = render(<MemoryRouter initialEntries={["/targets/onboard"]}><Routes>
      <Route path="/targets/onboard" element={<TargetOnboardingPage />} />
      <Route path="/targets/connected/:id" element={<Destination />} />
    </Routes></MemoryRouter>);
    expect(container.querySelectorAll("input,textarea")).toHaveLength(4);
    const token = screen.getByLabelText("Connection token") as HTMLInputElement;
    expect(token.type).toBe("password");
    expect(token.autocomplete).toBe("new-password");
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.type(screen.getByLabelText("Endpoint URL"), "https://agent.example.invalid/adapter");
    await user.type(token, "harmless-transient-marker");
    await user.click(screen.getByRole("button", { name: "Save registration" }));
    await screen.findByText(/\/targets\/connected\/connected-/);
    expect(token.value).toBe("");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/connected-targets");
    expect(fetchMock.mock.calls[0][1].method).toBe("POST");
    expect(setItem).not.toHaveBeenCalled();
    expect(container.textContent).not.toContain("harmless-transient-marker");
    setItem.mockRestore();
  });
  it("shows sanitized duplicate error and never retries automatically", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, json: async () => ({ code: "ENDPOINT_EXISTS", detail: "hostile-private-marker" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.type(screen.getByLabelText("Endpoint URL"), "https://agent.example.invalid");
    await user.type(screen.getByLabelText("Connection token"), "harmless-transient-marker");
    await user.click(screen.getByRole("button", { name: "Save registration" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("already registered");
    await waitFor(() => expect(screen.getByRole("alert")).toHaveFocus());
    expect(screen.getByRole("alert")).not.toHaveTextContent("hostile-private-marker");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
  it("aborts pending ownership and clears the input on unmount", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockReturnValue(new Promise(() => {}));
    vi.stubGlobal("fetch", fetchMock);
    const view = render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.type(screen.getByLabelText("Endpoint URL"), "https://agent.example.invalid");
    const token = screen.getByLabelText("Connection token") as HTMLInputElement;
    await user.type(token, "harmless-transient-marker");
    await user.dblClick(screen.getByRole("button", { name: "Save registration" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const signal = fetchMock.mock.calls[0][1].signal;
    view.unmount();
    expect(signal.aborted).toBe(true);
    expect(token.value).toBe("");
  });

  it.each([" ", "\r\n", "\u00a0"])("accepts a pasted URL with boundary whitespace %j without altering the token", async padding => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => connectedFixture() });
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.click(screen.getByLabelText("Endpoint URL"));
    await user.paste(`${padding}http://127.0.0.1:7310${padding}`);
    expect(screen.getByLabelText("Endpoint URL")).toHaveValue("http://127.0.0.1:7310");
    await user.type(screen.getByLabelText("Connection token"), "Exact-fake-token_!~");
    await user.click(screen.getByRole("button", { name: "Save registration" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const submitted = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(submitted.endpoint_url).toBe("http://127.0.0.1:7310");
    const unchanged = submitted.connection_token === "Exact-fake-token_!~";
    expect(unchanged).toBe(true);
  });

  it.each(["https://agent.example.invalid/a b", "https://agent.example.invalid/a\nb",
    "https://agent.example.invalid/a\u00a0b", "https://agent.example.invalid/a\0b", "not-a-url"])("rejects unsafe pasted input before native URL sanitization or a save", async value => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.type(screen.getByLabelText("Endpoint URL"), "http://127.0.0.1:7310");
    await user.type(screen.getByLabelText("Connection token"), "fake-token");
    const input = screen.getByLabelText("Endpoint URL");
    await user.click(input);
    await user.keyboard("{Control>}a{/Control}");
    await user.paste(value);
    expect(screen.getByRole("alert")).toHaveTextContent("Endpoint URL:");
    expect(input).toHaveAttribute("aria-invalid", "true");
    // The previous valid value must not be submitted after a rejected paste.
    await user.click(screen.getByRole("button", { name: "Save registration" }));
    expect(fetchMock).not.toHaveBeenCalled();
    await user.clear(input);
    await user.paste("http://127.0.0.1:7310");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("does not trim a token with boundary whitespace into a valid credential", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    await user.type(screen.getByLabelText("Target name"), "Harbor");
    await user.type(screen.getByLabelText("Endpoint URL"), "http://127.0.0.1:7310");
    fireEvent.change(screen.getByLabelText("Connection token"), { target: { value: " fake-token " } });
    await user.click(screen.getByRole("button", { name: "Save registration" }));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent("ASCII connection token without whitespace");
  });

  it("preserves URL case and base path when pasting at the cursor", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn());
    render(<MemoryRouter><TargetOnboardingPage /></MemoryRouter>);
    const input = screen.getByLabelText("Endpoint URL");
    await user.type(input, "https://AGENT.example.invalid/Case/");
    await user.paste("child");
    expect(input).toHaveValue("https://AGENT.example.invalid/Case/child");
  });
});
