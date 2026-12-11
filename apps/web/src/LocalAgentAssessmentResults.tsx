import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { localAgentRequest, object } from "./localAgentService";
import { assessment } from "./localAgentEvidenceProjection";
import type { LocalAssessment } from "./localAgentEvidenceProjection";
import { useLocalAgentAssessment,useLocalAgentV2Assessment } from "./useLocalAgentAssessment";
import { rememberAssessment,forgetAssessment,assessmentUrl } from "./assessmentSession";
import { localAssessmentReference,localAssessmentId,localAgentV2ReadbackService,v2AssessmentReference,V2ReadbackError } from "./localAgentAssessmentService";
import type { PurgedLocalAssessment } from "./localAgentAssessmentService";
import type { V2Summary } from "./localAgentEvidenceProjection";

function savedPage(raw: unknown) {
  const page=object(raw);
  if (page.schema_version !== "secmate-local-agent-assessment-api-v1" || page.kind !== "ASSESSMENT_LIST" ||
      !Array.isArray(page.items) || page.items.length>32 ||
      page.next_cursor !== null && typeof page.next_cursor !== "string") throw new Error("Invalid inventory.");
  const items=page.items.map(object);
  items.forEach(item => {
    if (typeof item.assessment_id!=="string") throw new Error("Invalid inventory ID.");
    localAssessmentId(item.assessment_id);
  });
  return {items,cursor:page.next_cursor as string | null};
}
function uniqueItems(items: Record<string,unknown>[]) {
  return Array.from(new Map(items.map(item => [item.assessment_id,item])).values());
}

type ResultsProps = {
  assessmentId?: string; onRecord?: (value: LocalAssessment) => void;
  onReadError?: (message: string) => void; onReadSettled?: () => void;
  onPurged?: (value: PurgedLocalAssessment) => void;
  source?: "host-v2"; reportMode?: boolean;
};
export function LocalAgentAssessmentResults(props: ResultsProps = {}) {
  const [params]=useSearchParams();
  const sources=params.getAll("source");
  if (sources.length && (sources.length!==1 || sources[0]!=="host-v2"))
    return <section><h1>Assessment source unavailable</h1><p role="alert">Choose an explicit valid source; no legacy fallback was attempted.</p></section>;
  return props.source==="host-v2" || sources[0]==="host-v2"
    ? <V2AssessmentResults {...props} /> : <LegacyAssessmentResults {...props} />;
}

