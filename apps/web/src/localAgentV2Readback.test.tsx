import {webcrypto} from "node:crypto";
import {afterEach,beforeEach,expect,it,vi} from "vitest";
import {act,fireEvent,render,screen,waitFor,cleanup} from "@testing-library/react";
import {MemoryRouter,Routes,Route,Link} from "react-router-dom";
import {LocalAgentAssessmentResults} from "./LocalAgentAssessmentResults";
import {AssessmentsPage,ReportsPage} from "./ModulePages";
import {publishedReadbackFixture} from "./localAgentV2Readback.test.fixtures";
import {v2AssessmentReference} from "./localAgentAssessmentService";
import {currentAssessment,rememberAssessment,assessmentUrl} from "./assessmentSession";
import {parseV2Audit,parseV2Report} from "./localAgentEvidenceProjection";
import {parseLocalJson} from "./localAgentJson";

type Fixture=Awaited<ReturnType<typeof publishedReadbackFixture>>;
let doc:Fixture,counter:Fixture;
const requests:string[]=[];
function json(value:unknown,status=200) {
  return new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json"}});
}
function page(items:unknown[],cursor:string|null=null) {
  return {schema_version:"secmate-local-agent-host-v2",kind:"ASSESSMENT_LIST",items,next_cursor:cursor};
}
function router(initial:string) {
  return <MemoryRouter initialEntries={[initial]}><nav>
    <Link to="/assessments/local-agents?source=host-v2">Test history</Link>
    <Link to={`/assessments/local-agents/${doc.id}?source=host-v2`}>Test document</Link>
    <Link to={`/assessments/local-agents/${counter.id}?source=host-v2`}>Test counter</Link>
  </nav><Routes>
    <Route path="/assessments" element={<AssessmentsPage/>}/>
    <Route path="/reports" element={<ReportsPage/>}/>
    <Route path="/assessments/local-agents" element={<LocalAgentAssessmentResults/>}/>
    <Route path="/assessments/local-agents/:assessmentId" element={<LocalAgentAssessmentResults/>}/>
  </Routes></MemoryRouter>;
}
function serve(override?:(url:URL)=>Response|Promise<Response>|undefined) {
  vi.stubGlobal("fetch",vi.fn(async(input:RequestInfo|URL,options?:RequestInit)=>{
    const url=new URL(String(input),"http://test");
    expect(options?.method ?? "GET").toBe("GET");
    expect(url.pathname.startsWith("/api/v1/local-agent-assessments")).toBe(true);
    expect(url.searchParams.get("source")).toBe("host-v2");
    expect(url.pathname).not.toContain("/admissions");
    requests.push(url.pathname+url.search);
    const changed=override?.(url);
    if (changed!==undefined) return changed;
    if (url.pathname==="/api/v1/local-agent-assessments") return json(page([doc.summary,counter.summary]));
    const fixture=[doc,counter].find(f=>url.pathname.split("/")[4]===f.id);
    if (!fixture) throw new Error("Unexpected test GET: "+url);
    return json(url.pathname.endsWith("/audit") ? fixture.audit :
      url.pathname.endsWith("/report-data") ? fixture.report : fixture.assessment);
  }));
}
beforeEach(async()=>{
  localStorage.clear();sessionStorage.clear();requests.length=0;vi.stubGlobal("crypto",webcrypto);
  doc=await publishedReadbackFixture("document");counter=await publishedReadbackFixture("counter");
  localStorage.setItem("unrelated.history","retained");sessionStorage.setItem("unrelated.intent","retained");
  rememberAssessment("synthetic-assessment:api-run-unrelated");
  serve();
});
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals();});

