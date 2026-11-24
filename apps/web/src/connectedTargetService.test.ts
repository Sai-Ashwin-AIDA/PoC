import { afterEach, describe, expect, it, vi } from "vitest";
import { connectedTargetService } from "./connectedTargetService";

describe("connectedTargetService write-only boundary", () => {
  afterEach(() => { vi.unstubAllGlobals(); });
  it("uses encoded IDs, no-store, confirmation on POST only and exact bodies", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) });
    vi.stubGlobal("fetch", fetchMock);
    const controller = new AbortController();
    await connectedTargetService.list(controller.signal);
    await connectedTargetService.get("id/other", controller.signal);
    await connectedTargetService.create({ name: "Harbor", endpoint_url: "https://agent.example.invalid", connection_token: "harmless-transient-marker" });
    await connectedTargetService.checkConnection("id/other");
    await connectedTargetService.replaceConnection("id/other", { expected_connection_revision: 1, endpoint_url: "https://agent.example.invalid" });
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/connected-targets/id%2Fother");
    expect(fetchMock.mock.calls[3][0]).toBe("/api/v1/connected-targets/id%2Fother/connection-check");
    for (const [, init] of fetchMock.mock.calls) {
      expect(init.cache).toBe("no-store");
      expect(init.headers?.Authorization).toBeUndefined();
      if (init.method === "POST") expect(init.headers["X-SecMate-Local-Run"]).toBe("confirmed");
      else { expect(init.headers).toBeUndefined(); expect(init.body).toBeUndefined(); }
    }
    expect(fetchMock.mock.calls[3][1].body).toBeUndefined();
    expect(fetchMock.mock.calls[4][1].body).toBe(JSON.stringify({ expected_connection_revision: 1, endpoint_url: "https://agent.example.invalid" }));
  });
  it("never turns hostile response bodies, detail or network errors into displayed errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, json: async () => ({ code: "hostile-private-marker", detail: "hostile-private-marker" }) }));
    await expect(connectedTargetService.list()).rejects.not.toThrow("hostile-private-marker");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("hostile-private-marker")));
    await expect(connectedTargetService.list()).rejects.not.toThrow("hostile-private-marker");
  });
});