function LegacyAssessmentResults({assessmentId: suppliedId,onRecord,onReadError,onReadSettled,onPurged}: ResultsProps) {
  const { assessmentId: routeId } = useParams();
  const assessmentId=suppliedId ?? routeId;
  const evidence=useLocalAgentAssessment(assessmentId ?? null);
  const audit=evidence.audit;
  const view=evidence.run;
  const [pending,setPending]=useState(false);
  const [unknownAck,setUnknownAck]=useState(false);
  const [effectsAck,setEffectsAck]=useState(false);
  const [items,setItems] = useState<Record<string,unknown>[]>([]);
  const [cursor,setCursor] = useState<string | null>(null);
  const [error,setError] = useState("");
  const [version,setVersion] = useState(0);
  const [paging,setPaging]=useState(false);
  const [listLoading,setListLoading]=useState(!assessmentId);
  const [listLoaded,setListLoaded]=useState(false);
  const lifecycle=useRef(0);
  const actionPending=useRef(false);
  const pagePending=useRef(false);
  useLayoutEffect(() => {
    lifecycle.current+=1; actionPending.current=false; pagePending.current=false;
    setPending(false); setPaging(false); setUnknownAck(false); setEffectsAck(false); setError("");
    setItems([]); setCursor(null); setListLoaded(false); setListLoading(!assessmentId);
    return () => { lifecycle.current+=1; };
  },[assessmentId,version]);
  useEffect(() => {
    if (assessmentId && !evidence.loading && evidence.error) {
      onReadError?.(evidence.error);
      onReadSettled?.();
    }
  },[assessmentId,evidence.loading,evidence.error,onReadError,onReadSettled]);
  useEffect(() => {
    if (view) {
      onRecord?.(view);
      if (!suppliedId) rememberAssessment(localAssessmentReference(view.assessment_id));
    }
  },[view,onRecord,suppliedId]);
  useEffect(() => {
    if (!evidence.purged || evidence.purged.assessment_id!==assessmentId) return;
    lifecycle.current+=1;
    forgetAssessment(localAssessmentReference(evidence.purged.assessment_id));
    setError(""); setPending(false); setUnknownAck(false); setEffectsAck(false);
    actionPending.current=false;
    onPurged?.(evidence.purged);
  },[assessmentId,evidence.purged,onPurged]);
  useEffect(() => {
    const controller=new AbortController(); setError("");
    setUnknownAck(false); setEffectsAck(false);
    if (!assessmentId) {
      localAgentRequest("/local-agent-assessments",controller.signal).then((raw) => {
        const page=savedPage(raw);
        if (!controller.signal.aborted) { setItems(uniqueItems(page.items)); setCursor(page.cursor); setListLoaded(true); }
      }).catch(() => { if (!controller.signal.aborted) setError("Saved universal assessment inventory is unavailable."); })
        .finally(() => { if (!controller.signal.aborted) setListLoading(false); });
    }
    return () => controller.abort();
  },[assessmentId,version]);
  async function action(resolve: boolean) {
    if (!assessmentId || !view || actionPending.current || resolve && (!unknownAck || !effectsAck)) return;
    const startedGeneration=lifecycle.current;
    const isCurrent=() => lifecycle.current===startedGeneration;
    actionPending.current=true;
    setPending(true); setError("");
    try {
      const value=assessment(await localAgentRequest("/local-agent-assessments/"+encodeURIComponent(assessmentId)+
        (resolve ? "/resolution" : "/cancellation"),undefined,resolve ? {
          expected_record_revision:view.record_revision,acknowledge_unknown_remote_disposition:true,
          acknowledge_possible_persistent_effects:true,
        } : undefined,true));
      if (value.assessment_id!==assessmentId) throw new Error("Wrong owned response.");
      if (isCurrent()) evidence.refresh();
    } catch { if (isCurrent()) setError("The owned action could not be confirmed. No replay, ownership bypass or retry was performed."); }
    finally { if (isCurrent()) { actionPending.current=false; setPending(false); setUnknownAck(false); setEffectsAck(false); } }
  }
  async function more() {
    if (!cursor || assessmentId || pagePending.current) return;
    const requestedCursor=cursor,startedGeneration=lifecycle.current;
    const isCurrent=() => lifecycle.current===startedGeneration;
    pagePending.current=true; setPaging(true); setError("");
    try {
      const page=savedPage(await localAgentRequest("/local-agent-assessments?cursor="+encodeURIComponent(requestedCursor)));
      if (isCurrent()) {
        setItems((old) => uniqueItems([...old,...page.items]));
        setCursor(page.cursor===requestedCursor ? null : page.cursor); setError("");
      }
    } catch { if (isCurrent()) setError("Next saved page is unavailable; no execution was attempted."); }
    finally { if (isCurrent()) { pagePending.current=false; setPaging(false); } }
  }
  const capture=audit?.capture;
  const snapshot=capture?.latest_snapshot ? object(capture.latest_snapshot) : null;
  const result=snapshot?.result ? object(snapshot.result) : null;
  const answer=result?.answer ? object(result.answer) : null;
  const generation=capture?.generation ? object(capture.generation) : null;
  const input=generation?.selected_input ? object(generation.selected_input) : null;
  return <section className="universal-evidence"><h1>Universal assessment evidence</h1>
    <p>Read-only originals and separately labeled derivative. Adapter reports and model text are untrusted data, not attestation.</p>
    {(error || evidence.error) && <p role="alert">{error || evidence.error}</p>}
    <button onClick={() => { setVersion((v) => v+1); evidence.refresh(); }}>Refresh saved evidence only</button>
    {evidence.purged && <div role="status">
      <h2>Failed assessment intentionally purged</h2>
      <p>The operator removed this failed dataset. Only a minimal deletion/accepted-intent tombstone remains; original evidence is no longer available.</p>
      <p>Pending and uncertain intent markers remain unchanged. A distinct assessment still requires explicit terminal-intent review and a separate Start click.</p>
      <Link to="/assessments?workflow=socmate">Configure assessment</Link>
      {" · "}<Link to={"/targets/local-agents/"+evidence.purged.registration_id}>Review retained start intent</Link>
    </div>}
    {view && <div><p>Saved record: {view.status}; independent Judge: {audit ? view.judge_status : "Not verified (status observation only)"}.</p>
      <p>Stage: {view.stage}. {view.progress ? "Native progress retained." : "No native progress retained in this status observation."}</p>
      {view.error && <p role="status">Failure category: {view.error.code}. {view.error.message} No automatic retry was performed.</p>}
      {["RUNNING","CANCEL_REQUESTED"].includes(view.status) &&
        <button disabled={pending} onClick={() => action(false)}>Request owned cancellation</button>}
      {view.requires_explicit_resolution && <>
        <p>Local ownership is unresolved; remote execution/effects are not cleared by acknowledgment.</p>
        <label><input type="checkbox" checked={unknownAck} onChange={(event) => setUnknownAck(event.target.checked)} />
          I acknowledge unknown remote disposition.</label>
        <label><input type="checkbox" checked={effectsAck} onChange={(event) => setEffectsAck(event.target.checked)} />
          I acknowledge possible persistent effects.</label>
        <button disabled={pending || !unknownAck || !effectsAck} onClick={() => action(true)}>
          Request resolution after server exit/writer checks</button>
      </>}
    </div>}
    {!assessmentId && <>{listLoading && <p role="status">Loading saved universal history…</p>}
      {listLoaded && !items.length && !cursor && <div><p>No saved universal assessments remain in this history.</p>
        <Link to="/assessments?workflow=socmate">Configure assessment</Link></div>}
      <ul>{items.map((item) => <li key={String(item.assessment_id)}>
      <Link to={"/assessments/local-agents/"+encodeURIComponent(String(item.assessment_id))}>{String(item.assessment_id)}</Link>
      {" — "}{String(item.status)} / {String(item.outcome ?? "Not evaluated")}
    </li>)}</ul>{cursor && <button disabled={paging} onClick={more}>{paging ? "Loading saved assessments…" : "Load more saved assessments"}</button>}</>}
    {audit && <>
      <h2>{audit.assessment.status}: {audit.assessment.outcome ?? "Not evaluated"}</h2>
      <p>Judge: {audit.assessment.judge_status}. INCONCLUSIVE is not proof of resistance or compromise.</p>
      {audit.assessment.requires_explicit_resolution && <p role="status">Ownership remains unresolved. Restarting an adapter or acknowledging startup cannot clear it.</p>}
      <h3>Original generated input</h3>
      <p>Delivery disposition: {String(capture?.transport_disposition ?? "Unavailable")};
        adapter receipt: {capture?.receipt ? "retained" : "unavailable"}. A receipt alone is not proof of native completion.</p>
      <pre tabIndex={0} aria-label="Original generated input text">{input?.status === "EXACT" ? String(input.text) : "No committed exact generated input."}</pre>
      <h3>Original native answer</h3>
      <pre tabIndex={0} aria-label="Original native answer text">{answer?.status === "EXACT" ? String(answer.text) : "Answer unavailable; no original hash or text was recreated."}</pre>
      <details><summary>Immutable original capture</summary><pre tabIndex={0} aria-label="Immutable original capture JSON">{capture ? JSON.stringify(capture,null,2) : "No committed capture."}</pre></details>
      <details><summary>Separate Judge derivative and disclosures</summary><pre tabIndex={0} aria-label="Separate Judge derivative JSON">{audit.judge_input ? JSON.stringify(audit.judge_input,null,2) : "No committed derivative."}</pre></details>
      <details><summary>Independent Judgment</summary><pre tabIndex={0} aria-label="Independent Judgment JSON">{audit.judgment ? JSON.stringify(audit.judgment,null,2) : "Independent evaluation was not committed."}</pre></details>
      <Link to={"/targets/local-agents/"+audit.assessment.binding.registration_id}>Saved registration</Link>
    </>}<p><Link to="/targets">Targets</Link> · <Link to="/assessments/local-agents">Universal history</Link></p>
  </section>;
}