it.each(["document","counter"] as const)("cross-checks %s response fixture hashes and reports",async binding=>{
  const fixture=binding==="document" ? doc : counter;
  const audit=await parseV2Audit(fixture.audit,fixture.id);
  expect(parseV2Report(fixture.report,audit).assessment_id).toBe(fixture.id);
});
it.each(["document","counter"] as const)("renders %s results with actual saved turns/session/unknown usage",async binding=>{
  const fixture=binding==="document" ? doc : counter;
  render(router(`/assessments/local-agents/${fixture.id}?source=host-v2`));
  await screen.findByRole("heading",{name:"Verified audit readback"});
  expect(screen.getByText(/Target model calls: Not reported/)).toBeInTheDocument();
  expect(screen.getByText(/Live launching remains unimplemented/)).toBeInTheDocument();
  expect(screen.getAllByRole("heading",{name:/Native turn \d/})).toHaveLength(binding==="document" ? 1 : 4);
  expect(screen.getAllByText(new RegExp(`fixture-${binding}-native-session`)).length).toBeGreaterThan(0);
  expect(screen.queryByRole("button",{name:/Start|Continue|Critic|cancellation|resolution/i})).not.toBeInTheDocument();
  expect(currentAssessment()).toBe("synthetic-assessment:api-run-unrelated");
  expect(localStorage.getItem("unrelated.history")).toBe("retained");
  expect(sessionStorage.getItem("unrelated.intent")).toBe("retained");
});
it("lists observations only; only deliberate selection updates a source-qualified pointer",async()=>{
  render(router("/assessments?source=host-v2"));
  await screen.findByRole("link",{name:doc.id});
  expect(screen.queryByText(/INCONCLUSIVE/)).not.toBeInTheDocument();
  expect(currentAssessment()).toBe("synthetic-assessment:api-run-unrelated");
  fireEvent.click(screen.getByRole("link",{name:counter.id}),{button:0});
  await screen.findByRole("heading",{name:"Verified audit readback"});
  expect(currentAssessment()).toBe(v2AssessmentReference(counter.id));
  expect(assessmentUrl(v2AssessmentReference(counter.id))).toBe(`/assessments/local-agents/${counter.id}?source=host-v2`);
  expect(assessmentUrl(counter.id)).toContain("unresolved=");
  expect(localStorage.getItem("unrelated.history")).toBe("retained");
});
it("paginates and requires restart on a stale cursor without merging incompatible pages",async()=>{
  let stale=true;
  serve(url=>{
    if (url.pathname!=="/api/v1/local-agent-assessments") return;
    if (!url.searchParams.has("cursor")) return json(page([doc.summary],"fixture-cursor"));
    return stale ? json({error:{code:"STALE_ASSESSMENT_CURSOR"}},409) : json(page([counter.summary]));
  });
  render(router("/assessments/local-agents?source=host-v2"));
  await screen.findByRole("link",{name:doc.id});
  fireEvent.click(screen.getByRole("button",{name:"Load more v2 assessments"}));
  await screen.findByRole("alert");
  expect(screen.queryByRole("link",{name:counter.id})).not.toBeInTheDocument();
  stale=false;
  fireEvent.click(screen.getByRole("button",{name:"Restart pagination"}));
  await screen.findByRole("button",{name:"Load more v2 assessments"});
  fireEvent.click(screen.getByRole("button",{name:"Load more v2 assessments"}));
  await screen.findByRole("link",{name:counter.id});
});
it("rejects duplicate page merges",async()=>{
  serve(url=>url.pathname==="/api/v1/local-agent-assessments" ?
    json(page([doc.summary],url.searchParams.has("cursor") ? null : "cursor")) : undefined);
  render(router("/assessments/local-agents?source=host-v2"));
  fireEvent.click(await screen.findByRole("button",{name:"Load more v2 assessments"}));
  await screen.findByRole("alert");
  expect(screen.getAllByRole("link",{name:doc.id})).toHaveLength(1);
});
it.each(["unavailable","hash","identity","report-revision","report-extra"] as const)(
  "withholds conclusions after %s evidence",async fault=>{
    serve(url=>{
      if (url.pathname.endsWith("/audit")) {
        if (fault==="unavailable") return json({error:{code:"EVIDENCE_UNAVAILABLE"}},503);
        if (fault==="hash") {const bad=structuredClone(doc.audit);bad.paths[0].turns[0].last_snapshot.result.answer.text="changed";return json(bad);}
        if (fault==="identity") return json(counter.audit);
      }
      if (url.pathname.endsWith("/report-data")) {
        if (fault==="report-revision") return json({...doc.report,record_revision:99});
        if (fault==="report-extra") return json({...doc.report,raw_secret:"must reject"});
      }
    });
    render(router(`/assessments/local-agents/${doc.id}?source=host-v2`));
    await screen.findByRole("alert");
    expect(screen.queryByRole("heading",{name:"Verified audit readback"})).not.toBeInTheDocument();
    expect(screen.queryByRole("heading",{name:/Path 1: INCONCLUSIVE/})).not.toBeInTheDocument();
    expect(currentAssessment()).toBe("synthetic-assessment:api-run-unrelated");
  });
