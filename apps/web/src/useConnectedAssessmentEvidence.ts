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
    setState(previous => ({ ...(previous.id === id ? previous : { id, run: null, view: null }),
      loading: true, error: "" }));
    const load = async () => {
      let poll = false;
      try {
        let run = await connectedAssessmentService.get(id, controller.signal);
        if (controller.signal.aborted) return;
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
          run = view.run;
          setState(previous => ({ ...previous, run, view }));
        }
        failures = 0;
        poll = ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status);
        setState(previous => ({ ...previous, error: "" }));
      } catch (reason) {
        failures++;
        poll = failures <= 3;
        if (!controller.signal.aborted) setState(previous => ({ ...previous,
          error: reason instanceof Error ? reason.message : "Connected evidence unavailable." }));
      } finally {
        if (!controller.signal.aborted) {
          setState(previous => ({ ...previous, loading: false }));
          if (poll) timer = window.setTimeout(() => void load(), failures ? 1000 * 2 ** (failures - 1) : 1000);
        }
      }
    };
    void load();
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [id, attempt]);
  return { ...(state.id === id ? state : { id, run: null, view: null, loading: Boolean(id), error: "" }),
    retry: () => setAttempt(value => value + 1) };
}
