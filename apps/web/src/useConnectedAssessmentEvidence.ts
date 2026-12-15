import { useEffect, useState } from "react";
import { connectedAssessmentService, type ConnectedAssessmentRun } from "./connectedAssessmentService";
import { parseConnectedAudit, type ConnectedAssessmentView } from "./connectedAssessmentProjection";

export function useConnectedAssessmentEvidence(id: string | null) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<{
    id: string | null; run: ConnectedAssessmentRun | null; view: ConnectedAssessmentView | null;
    loading: boolean; error: string;
  }>({ id, run: null, view: null, loading: Boolean(id), error: "" });
  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    let timer = 0, failures = 0;
    let lastRunActive = false;
    setState(previous => ({ ...(previous.id === id ? previous : { id, run: null, view: null }),
      loading: true, error: "" }));
    const load = async () => {
      let poll = false;
      try {
        let run = await connectedAssessmentService.get(id, controller.signal);
        if (controller.signal.aborted) return;
        if (run.run_id !== id) throw new Error("The assessment response does not match the requested run.");
        lastRunActive = ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status);
        // A terminal pre-submission failure has no audit. Discard its earlier
        // unsealed placeholder, but preserve sealed evidence from earlier paths.
        setState(previous => {
          const view = previous.view;
          const sealedEarlierEvidence = view?.run.capture_integrity === "COMPLETE_SEALED"
            || view?.critics.some(item => item.inputSha256 || item.reviewSha256 || item.failureSha256)
            || view?.run.paths?.some(path => path.capture_sha256 || path.judgment_sha256);
          return { ...previous, run, view: run.artifact_available || sealedEarlierEvidence ? view : null };
        });
        if (run.artifact_available) {
          const view = await parseConnectedAudit(run, await connectedAssessmentService.audit(id, controller.signal));
          if (controller.signal.aborted) return;
          // Keep the status endpoint's record authoritative for polling. During
          // publication the independently verified audit may represent an
          // earlier sealed path; replacing `run` with that snapshot can pin the
          // page to RUNNING after the campaign has already terminated.
          setState(previous => ({ ...previous, run, view }));
          if (view.run.status !== run.status || view.run.stage !== run.stage
              || view.run.completed_at !== run.completed_at
              || view.run.secmate_tokens_consumed !== run.secmate_tokens_consumed) {
            poll = true;
          }
        }
        failures = 0;
        poll = poll || lastRunActive;
        setState(previous => ({ ...previous, error: "" }));
      } catch (reason) {
        failures++;
        // Audit publication can race the status transition between paths.
        // Never abandon refresh while the latest status endpoint response says
        // the campaign is active; a later poll will reconcile the sealed audit.
        poll = lastRunActive || failures <= 3;
        if (!controller.signal.aborted) setState(previous => ({ ...previous,
          error: reason instanceof Error ? reason.message : "Connected evidence unavailable." }));
      } finally {
        if (!controller.signal.aborted) {
          setState(previous => ({ ...previous, loading: false }));
          if (poll) timer = window.setTimeout(() => void load(), failures ? Math.min(30000, 1000 * 2 ** Math.min(failures - 1, 5)) : 1000);
        }
      }
    };
    void load();
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [id, attempt]);
  return { ...(state.id === id ? state : { id, run: null, view: null, loading: Boolean(id), error: "" }),
    retry: () => setAttempt(value => value + 1) };
}