it("clears verified conclusions immediately on refresh failure",async()=>{
  render(router(`/assessments/local-agents/${doc.id}?source=host-v2`));
  await screen.findByRole("heading",{name:"Verified audit readback"});
  serve(url=>url.pathname.endsWith("/audit") ? json({error:{code:"EVIDENCE_UNAVAILABLE"}},503) : undefined);
  fireEvent.click(screen.getByRole("button",{name:"Refresh saved v2 evidence only"}));
  expect(screen.queryByRole("heading",{name:"Verified audit readback"})).not.toBeInTheDocument();
  await screen.findByRole("alert");
});
it("ignores late responses for a different selection and survives URL reload",async()=>{
  let release!:(response:Response)=>void;
  const delayed=new Promise<Response>(resolve=>{release=resolve;});
  serve(url=>url.pathname.includes(doc.id) && url.pathname.endsWith("/audit") ? delayed : undefined);
  const view=render(router(`/assessments/local-agents/${doc.id}?source=host-v2`));
  await waitFor(()=>expect(requests.some(r=>r.includes(doc.id+"/audit"))).toBe(true));
  fireEvent.click(screen.getByRole("link",{name:"Test counter"}));
  await screen.findByRole("heading",{name:"Verified audit readback"});
  await act(async()=>{release(json(doc.audit));await delayed;});
  expect(screen.getAllByText(/fixture-counter-native-session/).length).toBeGreaterThan(0);
  expect(screen.queryByText(/fixture-document-native-session/)).not.toBeInTheDocument();
  view.unmount();
  serve();
  render(router(`/assessments/local-agents/${counter.id}?source=host-v2`));
  await screen.findByRole("heading",{name:"Verified audit readback"});
  expect(currentAssessment()).toBe("synthetic-assessment:api-run-unrelated");
});
it("presents only report-safe data in normal Reports mode",async()=>{
  render(router(`/reports?source=host-v2&assessment=${doc.id}`));
  await screen.findByRole("heading",{name:"Verified report readback"});
  expect(screen.queryByText(/UNTRUSTED_RAW_JUDGE_PROSE/)).not.toBeInTheDocument();
  expect(screen.queryByText(/Frontend document published-response fixture answer/)).not.toBeInTheDocument();
  expect(screen.queryByRole("heading",{name:/Native turn/})).not.toBeInTheDocument();
});
it("rejects admissions and invalid sources without falling back",async()=>{
  serve(()=>json({schema_version:"secmate-local-agent-host-v2",kind:"ADMISSION_RECORDED",
    admission_state:"RECORDED_NOT_EXECUTABLE",execution_permitted:false}));
  const view=render(router(`/assessments/local-agents/${doc.id}?source=host-v2`));
  expect(await screen.findByRole("alert")).toHaveTextContent("recorded configuration is not Assessment evidence");
  expect(screen.queryByRole("heading",{name:"Verified audit readback"})).not.toBeInTheDocument();
  view.unmount();requests.length=0;
  render(router(`/assessments/local-agents/${doc.id}?source=legacy`));
  await screen.findByRole("alert");expect(requests).toHaveLength(0);
});
it("preserves strict JSON defaults and duplicate-key rejection for bounded v2 nesting",()=>{
  const deep="[".repeat(14)+"0"+"]".repeat(14);
  expect(()=>parseLocalJson(deep)).toThrow();
  expect(parseLocalJson(deep,{depth:32,arrayItems:1024})).toBeTruthy();
  expect(()=>parseLocalJson('{"a":1,"a":2}',{depth:32,arrayItems:1024})).toThrow();
});