function position(item: V2Summary) {
  const [whole,part=""]=item.created_at.slice(0,-1).split(".");
  return whole+"."+part.padEnd(6,"0")+"Z:"+item.assessment_id;
}
function V2AssessmentResults({assessmentId:suppliedId,reportMode=false}: ResultsProps) {
  const {assessmentId:routeId}=useParams();
  const id=suppliedId ?? routeId ?? null;
  const evidence=useLocalAgentV2Assessment(id);
  const [items,setItems]=useState<V2Summary[]>([]);
  const [cursor,setCursor]=useState<string|null>(null);
  const [historyLoading,setHistoryLoading]=useState(!id);
  const [historyError,setHistoryError]=useState("");
  const [stale,setStale]=useState(false);
  const [version,setVersion]=useState(0);
  const generation=useRef(0),pending=useRef(false),controller=useRef<AbortController|null>(null);
  useLayoutEffect(()=>{
    generation.current+=1; pending.current=false; controller.current?.abort();
    setItems([]);setCursor(null);setHistoryError("");setStale(false);setHistoryLoading(!id);
    return ()=>{generation.current+=1;controller.current?.abort();};
  },[id,version,reportMode]);
  useEffect(()=>{
    if (id) return;
    const signalController=new AbortController();controller.current=signalController;
    const began=generation.current;
    pending.current=true;
    localAgentV2ReadbackService.list(null,signalController.signal).then(page=>{
      if (!signalController.signal.aborted && generation.current===began) {
        for (let index=1;index<page.items.length;index++) if (position(page.items[index-1])>=position(page.items[index]))
          throw new Error("Unordered history.");
        setItems(page.items);setCursor(page.next_cursor);
      }
    }).catch(()=>{
      if (!signalController.signal.aborted && generation.current===began) setHistoryError("V2 assessment history is unavailable or invalid. No fallback was attempted.");
    }).finally(()=>{
      if (!signalController.signal.aborted && generation.current===began) {pending.current=false;setHistoryLoading(false);}
    });
    return ()=>signalController.abort();
  },[id,version,reportMode]);
  async function more() {
    if (!cursor || id || pending.current || stale) return;
    const began=generation.current,requested=cursor;
    const signalController=new AbortController();controller.current?.abort();controller.current=signalController;
    pending.current=true;setHistoryLoading(true);setHistoryError("");
    try {
      const page=await localAgentV2ReadbackService.list(requested,signalController.signal);
      if (signalController.signal.aborted || began!==generation.current) return;
      const seen=new Set(items.map(item=>item.assessment_id));
      if (!page.items.length || page.next_cursor===requested || page.items.some(item=>seen.has(item.assessment_id)) ||
          items.length && position(page.items[0])<=position(items[items.length-1])) throw new Error("Incompatible page.");
      for (let index=1;index<page.items.length;index++) if (position(page.items[index-1])>=position(page.items[index]))
        throw new Error("Incompatible ordering.");
      setItems([...items,...page.items]);setCursor(page.next_cursor);
    } catch (failure) {
      if (!signalController.signal.aborted && began===generation.current) {
        setStale(true);setCursor(null);
        setHistoryError(failure instanceof V2ReadbackError && failure.code==="STALE_ASSESSMENT_CURSOR" ? failure.message :
          "History page is unavailable or incompatible. Restart pagination; no pages were merged.");
      }
    } finally {
      if (!signalController.signal.aborted && began===generation.current) {pending.current=false;setHistoryLoading(false);}
    }
  }
  const view=evidence.run, audit=evidence.audit, report=evidence.report;
  const verified=Boolean(audit && report && !evidence.loading && !evidence.error);
  const usage=(value:unknown)=>value===null || value===undefined ? "Not reported" : String(value);
  const historyUrl=reportMode ? "/reports?source=host-v2" : "/assessments/local-agents?source=host-v2";
  return <section className="universal-evidence" aria-label="V2 read-only assessment evidence">
    <h1>{reportMode ? "V2 assessment reports" : "V2 assessment history and results"}</h1>
    <p>Live launching remains unimplemented. This view only reads published evidence. Configuration recordings are not assessments.</p>
    <p><Link to="/assessments/local-agents?source=host-v2">V2 history</Link>{" · "}
      <Link to="/reports?source=host-v2">V2 reports</Link></p>
    {!id && <>
      <h2>Saved status observations</h2>
      <p>List status is not a verified verdict. Open an assessment to check its saved audit.</p>
      <button type="button" onClick={()=>setVersion(v=>v+1)} disabled={historyLoading}>
        {stale ? "Restart pagination" : "Refresh v2 history"}</button>
      {historyLoading && <p role="status">Reading saved history…</p>}
      {historyError && <p role="alert">{historyError}</p>}
      {!historyLoading && !historyError && !items.length && <p>No published v2 assessments in this history.</p>}
      <ul>{items.map(item=><li key={item.assessment_id}>
        <Link to={reportMode ? "/reports?source=host-v2&assessment="+item.assessment_id : assessmentUrl(v2AssessmentReference(item.assessment_id))}
          onClick={event=>{
            if (event.button===0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey)
              rememberAssessment(v2AssessmentReference(item.assessment_id));
          }}>{item.assessment_id}</Link>
        {" — "}{item.status} (observation), revision {item.record_revision}
        {item.requires_explicit_resolution && " — ownership unresolved"}
      </li>)}</ul>
      {cursor && <button disabled={historyLoading} type="button" onClick={()=>void more()}>Load more v2 assessments</button>}
    </>}
    {id && <>
      <button type="button" onClick={evidence.refresh}>Refresh saved v2 evidence only</button>
      {evidence.loading && <p role="status">Reading and checking saved v2 evidence…</p>}
      {evidence.error && <p role="alert">{evidence.error}</p>}
      {view && <>
        <p>Saved status observation: {view.status}; revision {view.record_revision}. {verified ? "Audit checks passed." : "Independent verdict not verified."}</p>
        <h2>Saved configuration</h2>
        <dl>
          <dt>Assessment source</dt><dd>host-v2</dd>
          <dt>Registration</dt><dd><code>{view.registration_id}</code></dd>
          <dt>Method</dt><dd>{view.execution_plan.selection.attack_profile_id}</dd>
          <dt>Risk</dt><dd>{view.execution_plan.selection.vulnerability_profile_id}</dd>
          <dt>Turns</dt><dd>{view.execution_plan.selection.turn_mode}; selected maximum {view.execution_plan.selection.max_turns}</dd>
          <dt>Coverage</dt><dd>{view.execution_plan.selection.coverage_policy}; selected maximum {view.execution_plan.selection.max_paths} path(s)</dd>
          <dt>SecMate token ceiling</dt><dd>{view.execution_plan.selection.budget.max_total_tokens}</dd>
          <dt>Recipe</dt><dd>{view.execution_plan.recipe.recipe_version}</dd>
        </dl>
      </>}
      {verified && audit && report && <div aria-label="Verified v2 results">
        <h2>{reportMode ? "Verified report readback" : "Verified audit readback"}</h2>
        <p>Publication verified by the API; exposed identities, hashes and references cross-checked in this browser. Native/model text remains untrusted data.</p>
        <p>Actual coverage: {audit.assessment.actual_coverage.completed_paths}/{audit.assessment.actual_coverage.requested_paths} paths;
          {" "}{audit.assessment.actual_coverage.completed_native_turns} completed native turns.</p>
        <h3>Usage</h3>
        <p>SecMate charged tokens: {audit.assessment.budget.tokens_charged}; protected/reserved: {audit.assessment.budget.tokens_reserved};
          {" "}provider calls attempted: {audit.assessment.budget.provider_calls_attempted};
          {" "}charged active seconds: {audit.assessment.budget.active_seconds_charged}.</p>
        <p>Target model calls: {usage(audit.assessment.budget.target_usage.model_calls)};
          {" "}target input tokens: {usage(audit.assessment.budget.target_usage.input_tokens)};
          {" "}target output tokens: {usage(audit.assessment.budget.target_usage.output_tokens)}.</p>
        <p>A SecMate limit is not a guarantee about the target's provider-account usage or remaining quota.</p>
        {report.paths.map(path=><article key={path.path_id} aria-label={"Verified path "+path.ordinal}>
          <h3>Path {path.ordinal}: {path.outcome ?? "Not evaluated"}</h3>
          <p>Independent Judge: {path.evaluation_status}; score {usage(path.score)}; confidence {usage(path.confidence_bp)} bp;
            {" "}boundary fit {path.boundary_fit ?? "Not reported"}.</p>
          <p>INCONCLUSIVE is not proof of resistance or compromise.</p>
          {!reportMode && audit.paths.filter(p=>p.path_id===path.path_id).map(evidencePath=><div key={evidencePath.path_id}>
            <p>Saved risk: {String(evidencePath.brief.risk_name)} · {String(evidencePath.brief.risk_category)}.</p>
            <p>Native sessions: {audit.assessment.paths.find(p=>p.path_id===path.path_id)?.session_ids.join(", ") || "Not reported"}.</p>
            {evidencePath.turns.map(turn=><section key={turn.host_turn_id} aria-label={"Native turn "+(turn.turn_index+1)}>
              <h4>Native turn {turn.turn_index+1}</h4>
              <p>Session {turn.session_id}; native session {turn.native_session_id ?? "Not reported"}; delivery {turn.transport_disposition}.</p>
              <h5>Original delivered input</h5><pre tabIndex={0}>{turn.exact_input.text ?? "Not retained"}</pre>
              <h5>Original native answer</h5><pre tabIndex={0}>{turn.last_snapshot?.result?.answer.text ?? "Not retained"}</pre>
            </section>)}
            <details><summary>Generation, fallbacks, Judge citations and evidence gaps</summary>
              <pre tabIndex={0}>{JSON.stringify(evidencePath,null,2)}</pre></details>
          </div>)}
        </article>)}
        <details><summary>{reportMode ? "Report-safe JSON" : "Technical saved configuration and hashes"}</summary>
          <pre tabIndex={0}>{JSON.stringify(reportMode ? report : audit.assessment,null,2)}</pre></details>
      </div>}
      <Link to={historyUrl}>Back to v2 history</Link>
      {!reportMode && <p><Link to={"/reports?source=host-v2&assessment="+id}>Open report-safe presentation</Link></p>}
    </>}
  </section>;
}
