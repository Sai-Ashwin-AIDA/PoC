import { useEffect,useRef,useState } from "react";
import { localAgentAssessmentService } from "./localAgentAssessmentService";
import type { PurgedLocalAssessment } from "./localAgentAssessmentService";
import { parseLocalAudit,canonicalArtifact } from "./localAgentEvidenceProjection";
import type { LocalAssessment,LocalAudit } from "./localAgentEvidenceProjection";
import { localAgentV2ReadbackService,V2ReadbackError } from "./localAgentAssessmentService";
import { parseV2Audit,parseV2Report } from "./localAgentEvidenceProjection";
import type { V2Assessment,V2Audit,V2Report } from "./localAgentEvidenceProjection";

export function useLocalAgentAssessment(id: string | null) {
  const [attempt,setAttempt]=useState(0);
  const [state,setState]=useState<{id: string | null;run: LocalAssessment | null;purged: PurgedLocalAssessment | null;audit: LocalAudit | null;error: string;loading: boolean}>
    ({id,run:null,purged:null,audit:null,error:"",loading:Boolean(id)});
  const latest=useRef<LocalAssessment | PurgedLocalAssessment | null>(null);
  useEffect(() => {
    if (!id) { latest.current=null; return; }
    const controller=new AbortController(); let timer=0;
    if (latest.current?.assessment_id!==id) latest.current=null;
    setState(previous => ({...(previous.id===id ? previous : {id,run:null,purged:null,audit:null}),error:"",loading:true}));
    const load=async () => {
      try {
        let run=await localAgentAssessmentService.get(id,controller.signal);
        if (latest.current && run.record_revision<latest.current.record_revision) throw new Error("Saved assessment revision regressed.");
         if (run.kind==="PURGED_ASSESSMENT") {
           const previous=latest.current;
           if (previous && (previous.kind==="ASSESSMENT" ? previous.binding.registration_id : previous.registration_id)!==run.registration_id) {
             throw new Error("Purged assessment registration changed.");
           }
           if (previous && previous.record_revision===run.record_revision &&
               (previous.kind==="PURGED_ASSESSMENT" ? canonicalArtifact(previous)!==canonicalArtifact(run) :
                 previous.status!=="FAILED" || previous.requires_explicit_resolution)) throw new Error("Purged assessment revision changed.");
           if (controller.signal.aborted) return;
           latest.current=run;
           setState({id,run:null,purged:run,audit:null,error:"",loading:false});
           return;
         }
         if (latest.current?.kind==="PURGED_ASSESSMENT") throw new Error("Purged evidence cannot be restored as a live record.");
         if (latest.current && run.record_revision===latest.current.record_revision &&
             canonicalArtifact(run)!==canonicalArtifact(latest.current)) throw new Error("Saved assessment revision changed.");
         if (controller.signal.aborted) return;
         // Status observation is valid independently of the audit's availability.
         // Clear older conclusions before requesting the new committed graph.
         latest.current=run;
         setState({id,run,purged:null,audit:null,error:"",loading:true});
        let audit: LocalAudit | null=null;
        if (!["RUNNING","CANCEL_REQUESTED"].includes(run.status)) {
          audit=await parseLocalAudit(await localAgentAssessmentService.audit(id,controller.signal),id);
          if (audit.assessment.record_revision<run.record_revision) throw new Error("Audit revision regressed.");
          if (audit.assessment.record_revision===run.record_revision &&
              canonicalArtifact(audit.assessment)!==canonicalArtifact(run)) throw new Error("Audit revision changed.");
          run=audit.assessment;
        }
        if (controller.signal.aborted) return;
        latest.current=run; setState({id,run,purged:null,audit,error:"",loading:false});
        if (["RUNNING","CANCEL_REQUESTED"].includes(run.status)) timer=window.setTimeout(() => void load(),1000);
      } catch {
        if (!controller.signal.aborted) setState(previous => ({...previous,loading:false,
          error:"Committed evidence is unavailable or failed verification. No execution or automatic retry was performed."}));
      }
    };
    void load();
    return () => { controller.abort(); window.clearTimeout(timer); };
  },[id,attempt]);
  return {...(state.id===id ? state : {id,run:null,purged:null,audit:null,error:"",loading:Boolean(id)}),
    refresh:() => setAttempt(value => value+1)};
}

export function useLocalAgentV2Assessment(id: string | null) {
  const [attempt,setAttempt]=useState(0);
  const [state,setState]=useState<{id:string|null;run:V2Assessment|null;audit:V2Audit|null;report:V2Report|null;
    loading:boolean;error:string}>({id,run:null,audit:null,report:null,loading:Boolean(id),error:""});
  const latest=useRef<V2Assessment|null>(null);
  const owner=useRef(0);
  useEffect(()=>{
    const generation=++owner.current,controller=new AbortController();
    const current=()=>!controller.signal.aborted && generation===owner.current;
    if (latest.current?.assessment_id!==id) latest.current=null;
    setState({id,run:null,audit:null,report:null,loading:Boolean(id),error:""});
    if (id) void (async()=>{
      try {
        const run=await localAgentV2ReadbackService.status(id,controller.signal);
        if (!current()) return;
        if (latest.current && (run.record_revision<latest.current.record_revision ||
            run.record_revision===latest.current.record_revision && canonicalArtifact(run)!==canonicalArtifact(latest.current)))
          throw new Error("V2 status revision changed.");
        latest.current=run;
        setState({id,run,audit:null,report:null,loading:true,error:""});
        const [rawAudit,rawReport]=await Promise.all([
          localAgentV2ReadbackService.audit(id,controller.signal),localAgentV2ReadbackService.report(id,controller.signal)]);
        const audit=await parseV2Audit(rawAudit,id);
        if (canonicalArtifact(audit.assessment)!==canonicalArtifact(run)) throw new Error("V2 observation/audit revision differs.");
        const report=parseV2Report(rawReport,audit);
        if (current()) setState({id,run,audit,report,loading:false,error:""});
      } catch (error) {
        if (current()) setState(previous=>({...previous,audit:null,report:null,loading:false,
          error:error instanceof V2ReadbackError ? error.message : new V2ReadbackError("INVALID_RESPONSE").message}));
      }
    })();
    return ()=>{controller.abort();owner.current+=1;};
  },[id,attempt]);
  const refresh=()=>{
    owner.current+=1;
    setState(previous=>({...previous,audit:null,report:null,loading:Boolean(id),error:""}));
    setAttempt(value=>value+1);
  };
  return {...(state.id===id ? state : {id,run:null,audit:null,report:null,loading:Boolean(id),error:""}),refresh};
}
