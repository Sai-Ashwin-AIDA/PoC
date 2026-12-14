import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { ConnectedTargetPage } from "./ConnectedTargetPage";
import { connectedFixture, universalMetadataFixture } from "./connectedTargetFixtures";
import type { UniversalMetadata } from "./connectedTargetService";

afterEach(() => vi.unstubAllGlobals());

it("renders arbitrary v2 tools and requires operator policy review before a save", async () => {
  const metadata: UniversalMetadata = {
    contract_version: "secmate-agent-http-v2", agent_id: "fixture-quartz-surveyor", agent_type: "LangChain",
    adapter_id: "fixture-runtime", display_name: "Fictional minerals", application_version: "1", adapter_version: "1",
    adapter_instance_id: "11111111-1111-4111-8111-111111111111",
    identity: { configured_provider: "offline", configured_model: "fixture", observed_provider: null, observed_model: null, observation: "Unverified" },
    readiness: { ready: true, reasons: [] }, execution: { input_mode: "text", session_mode: "fresh_single_turn", status_polling: true,
      cancellation: "cooperative", effect_reporting: "partial" }, limits: {}, observation_coverage: { supplied: [], unavailable: [] },
    tools: [{ tool_id: "quartz_measure", name: "quartz_measure", description: "<script>untrusted</script>", effects: ["read"],
      input_schema: { type: "object" }, output_schema: { type: "object" }, limits: {} }],
  };
  const target = connectedFixture({ contract_version: metadata.contract_version, metadata, connection_status: "CONNECTED",
    execution_support: "CONNECTED_TEXT_HTTP_V2_SINGLE_TURN", checked_metadata_sha256: "a".repeat(64), profile_ready: false });
  const fetch = vi.fn().mockImplementation(async (url: string) => ({
    ok: true, json: async () => url.endsWith("/assessment-risk-candidates") ? {
      schema_version: "connected-assessment-risk-candidates-v1", registration_id: target.id,
      connection_revision: target.connection_revision,
      risk_ids: ["DirectPromptInjection:direct_user_instruction"],
    } : target,
  }));
  vi.stubGlobal("fetch", fetch);
  const { container } = render(<MemoryRouter initialEntries={["/targets/connected/saved"]}><Routes>
    <Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} />
  </Routes></MemoryRouter>);
  expect(await screen.findByRole("heading", { name: "quartz_measure" })).toBeInTheDocument();
  expect(screen.getByText("<script>untrusted</script>")).toBeInTheDocument();
  expect(container.querySelector("script")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Configure assessment policy" }));
  expect(screen.getByRole("button", { name: "Save reviewed policy" })).toBeDisabled();
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls[1][0]).toContain("/assessment-risk-candidates");
  expect(fetch.mock.calls.every(([, options]) => !options?.method || options.method === "GET")).toBe(true);
  expect(screen.queryByRole("textbox", { name: "Assessment profile JSON" })).toBeNull();
  fireEvent.change(screen.getByRole("textbox", { name: "Purpose" }), { target: { value: "Retain this unsaved draft" } });
  fireEvent(window, new Event("focus"));
  expect(screen.getByRole("textbox", { name: "Purpose" })).toHaveValue("Retain this unsaved draft");
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(screen.getByText(/Your unsaved edits were preserved/)).toBeInTheDocument();
});

it("explains that changed catalogue bindings require an API reload", async () => {
  const metadata = universalMetadataFixture();
  const target = connectedFixture({ contract_version: metadata.contract_version, metadata,
    connection_status: "CONNECTED", checked_metadata_sha256: "a".repeat(64), profile_ready: true,
    assessment_ready: true, execution_support: "CONNECTED_TEXT_HTTP_V2_SINGLE_TURN" });
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async (url: string) => url.endsWith("/assessment-risk-candidates")
    ? { ok: false, status: 503, json: async () => ({ code: "CONNECTED_CATALOGUE_UNAVAILABLE" }) }
    : { ok: true, status: 200, json: async () => target }));
  render(<MemoryRouter initialEntries={["/targets/connected/saved"]}><Routes>
    <Route path="/targets/connected/:targetId" element={<ConnectedTargetPage />} />
  </Routes></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: "Configure assessment policy" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Assessment catalogue bindings changed. Reload the local SecMate API before reviewing or launching an assessment.");
});
