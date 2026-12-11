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
    let timer = 0;
    setState(previous => ({ ...(previous.id === id ? previous : { id, run: null, view: null }),
      loading: true, error: "" }));
    const load = async () => {
      let poll = false;
      try {
        let run = await connectedAssessmentService.get(id, controller.signal);
        if (controller.signal.aborted) return;
        setState(previous => ({ ...previous, run }));
        if (run.artifact_available) {
          const view = await parseConnectedAudit(run, await connectedAssessmentService.audit(id, controller.signal));
          if (controller.signal.aborted) return;
          run = view.run;
          setState(previous => ({ ...previous, run, view }));
        }
        poll = ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status);
        setState(previous => ({ ...previous, error: "" }));
      } catch (reason) {
        poll = false; // Stop on read failure; only explicit saved-evidence refresh retries.
        if (!controller.signal.aborted) setState(previous => ({ ...previous,
          error: reason instanceof Error ? reason.message : "Connected evidence unavailable." }));
      } finally {
        if (!controller.signal.aborted) {
          setState(previous => ({ ...previous, loading: false }));
          if (poll) timer = window.setTimeout(() => void load(), 1000);
        }
      }
    };
    void load();
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [id, attempt]);
  return { ...(state.id === id ? state : { id, run: null, view: null, loading: Boolean(id), error: "" }),
    retry: () => setAttempt(value => value + 1) };
}
