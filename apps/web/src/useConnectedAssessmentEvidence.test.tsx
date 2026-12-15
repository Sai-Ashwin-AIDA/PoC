import { act, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { connectedRunFixture } from "./connectedAssessmentFixtures";
import { connectedAssessmentService } from "./connectedAssessmentService";
import { useConnectedAssessmentEvidence } from "./useConnectedAssessmentEvidence";

afterEach(() => { vi.restoreAllMocks(); vi.useRealTimers(); });

it("rejects a different run returned for the explicit requested identity", async () => {
  const run = connectedRunFixture();
  vi.spyOn(connectedAssessmentService, "get").mockResolvedValue({
    ...run, run_id: "connected-assessment-22222222-2222-4222-8222-222222222222",
  });
  const { result } = renderHook(() => useConnectedAssessmentEvidence(run.run_id));
  await act(async () => {});
  expect(result.current.run).toBeNull();
  expect(result.current.error).toContain("does not match");
});

it("continues status polling after repeated audit failures and retains terminal status", async () => {
  vi.useFakeTimers();
  const active = connectedRunFixture({ status: "RUNNING", stage: "PREFLIGHT", artifact_available: true });
  const terminal = { ...active, status: "FAILED" as const, stage: "FINISHED" as const };
  const get = vi.spyOn(connectedAssessmentService, "get").mockResolvedValue(active);
  vi.spyOn(connectedAssessmentService, "audit").mockRejectedValue(new Error("Publication unavailable"));
  const { result } = renderHook(() => useConnectedAssessmentEvidence(active.run_id));
  await act(async () => {});
  for (const delay of [1000, 2000, 4000, 8000]) {
    await act(async () => { await vi.advanceTimersByTimeAsync(delay); });
  }
  expect(get.mock.calls.length).toBeGreaterThan(4);
  expect(result.current.error).toBe("Publication unavailable");
  get.mockResolvedValue(terminal);
  await act(async () => { await vi.advanceTimersByTimeAsync(16000); });
  expect(result.current.run?.status).toBe("FAILED");
});

it("discards the prior run immediately when requested identity changes", async () => {
  const first = connectedRunFixture({ artifact_available: false });
  const second = { ...first, run_id: "connected-assessment-22222222-2222-4222-8222-222222222222" };
  vi.spyOn(connectedAssessmentService, "get").mockImplementation(async id => id === first.run_id ? first : second);
  const { result, rerender } = renderHook(({ id }) => useConnectedAssessmentEvidence(id), {
    initialProps: { id: first.run_id },
  });
  await act(async () => {});
  expect(result.current.run?.run_id).toBe(first.run_id);
  rerender({ id: second.run_id });
  expect(result.current.run).toBeNull();
  await act(async () => {});
  expect(result.current.run?.run_id).toBe(second.run_id);
});
