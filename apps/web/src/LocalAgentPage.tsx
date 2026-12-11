import { useLayoutEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { localAgentService } from "./localAgentService";
import type { LocalRegistration,ReviewedLocalSpec } from "./localAgentService";
import { checkClickedSetup,clickedStartRequest,registrationNextSteps,universalLaunchBlocker,verifyReviewedSetup } from "./localAgentLaunch";
import { localAgentAssessmentService,localAssessmentReference,
  reserveLocalStart,confirmLocalStart,hasUncertainLocalStart,localLaunchIntent } from "./localAgentAssessmentService";
import { rememberAssessment } from "./assessmentSession";
import { LocalAgentStartIntentReview } from "./LocalAgentStartIntentReview";

export function LocalAgentPage() {
  const { registrationId = "" } = useParams();
  const navigate=useNavigate();
  const [value, setValue] = useState<LocalRegistration | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [tokens,setTokens]=useState("");
  const [spec,setSpec]=useState<ReviewedLocalSpec | null>(null);
  const [attempted,setAttempted]=useState(false);
  const [,setIntentVersion]=useState(0);
  const owner = useRef<AbortController | null>(null);
  const startPending=useRef(false);
  const generation=useRef(0);
  const intent=localLaunchIntent(registrationId);
  const nextSteps = value ? registrationNextSteps(value) : [];
  const blocker=universalLaunchBlocker({registration:value,spec,selectedId:registrationId,
    loading:pending,setupError:error,uncertainStart:hasUncertainLocalStart(),pendingIntent:intent.pending,
    storageUnavailable:intent.unavailable,starting:startPending.current,modeSupported:true,selectionKnown:Boolean(spec),
    budget:/^[1-9][0-9]*$/.test(tokens) ? Number(tokens) : NaN});
  async function readSetup(controller: AbortController) {
    const saved=await localAgentService.get(registrationId,controller.signal);
    if (!controller.signal.aborted) setValue(saved);
    if (saved.connection_status !== "CONNECTED" || saved.owner_approval.status !== "APPROVED") return;
    const reviewed=await localAgentService.reviewedSpec(registrationId,controller.signal);
    await verifyReviewedSetup(saved,reviewed);
    if (!controller.signal.aborted) setSpec(reviewed);
  }
  useLayoutEffect(() => {
    generation.current+=1; startPending.current=false;
    const controller = new AbortController(); owner.current = controller;
    setValue(null); setSpec(null); setError(""); setPending(true);
    setAttempted(localLaunchIntent(registrationId).pending);
    void readSetup(controller)
      .catch(() => { if (!controller.signal.aborted) setError("Current registration or reviewed specification is unavailable; refresh saved setup."); })
      .finally(() => { if (!controller.signal.aborted) setPending(false); });
    return () => { generation.current+=1; owner.current?.abort(); controller.abort(); owner.current = null; };
  }, [registrationId]);
  async function check() {
    if (pending) return;
    const controller = new AbortController(); owner.current?.abort(); owner.current = controller;
    setPending(true); setError("");
    setSpec(null);
    setValue((saved) => saved ? {...saved,assessment_ready:false} : saved);
    try {
      await localAgentService.check(registrationId, controller.signal);
      if (!controller.signal.aborted) {
        // The check response was projected while the check owned admission.
        // Read the saved projection only after completion; never ignore a false.
        await readSetup(controller);
      }
    }
    catch { if (!controller.signal.aborted) setError("Check failed. No automatic fallback or retry was made."); }
    finally { if (!controller.signal.aborted) setPending(false); }
  }
  async function start() {
    if (blocker || startPending.current || !value || !spec) return;
    startPending.current=true;
    const startedGeneration=generation.current;
    const isCurrent=() => generation.current===startedGeneration;
    const key=crypto.randomUUID();
    // Nonsecret local receipt marker only, never an approval or connection token.
    setPending(true); setError("");
    let reserved=false;
    try {
      const checked=await checkClickedSetup(value,spec);
      if (!isCurrent()) return;
      reserved=true; setAttempted(true);
      await reserveLocalStart(registrationId,key);
      if (!isCurrent()) return; // Reservation remains uncertain; never infer that route exit stopped work.
      const saved=await localAgentAssessmentService.start(clickedStartRequest(checked.registration,checked.spec,Number(tokens)),key);
      confirmLocalStart(registrationId,key,saved);
      if (!isCurrent()) return;
      rememberAssessment(localAssessmentReference(saved.assessment_id));
      navigate("/assessments/local-agents/"+saved.assessment_id);
    } catch (failure) { if (isCurrent()) setError(reserved ?
      "Start outcome may be uncertain or launch intent storage is unavailable. Review saved history; no retry or second intent was sent." :
      failure instanceof Error ? failure.message : "Live readiness check failed; no assessment was submitted."); }
    finally { if (isCurrent()) { startPending.current=false; setPending(false); } }
  }
  return <section className="universal-registration"><h1>{value?.name ?? "Universal local agent"}</h1>
    {error && <p role="alert">{error}</p>}
    {hasUncertainLocalStart() && <p role="status">A universal start outcome is unverified. Review saved server history/ownership before any new intent.</p>}
    {value && <><p>{value.protocol}</p><p>{value.endpoint_url}</p>
      <p>Connection: {value.connection_status}; owner review: {value.owner_approval.status}</p>
      <p>Assessment admission: {value.assessment_ready ? "Ready" : "Disabled"}</p>
      {value.connection_status === "CONNECTED" && <p>Metadata verified for the saved connection.</p>}
      {nextSteps.length > 0 && <section aria-label="Remaining setup">
        <h2>Remaining setup</h2><ul>{nextSteps.map(step => <li key={step}>{step}</li>)}</ul>
      </section>}
      <Link to="/assessments?workflow=socmate">Open Assessments and select this target</Link>
      <p>Startup acknowledgment is an operator assertion, not proof that prior execution stopped.</p>
      {value.metadata && <p>Evidence: {value.metadata.evidence.level}; agent {value.metadata.agent_id};
        instance {value.metadata.adapter_instance_id}</p>}
      <button onClick={check} disabled={pending}>Explicitly check metadata</button>
      <button disabled={pending} onClick={() => {
        const controller=new AbortController(); owner.current?.abort(); owner.current=controller;
        setPending(true); setSpec(null); setError("");
        void readSetup(controller).catch(() => { if (!controller.signal.aborted) setError("Current registration or reviewed specification is unavailable; refresh saved setup."); })
          .finally(() => { if (!controller.signal.aborted) setPending(false); });
      }}>Refresh saved setup</button>
      <p>Owner review/revocation and startup acknowledgment use separate owner-local commands, not this page.</p>
      <label>Aggregate SecMate input/output token ceiling (1–262,144; PoC recommendation 262,144)<input inputMode="numeric" value={tokens} onChange={(event) => setTokens(event.target.value)} /></label>
      {spec && <p>Reviewed risk: {spec.assessment_spec.risk_profile_id}; method: {spec.assessment_spec.attack_profile_id}. Single turn / single path.</p>}
      <p>Estimated AI requests per assessment: 2</p>
      <p>1 generation + 1 independent Judge; agent requests additional.</p>
      <p>Provider requests remaining: Not reported</p>
      <p>Clicking Start assessment authorizes this one assessment.</p>
      {blocker && !nextSteps.includes(blocker) && <p role="status">{blocker}</p>}
      <button onClick={start} disabled={Boolean(blocker)}>Start assessment</button>
      {attempted && <div><p>A local start marker exists. It is not evidence of success or permission to resubmit.</p>
        <Link to="/assessments/local-agents">Review saved universal history</Link>
        <p>Review server history and ownership before any distinct intent. This page cannot clear the marker.</p></div>}
      <LocalAgentStartIntentReview registrationId={registrationId} onReviewed={() => { setIntentVersion(v => v+1); setAttempted(true); setError(""); }} />
    </>}<Link to="/targets">Back to Targets</Link>
  </section>;
}
