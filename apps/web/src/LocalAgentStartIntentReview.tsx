import { useEffect,useRef,useState } from "react";
import { Link } from "react-router-dom";
import { localLaunchIntent,reviewLocalStart } from "./localAgentAssessmentService";
import { LOCAL_DEMO } from "./localDemo";

export function LocalAgentStartIntentReview({registrationId,onReviewed}: {
  registrationId: string; onReviewed: () => void;
}) {
  const [pending,setPending]=useState(false);
  const [error,setError]=useState("");
  const [reviewed,setReviewed]=useState(false);
  const owner=useRef<AbortController | null>(null);
  const locked=useRef(false);
  const intent=localLaunchIntent(registrationId);
  useEffect(() => {
    setPending(false); setError(""); setReviewed(false); locked.current=false;
    return () => { owner.current?.abort(); };
  },[registrationId]);
  async function review() {
    if (locked.current || intent.unavailable || intent.uncertain || !intent.key) return;
    locked.current=true;
    const controller=new AbortController(); owner.current=controller;
    setPending(true); setError("");
    try {
      await reviewLocalStart(registrationId,controller.signal);
      if (!controller.signal.aborted) { setReviewed(true); onReviewed(); }
    } catch {
      if (!controller.signal.aborted) setError("Prior intent could not be verified as terminal and settled with current ownership idle. The hold remains; no start or replay was sent.");
    } finally {
      if (!controller.signal.aborted) { locked.current=false; setPending(false); }
    }
  }
  if (!intent.key && !intent.unavailable) return null;
  if (LOCAL_DEMO && !intent.pending && !intent.uncertain && !intent.unavailable) return null;
  return <div className="universal-intent-review">
    <p>The original pending marker is retained. Review may allow configuration of a distinct new intent only; it does not authorize or submit an assessment.</p>
    <button disabled={pending || intent.unavailable || intent.uncertain || !intent.key} onClick={() => void review()}>
      {pending ? "Reviewing prior start intent…" : "Review prior terminal intent for a distinct assessment"}
    </button>
    {error && <p role="alert">{error}</p>}
    {reviewed && !intent.pending && !intent.uncertain && <p role="status">
      Prior terminal intent reviewed; original markers and accepted history remain retained. Clicking Start separately authorizes one new assessment.
      {" "}<Link to={"/assessments?workflow=socmate&intent=new&registration="+encodeURIComponent(registrationId)}>
        Configure a distinct new assessment
      </Link>
    </p>}
  </div>;
}
