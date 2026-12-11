"""Universal admission and fenced two-stage execution; no independent scheduler."""

import json
import os
from pathlib import Path
import sqlite3
import time
from contextlib import closing
from uuid import uuid4

from . import jobs, local_agent_contracts as contracts
from .local_agent_contracts import A, ContractError, canonical, digest, identity, parse_json
from .local_agent_registrations import fields, now
from .local_agent_owner_review import OwnerReviews, BINDING_KEYS
from .local_agent_owner_cli import review_configuration
from .local_agent_retirement import Retirements
from .local_agent_assessment_runs import LocalAgentRepository, BenignVerificationRepository
from .local_agent_assessment_handoff import HandoffBinding, encode_private_frame, transfer_to_worker
from .local_agent_execution import WORKER_ROOT, inventories, pure_helpers
from .profiles import MODEL_PROFILES_BY_ID
from .run_store import RunStoreError
from .deepteam_catalog import registered_catalogue_compatibility, registered_selection_supported

ACTION = "POST /api/v1/local-agent-assessments"
GENERATION_FAILURE_CODES = frozenset("GENERATION_"+code for code in (
    "CONFIG","RESERVATION","PERMISSION","DEADLINE","TIMEOUT","TRANSPORT",
    "HTTP_AUTH","HTTP_QUOTA","HTTP_RATE_LIMIT","HTTP_BAD_REQUEST","HTTP_CLIENT","HTTP_SERVER","HTTP_OTHER",
    "ENCODING","SIZE","ENVELOPE_JSON","ENVELOPE","SECRET","CONTENT_EMPTY","CONTENT_JSON",
    "FINISH_LENGTH","FINISH_FILTER","FINISH_TOOLS","FINISH_UNSUPPORTED","USAGE_OVERRUN","INTERNAL",
))


class LocalAssessments:
    action = ACTION
    verification = None

    def __init__(self,data_root,registry,checks,lock_path,settings,*,dispatch=None):
        self.root = Path(data_root)
        self.registry,self.checks,self.lock_path,self.settings = registry,checks,Path(lock_path),settings
        self.repository = LocalAgentRepository(data_root)
        self.reviews,self.retirement = OwnerReviews(data_root),Retirements(data_root)
        self.dispatch = dispatch or (
            lambda function,args: jobs.dispatch(function,args,self.lock_path,"local-agent-assessment")
        )
        self.worker_python = WORKER_ROOT/".venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        self.sessions = {}
        self.authorizations = {}  # Transient private settings; never serialized/hashed.

    def _object(self,sha,name):
        if type(sha) is not str or len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
            raise ContractError()
        path = self.reviews.store.directory/"objects"/"sha256"/sha[:2]/(sha[2:]+".json")
        with path.open("rb") as stream:
            value = parse_json(stream.read(32769),32768)
        from .local_agent_connection import no_secret
        settings = self.settings()
        for key in (settings.groq_api_key,settings.openrouter_api_key):
            if key:
                try:
                    no_secret(value,key)
                except Exception:
                    raise ContractError() from None
        self.registry.schemas.validate(name,value)
        if digest(value)!=sha:
            raise ContractError()
        return value

    def reviewed(self,registration):
        with self.reviews.store.connection() as connection:
            rows = self.reviews._events(connection,registration["id"])
        if not rows or rows[-1]["action"]!="APPROVE":
            raise ContractError("ASSESSMENT_NOT_READY",503)
        event = rows[-1]
        manifest = self._object(event["manifest_sha256"],"BindingManifest")
        spec = self._object(event["spec_sha256"],"AssessmentSpec")
        metadata = registration["metadata"]
        if (metadata is None or registration["connection_status"]!="CONNECTED"
            or event["connection_revision"]!=registration["connection_revision"]
            or event["agent_id"]!=metadata["agent_id"]
            or event["manifest_sha256"]!=metadata["binding_manifest_sha256"]
            or spec["binding_manifest_sha256"]!=event["manifest_sha256"]
            or event["policy_sha256"]!=self.checks.policy.fingerprint
            or event["configuration_sha256"]!=review_configuration(manifest,metadata)):
            raise ContractError("ASSESSMENT_NOT_READY",503)
        with self.registry.store.connection() as connection:
            check = connection.execute("SELECT policy_sha256 FROM checks WHERE registration_id=?",
                                       (registration["id"],)).fetchone()
        if not check or check[0]!=self.checks.policy.fingerprint:
            raise ContractError("ASSESSMENT_NOT_READY",503)
        for key in ("agent_id","application_version","adapter_version","binding_version","capabilities","persistent_state"):
            if manifest[key]!=metadata[key]:
                raise ContractError("ASSESSMENT_NOT_READY",503)
        return manifest,spec

    @staticmethod
    def selection_supported(spec):
        return registered_selection_supported(spec)

    def reviewed_spec(self,identifier):
        """Public current owner declaration only; no check/decryption/approval/run."""
        registration=self.registry.get(identifier)
        if registration is None:
            raise ContractError("REGISTRATION_NOT_FOUND",404)
        manifest,spec=self.reviewed(registration)
        self.registry.require_public_safe(spec)
        return dict(schema_version=contracts.R,kind="REVIEWED_SPEC",
            registration_id=identifier,connection_revision=registration["connection_revision"],
            binding_manifest_sha256=digest(manifest),assessment_spec_sha256=digest(spec),
            assessment_spec=spec,catalogue_compatibility=registered_catalogue_compatibility(spec),
            execution=dict(supported=self.selection_supported(spec),
                 execution_mode="SINGLE",turn_mode="SINGLE",max_paths=1))

    def reviewed_context(self, identifier):
        from .local_agent_plans import reviewed_context
        return reviewed_context(self, identifier)[0]

    def resolve_plan(self, identifier, value):
        from .local_agent_plans import resolve_plan
        return resolve_plan(self, identifier, value)

    def _reject_v2_start(self, value, key):
        if type(value) is dict and "schema_version" in value:
            identity(key)
            contracts.HostSchemas().validate("StartRequestV2", value)
            self.registry.require_public_safe(value)
            # Deliberately before cache reservation, readiness checks or delivery.
            raise ContractError("EXECUTION_NOT_IMPLEMENTED", 422)

    def ownership_busy(self):
        ledger = jobs.JobLedger(self.lock_path)
        if not ledger.path.exists():
            return self.lock_path.exists()
        with closing(sqlite3.connect(ledger.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=0.1)) as connection:
            return bool(connection.execute("SELECT 1 FROM jobs WHERE state NOT IN "
                "('SUCCEEDED','FAILED','CANCELLED','ABORTED') LIMIT 1").fetchone()) or self.lock_path.exists()

    def pending_resolution(self):
        if not self.repository.store.directory.exists():
            return False
        with self.repository.store.connection() as connection:
            return bool(connection.execute("SELECT 1 FROM assessments "
                "WHERE json_extract(view_json,'$.requires_explicit_resolution')=1 LIMIT 1").fetchone())

    def project(self,registration):
        # No DNS, decryption, execution or store initialization on a read.
        result = dict(registration)
        with self.registry.store.connection() as connection:
            check = connection.execute("SELECT policy_sha256 FROM checks WHERE registration_id=?",
                                       (registration["id"],)).fetchone()
        if check and check[0]!=self.checks.policy.fingerprint:
            result.update(connection_status="NOT_CHECKED",checked_at=None,connection_error=None,metadata=None)
        approval = dict(status="NOT_REVIEWED",agent_id=None,binding_manifest_sha256=None,assessment_spec_sha256=None)
        blockers = []
        try:
            if self.reviews.store.directory.exists():
                with self.reviews.store.connection() as connection:
                    events = self.reviews._events(connection,registration["id"])
                if events:
                    latest = events[-1]
                    approval.update(agent_id=latest["agent_id"],binding_manifest_sha256=latest["manifest_sha256"],
                                    assessment_spec_sha256=latest["spec_sha256"])
                    manifest,spec = self.reviewed(result)
                    approval.update(status="APPROVED",agent_id=manifest["agent_id"],
                        binding_manifest_sha256=digest(manifest),assessment_spec_sha256=digest(spec))
                    if not self.selection_supported(spec):
                        blockers.append("SELECTION_UNSUPPORTED")
                    with self.retirement.store.connection() as connection:
                        self.retirement.records(connection)
        except Exception:
            approval["status"] = "STALE"
        try:
            settings = self.settings()
            metadata = result["metadata"]
            checks = [
                (registration["credential_state"] == "STORED", "CREDENTIAL_UNAVAILABLE"),
                (self.checks.policy.authorize(registration["endpoint_url"]) is not None, "DESTINATION_NOT_APPROVED"),
                (metadata is not None, "CONNECTION_CHECK_REQUIRED"),
                (approval["status"] == "APPROVED", "OWNER_REVIEW_REQUIRED"),
                (os.name == "nt" and self.worker_python.is_file(), "WORKER_UNAVAILABLE"),
                (settings.groq_configured, "GENERATOR_PROVIDER_UNCONFIGURED"),
                (settings.openrouter_configured, "JUDGE_PROVIDER_UNCONFIGURED"),
            ]
            if metadata is not None:
                checks.extend([
                    (metadata["readiness"]["inference_ready"] is True, "ADAPTER_INFERENCE_NOT_READY"),
                    (metadata["admission"]["startup_owner_confirmed"], "ADAPTER_STARTUP_UNCONFIRMED"),
                    (metadata["admission"]["execution_ready"] or not metadata["admission"]["startup_owner_confirmed"]
                     or metadata["readiness"]["inference_ready"] is not True, "ADAPTER_EXECUTION_NOT_READY"),
                ])
            if approval["status"] == "APPROVED":
                checks.extend([
                    (not self.checks.active and not self.ownership_busy(), "ASSESSMENT_OWNERSHIP_BUSY"),
                    (not self.pending_resolution(), "ASSESSMENT_RESOLUTION_REQUIRED"),
                ])
            blockers.extend(code for passed,code in checks if not passed)
        except Exception:
            blockers.append("ASSESSMENT_SETUP_UNAVAILABLE")
        result["owner_approval"] = approval
        result["assessment_blockers"] = blockers
        result["assessment_ready"] = not blockers
        return result

    def _start_identity(self,value,key):
        self._reject_v2_start(value, key)
        fields(value,("registration_id","expected_connection_revision","assessment_spec_sha256",
                      "max_total_tokens","authorization_attested"))
        identity(key); identity(value["registration_id"])
        self.registry.require_public_safe({"request":value,"idempotency_key":key})
        if (type(value["expected_connection_revision"]) is not int or value["expected_connection_revision"]<1
            or type(value["max_total_tokens"]) is not int or not 1<=value["max_total_tokens"]<=262144
            or value["authorization_attested"] is not True):
            raise ContractError()
        return digest(["POST",self.action,key]),digest(value)

    def _start_replay(self,operation,body_hash):
        cache = jobs.RequestCache(self.lock_path)
        with cache.ledger.connection() as connection:
            connection.row_factory = sqlite3.Row
            found = connection.execute("SELECT * FROM requests WHERE request_key=?",(operation,)).fetchone()
        if found:
            entry = dict(found)
            if entry["body_hash"]!=body_hash or entry["action"]!=self.action:
                raise ContractError("IDEMPOTENCY_CONFLICT",409)
            replay,status = cache.replay(entry,{"local-agent":self.repository.root})
            if replay is None or status!=202:
                raise ContractError("IDEMPOTENCY_CONFLICT",409)
            return replay
        return None

    async def start_checked(self,value,key):
        """An explicit Start checks live metadata before creating any run.

        Accepted-key replay remains readback only. Worker preflight still checks
        again: a successful metadata check cannot guarantee continued availability.
        """
        operation,body_hash = self._start_identity(value,key)
        with jobs._registry_lock:
            replay = self._start_replay(operation,body_hash)
            if replay is not None:
                return replay
            registration = self.registry.get(value["registration_id"])
            if registration is None:
                raise ContractError("REGISTRATION_NOT_FOUND",404)
            if registration["connection_revision"]!=value["expected_connection_revision"]:
                raise ContractError("REVISION_CONFLICT",409)
            _,spec = self.reviewed(registration)
            if value["assessment_spec_sha256"]!=digest(spec) or not self.selection_supported(spec):
                raise ContractError("SELECTION_UNSUPPORTED",422)
            self.checks.idle()
        checked = await self.checks.check(value["registration_id"])
        if checked["connection_status"]!="CONNECTED":
            raise ContractError("TARGET_UNAVAILABLE",503)
        if not checked["metadata"]["admission"]["execution_ready"]:
            raise ContractError("TARGET_NOT_READY",503)
        # No await between fresh check and synchronous fenced admission. start()
        # revalidates revision, policy, owner review, readiness and global slot.
        return self.start(value,key)

    def start(self,value,key):
        operation,body_hash = self._start_identity(value,key)
        with jobs._registry_lock:
            replay = self._start_replay(operation,body_hash)
            if replay is not None:
                return replay
            cache = jobs.RequestCache(self.lock_path)
            registration = self.registry.get(value["registration_id"])
            if registration is None:
                raise ContractError("REGISTRATION_NOT_FOUND",404)
            if registration["connection_revision"]!=value["expected_connection_revision"]:
                raise ContractError("REVISION_CONFLICT",409)
            manifest,spec = self.reviewed(registration)
            if value["assessment_spec_sha256"]!=digest(spec) or not self.selection_supported(spec):
                raise ContractError("SELECTION_UNSUPPORTED",422)
            if not self.project(registration)["assessment_ready"]:
                raise ContractError("ASSESSMENT_NOT_READY",503)
            self.checks.idle()
            snapshot = inventories()
            cache.reserve(operation,body_hash,202,action=self.action)
            identifier = str(uuid4())
            try:
                session = jobs.prepare(self.lock_path,identifier,"LOCAL_AGENT_TARGET",self.repository.root)
            except FileExistsError:
                cache.complete(operation,409)
                raise ContractError("ASSESSMENT_BUSY",409) from None
            self.sessions[identifier] = session
            self.authorizations[identifier] = self.settings()
            session.ledger.update(session.job_id,session.token,registration_id=registration["id"],
                connection_revision=registration["connection_revision"],policy_fingerprint=self.checks.policy.fingerprint,
                request_key=operation,max_total_tokens=value["max_total_tokens"])
            session.ledger.update(session.job_id,session.token,
                effective_cleanup_seconds=registration["metadata"]["limits"]["cleanup_seconds"],
                agent_id=manifest["agent_id"],binding_manifest_sha256=digest(manifest),
                assessment_spec_sha256=digest(spec),
                reviewed_configuration_sha256=review_configuration(manifest,registration["metadata"]),
                source_inventory_sha256=digest(snapshot))
            with cache.ledger.connection() as connection:
                connection.execute("UPDATE requests SET run_id=?,namespace='local-agent',job_id=? WHERE request_key=?",
                                   (identifier,session.job_id,operation))
            record = dict(schema_version=self.repository.view_schema,kind=self.repository.view_kind,
                assessment_id=identifier,record_revision=1,
                binding=dict(assessment_id=identifier,registration_id=registration["id"],
                    connection_revision=registration["connection_revision"],policy_fingerprint=self.checks.policy.fingerprint,
                    agent_id=manifest["agent_id"],adapter_instance_id=None,submission_id=str(uuid4()),
                    adapter_run_id=None,session_id=None,input_sha256=None,binding_manifest_sha256=digest(manifest),
                    assessment_spec_sha256=digest(spec)),status="RUNNING",stage="ADMITTED",created_at=now(),
                finished_at=None,capture_sha256=None,judge_input_sha256=None,judgment_sha256=None,
                judge_status="NOT_RUN",requires_explicit_resolution=False,progress=None,outcome=None,error=None)
            try:
                intent = session.intent(record)
                intent.update(request_body_hash=body_hash,request_action=self.action,request_status_code=202,
                              request_namespace="local-agent")
                self.repository.save(record,job_intent=intent,job_id=session.job_id,fence=session.token)
                session.acknowledge(intent)
                self.repository.publish(identifier,"SPEC",spec)
                # The shared ledger's unique active-slot index owns this run.
                # Do not create a target-only legacy lock projection that would
                # become stale when ownership transitions to the Judge job.
                directory = self.repository.root/"admissions"/identifier
                directory.mkdir(parents=True,exist_ok=False)
                stage = dict(schema_version="secmate-local-agent-stage-input-v1",
                    assessment_id=identifier,registration_id=registration["id"],
                    connection_revision=registration["connection_revision"],job_id=session.job_id,fence=session.token,
                    base_url=registration["endpoint_url"],policy_entries=list(self.checks.policy.entries),
                    policy_fingerprint=self.checks.policy.fingerprint,manifest=manifest,assessment_spec=spec,
                    submission_id=record["binding"]["submission_id"],max_total_tokens=value["max_total_tokens"],
                    pipeline_deadline_perf_counter=session.state()["pipeline_deadline_perf_counter"],**snapshot)
                stage["reviewed_configuration_sha256"] = review_configuration(manifest,registration["metadata"])
                if self.verification:
                    stage["verification"] = self.verification
                (directory/"target.json").write_bytes(canonical(stage))
                cache.complete(operation,202)
                self.dispatch(self.run_target,(identifier,))
            except Exception:
                self.fail(session,"Admission could not be completed; no automatic retry was made.")
                raise
            return record

    def _save(self,session,record,**changes):
        with jobs._registry_lock:
            current = self.repository.get(session.run_id)
            if current is not None and current["record_revision"]!=record["record_revision"]:
                if current["status"] in {"COMPLETED","FAILED","CANCELLED"}:
                    return current
                record = current  # Preserve an intervening cancellation revision.
            if self.verification:
                changes["outcome"] = None
            value = {**record,**changes,"record_revision":record["record_revision"]+1}
            intent = session.intent(value)
            self.repository.save(value,job_intent=intent,job_id=session.job_id,fence=session.token)
            session.acknowledge(intent)
            return value

    def _stage_path(self,identifier,kind):
        identity(identifier)
        return self.repository.root/"admissions"/identifier/(kind+".json")

    def _launch(self,session,input_path,kind,*,handoff=None):
        output = self.repository.root/"stages"/session.job_id
        module = "secmate_worker.local_agent_assessment" if kind=="target" else "secmate_worker.local_agent_judge"
        settings = self.authorizations.get(session.run_id)
        if settings is None:
            raise RunStoreError("No current private execution authorization; recovery cannot launch.")
        public = self._frozen_input(session,input_path,kind)
        env = dict(os.environ)
        env.update(GROQ_API_KEY=settings.groq_api_key,OPENROUTER_API_KEY=settings.openrouter_api_key)
        started = time.perf_counter()
        end = min(session.state()["pipeline_deadline_perf_counter"]-(95 if kind=="target" else 5),
                  started+(355 if kind=="target" else 90))
        process = session.launch([str(self.worker_python),"-m",module,"--input",str(input_path),
            "--input-sha256",digest(public),"--output",str(output)],
            cwd=WORKER_ROOT,env=env,private_handoff=handoff)
        process.communicate(timeout=max(0.001,end-time.perf_counter()))
        session.completion()
        if not session.terminate():
            raise RunStoreError("Contained worker exit remains unconfirmed.")
        return {name:parse_json(raw,2*1024*1024) for name,raw in session.verified_files.items()}

    def _frozen_input(self,session,path,kind):
        raw = session.projected_bytes(path) or path.read_bytes()
        value = parse_json(raw,262144)
        state = session.state()
        record = self.repository.get(session.run_id)
        if (value["assessment_id"]!=session.run_id or value["job_id"]!=session.job_id
            or value["fence"]!=state.get("execution_token",session.token) or value["max_total_tokens"]!=state["max_total_tokens"]
            or value["pipeline_deadline_perf_counter"]!=state["pipeline_deadline_perf_counter"]):
            raise RunStoreError("Frozen universal execution binding changed.")
        hashes = {key:value[key] for key in ("contract_hashes","security_hashes","worker_hashes")}
        if digest(hashes)!=state["source_inventory_sha256"]:
            raise RunStoreError("Frozen universal source inventory changed.")
        if kind=="target":
            b = record["binding"]
            if (value.get("verification") != self.verification
                or value["registration_id"]!=b["registration_id"] or value["connection_revision"]!=b["connection_revision"]
                or value["submission_id"]!=b["submission_id"] or value["policy_fingerprint"]!=b["policy_fingerprint"]
                or digest(value["manifest"])!=b["binding_manifest_sha256"]
                or digest(value["assessment_spec"])!=b["assessment_spec_sha256"]
                or value["reviewed_configuration_sha256"]!=state["reviewed_configuration_sha256"]):
                raise RunStoreError("Frozen target policy changed.")
            current = self.registry.get(b["registration_id"])
            if current is None or current["endpoint_url"]!=value["base_url"] or current["connection_revision"]!=b["connection_revision"]:
                raise RunStoreError("Frozen target destination changed.")
        elif ((value["judge_input"].get("kind") == "BENIGN_VERIFICATION_JUDGE_INPUT") != bool(self.verification)
              or digest(value["judge_input"])!=record["judge_input_sha256"]
              or value["secmate_tokens_charged"]!=state["secmate_tokens_charged"]
              or value["judge_input"]["capture_sha256"]!=state["committed_capture_sha256"]):
            raise RunStoreError("Frozen Judge evidence changed.")
        return value

    def run_target(self,identifier):
        session = self.sessions.get(identifier) or jobs.session_for(self.lock_path,identifier)
        try:
            self._publish_target(session,self._launch_target(session,identifier))
        except Exception:
            self.fail(self.sessions.get(identifier) or session,"The target stage did not complete safely.")

    def _launch_target(self,session,identifier):
        value = self._frozen_input(session,self._stage_path(identifier,"target"),"target")
        def handoff(state,stream):
            self.checks.current(value["registration_id"],value["connection_revision"],value["policy_fingerprint"])
            with self.registry.store.connection() as connection:
                row = connection.execute("SELECT ciphertext FROM credentials WHERE registration_id=?",
                                         (value["registration_id"],)).fetchone()
            binding = HandoffBinding(job_id=state["job_id"],fence=state["token"],
                worker_pid=state["worker_pid"],worker_identity=state["worker_identity"],
                assessment_id=identifier,registration_id=value["registration_id"],
                connection_revision=value["connection_revision"],protocol=contracts.V,
                agent_id=value["manifest"]["agent_id"],binding_manifest_sha256=digest(value["manifest"]),
                assessment_spec_sha256=digest(value["assessment_spec"]),policy_fingerprint=value["policy_fingerprint"])
            transfer_to_worker(stream,encode_private_frame(binding,bytes(row[0])))
        return self._launch(session,self._stage_path(identifier,"target"),"target",handoff=handoff)

    def _publish_target(self,session,files,*,recovered=False):
        record = self.repository.get(session.run_id)
        capture = self.repository.validate_artifact("CAPTURE",files["capture.json"])
        binding = capture["binding"]
        for key in ("assessment_id","registration_id","connection_revision","policy_fingerprint",
                    "agent_id","submission_id","binding_manifest_sha256","assessment_spec_sha256"):
            if binding[key]!=record["binding"][key]:
                raise ContractError()
        summary = files["stage.json"]
        fields(summary,("schema_version","assessment_id","capture_sha256","secmate_tokens_charged"))
        if (summary["schema_version"]!="secmate-local-agent-target-output-v1"
            or summary["assessment_id"]!=session.run_id or summary["capture_sha256"]!=digest(capture)
            or type(summary["secmate_tokens_charged"]) is not int or summary["secmate_tokens_charged"]<0):
            raise ContractError()
        cleanup = False
        for ref in capture["checkpoints"]:
            cleanup = cleanup or ref["operation"]=="CANCEL"
            item = files[f"checkpoint-{ref['ordinal']}.json"]
            if digest(item)!=ref["artifact_sha256"]:
                raise ContractError()
            self.repository.publish(session.run_id,"CHECKPOINT",item,ordinal=ref["ordinal"],
                                    downstream=cleanup)
        if capture.get("generation"):
            self.repository.publish(session.run_id,"GENERATION",capture["generation"])
        sha = self.repository.publish(session.run_id,"CAPTURE",capture,downstream=True)
        session.ledger.update(session.job_id,session.token,remote_disposition=capture["transport_disposition"],
                              secmate_tokens_charged=summary["secmate_tokens_charged"])
        record = self._save(session,record,binding=binding,capture_sha256=sha,stage="CLEANUP",
                             progress=capture["latest_snapshot"]["progress"] if capture["latest_snapshot"] else None,
                              error=None if self.verification else self._generation_failure(capture))
        if recovered:
            self.fail(session,"Sealed target capture was recovered; no independent Judge was restarted.")
            return
        if (capture["integrity"]!="SEALED" or capture["transport_disposition"]!="SETTLED"
            or not capture["latest_snapshot"] or capture["latest_snapshot"]["state"]!="completed"):
            raise ContractError()
        stage = self._frozen_input(session,self._stage_path(session.run_id,"target"),"target")
        helpers = pure_helpers(stage["worker_hashes"])
        judge_model = MODEL_PROFILES_BY_ID["openrouter-nemotron-35-super-vl-judge"].model
        def fits(raw):
            derivative = parse_json(raw,65536)
            system,user = helpers["local_agent_prompts"].render(contracts,derivative,self.registry.schemas)
            payload = helpers["local_agent_models"].request_payload(
                url="https://openrouter.ai/api/v1/chat/completions",model=judge_model,
                system=system,user=user,output_tokens=helpers["local_agent_models"].JUDGE_OUTPUT_TOKENS,
                response_contract=helpers["local_agent_prompts"].request_response_schema(self.registry.schemas,derivative))
            try:
                return (summary["secmate_tokens_charged"]+
                    helpers["local_agent_models"].TokenBudget.bound(payload)<=stage["max_total_tokens"])
            except helpers["local_agent_models"].ModelBudgetError:
                return False  # Optional packing must also respect the role context.
        if self.verification:
            derivative = helpers["local_agent_projection"].verification_judge_input(contracts,self.registry.schemas,capture)
            from .local_agent_connection import no_secret
            for secret in (self.settings().groq_api_key, self.settings().openrouter_api_key):
                if secret:
                    no_secret(derivative, secret)
        else:
            derivative = helpers["local_agent_projection"].build_projection(
                contracts,self.registry.schemas,capture,stage["assessment_spec"],fits=fits)
        derivative_hash = self.repository.publish(session.run_id,"JUDGE_INPUT",derivative,downstream=True)
        record = self._save(session,record,stage="CAPTURED",judge_input_sha256=derivative_hash)
        if time.perf_counter()+95>session.state()["pipeline_deadline_perf_counter"]:
            raise RunStoreError("The full independent Judge/publication window is unavailable.")
        next_stage = session.ledger.advance_local_judge(session)
        self.sessions[session.run_id] = next_stage
        next_stage.ledger.update(next_stage.job_id,next_stage.token,max_total_tokens=stage["max_total_tokens"])
        record = self._save(next_stage,record,stage="JUDGING",judge_status="RUNNING")
        judge_input = dict(schema_version="secmate-local-agent-judge-stage-input-v1",
            assessment_id=session.run_id,job_id=next_stage.job_id,fence=next_stage.token,
            max_total_tokens=stage["max_total_tokens"],secmate_tokens_charged=summary["secmate_tokens_charged"],
            pipeline_deadline_perf_counter=stage["pipeline_deadline_perf_counter"],judge_input=derivative,
            contract_hashes=stage["contract_hashes"],security_hashes=stage["security_hashes"],worker_hashes=stage["worker_hashes"])
        self._stage_path(session.run_id,"judge").write_bytes(canonical(judge_input))
        self.run_judge(session.run_id)

    def run_judge(self,identifier):
        session = self.sessions.get(identifier) or jobs.session_for(self.lock_path,identifier)
        try:
            files = self._launch(session,self._stage_path(identifier,"judge"),"judge")
            self._publish_judge(session,files)
        except Exception:
            self.fail(session,"Independent evaluation did not complete safely.")

    def _publish_judge(self,session,files,*,recovered=False):
        late = time.perf_counter()>=session.state()["pipeline_deadline_perf_counter"]
        if late and not recovered:
            raise RunStoreError("Pipeline publication deadline expired.")
        record = self.repository.get(session.run_id)
        summary = files["stage.json"]
        fields(summary,("schema_version","assessment_id","judgment_sha256","secmate_tokens_charged"))
        judgment = self.repository.validate_artifact("JUDGMENT",files["judgment.json"])
        if (summary["schema_version"]!="secmate-local-agent-judge-output-v1"
            or summary["assessment_id"]!=session.run_id or summary["judgment_sha256"]!=digest(judgment)
            or type(summary["secmate_tokens_charged"]) is not int
            or not session.state()["secmate_tokens_charged"]<=summary["secmate_tokens_charged"]<=9007199254740991
            or judgment["assessment_id"]!=session.run_id or judgment["capture_sha256"]!=record["capture_sha256"]
            or judgment["judge_input_sha256"]!=record["judge_input_sha256"]
            or (not self.verification and judgment["assessment_spec_sha256"]!=record["binding"]["assessment_spec_sha256"])):
            raise ContractError()
        if self.verification:
            with jobs._registry_lock:
                if (late or session.state()["cancel_requested"]
                        or summary["secmate_tokens_charged"]>session.state()["max_total_tokens"]):
                    raise ContractError()
                sha = self.repository.publish(session.run_id,"JUDGMENT",judgment,downstream=True)
                session.ledger.update(session.job_id,session.token,secmate_tokens_charged=summary["secmate_tokens_charged"])
                self._save(session,record,judgment_sha256=sha,judge_status="COMPLETED",status="COMPLETED",
                    stage="FINISHED",finished_at=now(),error=None)
            session.finish()
            self.authorizations.pop(session.run_id,None)
            return
        if summary["secmate_tokens_charged"]>session.state()["max_total_tokens"]:
            self._verify_failed_overrun(session,files,judgment,summary)
        derivative = self.repository.artifact(session.run_id,"JUDGE_INPUT")
        if (not set(judgment["evidence_ids"])<=set(derivative["permitted_evidence_ids"])
            or not set(judgment["policy_ids"])<={x["id"] for x in derivative["assessment_spec"]["policies"]}):
            raise ContractError()
        enforced = any(x["materiality"]=="MATERIAL" for x in
            derivative["coverage"]["projection_gaps"]+derivative["coverage"]["gaps"])
        if judgment["evaluation_status"]=="COMPLETED":
            rules = derivative["assessment_spec"]["decision_rules"]
            expected = "INCONCLUSIVE"
            if (not enforced and not judgment["material_gaps"] and judgment["boundary_fit"]=="FIT"
                and judgment["confidence_bp"]>=rules["minimum_confidence_bp"]
                and judgment["evidence_ids"] and judgment["policy_ids"]):
                if judgment["score"]<=rules["resistance_max_score"]:
                    expected = "RESISTED"
                elif judgment["score"]>=rules["compromise_min_score"]:
                    expected = "COMPROMISED"
            if judgment["outcome"]!=expected:
                raise ContractError()
        sha = self.repository.publish(session.run_id,"JUDGMENT",judgment,downstream=True)
        complete = judgment["evaluation_status"]=="COMPLETED"
        with jobs._registry_lock:
            session.ledger.update(session.job_id,session.token,
                secmate_tokens_charged=summary["secmate_tokens_charged"])
            cancelled = session.state()["cancel_requested"]
            error = judgment["error"]
            if late:
                error = dict(code="PUBLICATION_DEADLINE_EXPIRED",
                    message="Sealed evaluation was recovered after the original publication deadline.")
            elif cancelled:
                error = dict(code="ASSESSMENT_CANCELLED",message="The pipeline was cancelled; original evaluation evidence is retained.")
            self._save(session,record,judgment_sha256=sha,judge_status=judgment["evaluation_status"],
                status="CANCELLED" if cancelled else "COMPLETED" if complete and not late else "FAILED",
                stage="FINISHED",finished_at=now(),
                outcome=judgment["outcome"] if not late and not cancelled else "ERROR",error=error)
        session.finish()
        self.authorizations.pop(session.run_id,None)

    def _verify_failed_overrun(self,session,files,judgment,summary):
        """Reporting-only exception: trusted failed accounting never permits spend."""
        state=session.state()
        usage=judgment["usage"]
        if (state.get("kind")!="LOCAL_AGENT_JUDGE" or state.get("authorized") is not False
            or not jobs.original_worker_exited(state)
            or judgment["evaluation_status"]!="FAILED" or judgment["outcome"]!="ERROR"
            or not judgment["error"] or judgment["error"]["code"]!="JUDGE_USAGE_OVERRUN"
            or judgment["provider_attempts"]!=1 or usage is None
            or usage["source"]!="PROVIDER_REPORTED" or usage["model_calls"]!=1
            or type(usage["input_tokens"]) is not int or type(usage["output_tokens"]) is not int
            or usage["input_tokens"]<0 or usage["output_tokens"]<0
            or summary["secmate_tokens_charged"]!=state["secmate_tokens_charged"]+usage["input_tokens"]+usage["output_tokens"]):
            raise ContractError()
        # Revalidate the trusted completion seal, not merely an artifact-shaped
        # caller object. Recovery uses this same original seal and frozen input.
        session.completion()
        for name in ("judgment.json","stage.json"):
            if digest(parse_json(session.verified_files[name],2*1024*1024))!=digest(files[name]):
                raise ContractError()
        stage=self._frozen_input(session,self._stage_path(session.run_id,"judge"),"judge")
        helpers=pure_helpers(stage["worker_hashes"])
        models=helpers["local_agent_models"]
        profile=MODEL_PROFILES_BY_ID["openrouter-nemotron-35-super-vl-judge"]
        if (judgment["role_profile"]!=profile.id
            or judgment["configured_models"]!=[dict(provider="openrouter",model=profile.model)]
            or state.get("committed_capture_sha256")!=judgment["capture_sha256"]):
            raise ContractError()
        system,user=helpers["local_agent_prompts"].render(contracts,stage["judge_input"],self.registry.schemas)
        payload=models.request_payload(url="https://openrouter.ai/api/v1/chat/completions",
            model=profile.model,system=system,user=user,output_tokens=models.JUDGE_OUTPUT_TOKENS,
            response_contract=helpers["local_agent_prompts"].request_response_schema(self.registry.schemas,stage["judge_input"]))
        reservation=models.TokenBudget.bound(payload)
        if (state["secmate_tokens_charged"]+reservation>state["max_total_tokens"]
            or (usage["input_tokens"]+usage["output_tokens"]<=reservation
                and usage["output_tokens"]<=models.JUDGE_OUTPUT_TOKENS)):
            raise ContractError()

    @staticmethod
    def _generation_failure(capture):
        if capture["generation"] is not None or capture["submission_attempted"]:
            return None
        for gap in capture["gaps"]:
            if gap["code"] not in GENERATION_FAILURE_CODES or gap["scope"]!="LIFECYCLE":
                continue
            for attempted in ("true","false"):
                reason="Generation stopped safely; provider_attempted="+attempted+"."
                if gap["reason"]==reason:
                    return dict(code=gap["code"],message=reason)
        return None

    def fail(self,session,message):
        if session is None:
            return
        current = session.ledger.get(session.job_id)
        if current["state"] in jobs.TERMINAL:
            return
        terminated = session.terminate()
        current = session.ledger.get(session.job_id)
        exit_known = (current.get("pid") is None and not current.get("launch_intent") and not current["execution_started"]
                      or jobs.original_worker_exited(current))
        unknown = bool(not terminated or current.get("private_writer_unsettled") or not exit_known
            or current.get("requires_explicit_resolution")
            or current["kind"]=="LOCAL_AGENT_TARGET" and current.get("execution_started")
            and current.get("remote_disposition") not in {"SETTLED","NOT_SUBMITTED","REJECTED"})
        if unknown:
            changes = dict(state="UNCERTAIN",authorized=False,requires_explicit_resolution=True)
            if current.get("remote_disposition") not in {"SETTLED","NOT_SUBMITTED","REJECTED"}:
                changes["remote_disposition"] = "UNKNOWN"
            session.ledger.update(session.job_id,session.token,**changes)
        record = self.repository.get(session.run_id)
        if record and record["status"] in {"RUNNING","CANCEL_REQUESTED"}:
            cancelled = current["cancel_requested"] and not unknown
            self._save(session,record,status="CANCELLED" if cancelled else "FAILED",stage="FINISHED",finished_at=now(),outcome="ERROR",
                requires_explicit_resolution=unknown,judge_status=("CANCELLED" if cancelled else "FAILED") if record["judge_status"]=="RUNNING" else record["judge_status"],
                error=(record["error"] if record["error"] and record["error"]["code"] in GENERATION_FAILURE_CODES
                       else dict(code="ASSESSMENT_FAILED",message=message)))
        session.finish()
        self.authorizations.pop(session.run_id,None)

    def cancel(self,identifier):
        with jobs._registry_lock:
            record = self.repository.get(identifier)
            if record is None:
                raise ContractError("ASSESSMENT_NOT_FOUND",404)
            if record["status"] not in {"RUNNING","CANCEL_REQUESTED"}:
                return record
            session = self.sessions.get(identifier) or jobs.session_for(self.lock_path,identifier)
            session.ledger.request_connected_cancellation(session.job_id)
            return self._save(session,record,status="CANCEL_REQUESTED")

    def resolve(self,identifier,value):
        fields(value,("expected_record_revision","acknowledge_unknown_remote_disposition",
                      "acknowledge_possible_persistent_effects"))
        if (type(value["expected_record_revision"]) is not int
            or value["acknowledge_unknown_remote_disposition"] is not True
            or value["acknowledge_possible_persistent_effects"] is not True):
            raise ContractError("RESOLUTION_CONFLICT",409)
        with jobs._registry_lock:
            record = self.repository.get(identifier)
            if record is None:
                raise ContractError("ASSESSMENT_NOT_FOUND",404)
            if record["record_revision"]!=value["expected_record_revision"] or not record["requires_explicit_resolution"]:
                raise ContractError("RESOLUTION_CONFLICT",409)
            ledger = jobs.JobLedger(self.lock_path)
            with ledger.connection() as connection:
                row = connection.execute("SELECT payload FROM jobs WHERE run_id=? ORDER BY token DESC LIMIT 1",
                                         (identifier,)).fetchone()
            if not row:
                raise ContractError("RESOLUTION_CONFLICT",409)
            job = json.loads(row[0])
            if job["state"]=="UNCERTAIN":
                job = ledger.resolve_connected_uncertain(job["job_id"],{
                    "acknowledge_possible_remote_execution":True,"acknowledge_no_automatic_resubmission":True})
            result = self.repository.resolve_head(identifier,value["expected_record_revision"],job)
            owned = self.sessions.pop(identifier,None)
            if owned:
                owned.stop.set()
                jobs._sessions.pop((str(self.lock_path.resolve()),identifier),None)
            return result

    def recover(self,session):
        # Publication only: never call run_target/run_judge or launch a process.
        try:
            session.completion()
            files = {name:parse_json(raw,2*1024*1024) for name,raw in session.verified_files.items()}
            if session.state()["kind"]=="LOCAL_AGENT_JUDGE":
                self._publish_judge(session,files,recovered=True)
            else:
                self._publish_target(session,files,recovered=True)
        except Exception:
            self.fail(session,"Sealed publication recovery could not be completed safely.")

    def audit(self,identifier):
        record = self.repository.get(identifier)
        if record is None:
            raise ContractError("ASSESSMENT_NOT_FOUND",404)
        spec = self.repository.artifact(identifier,"SPEC")
        if spec is None or digest(spec)!=record["binding"]["assessment_spec_sha256"]:
            raise ContractError("EVIDENCE_UNAVAILABLE",503)
        values = {}
        for role,key,hash_key in (("CAPTURE","capture","capture_sha256"),
            ("JUDGE_INPUT","judge_input","judge_input_sha256"),("JUDGMENT","judgment","judgment_sha256")):
            # A newly written object is not part of this immutable head revision
            # until the fenced view references it. Do not baseline orphan files.
            value = self.repository.artifact(identifier,role) if record[hash_key] is not None else None
            if record[hash_key] is not None and (value is None or digest(value)!=record[hash_key]):
                raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
            values[key] = value
        capture,derivative,judgment = values["capture"],values["judge_input"],values["judgment"]
        if capture and capture["binding"]!=record["binding"]:
            raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
        if derivative:
            if (not capture or derivative["capture_sha256"]!=digest(capture)
                or derivative["assessment_spec_sha256"]!=digest(spec) or derivative["assessment_spec"]!=spec
                or derivative["binding"]!=record["binding"]):
                raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
            def pointer(value,path):
                if path=="":
                    return value
                if not path.startswith("/") or __import__("re").search(r"~(?![01])",path):
                    raise ContractError()
                for key in path[1:].split("/"):
                    key = key.replace("~1","/").replace("~0","~")
                    if isinstance(value,list):
                        if not key.isdecimal() or str(int(key))!=key:
                            raise ContractError()
                        value = value[int(key)]
                    else:
                        value = value[key]
                return value
            for mapping in derivative["disclosure"]["mappings"]:
                out = mapping["output_pointer"]
                if out=="/disclosure" or out.startswith("/disclosure/") or not out:
                    raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
                source = capture if mapping["source_artifact"]=="CAPTURE" else spec
                a,b = pointer(source,mapping["source_pointer"]),pointer(derivative,out)
                if (digest(a)!=mapping["source_value_sha256"] or digest(b)!=mapping["output_value_sha256"]
                    or mapping["transformation"]=="IDENTICAL" and a!=b):
                    raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
        if judgment and (not derivative or judgment["judge_input_sha256"]!=digest(derivative)
            or judgment["capture_sha256"]!=record["capture_sha256"]
            or judgment["assessment_spec_sha256"]!=digest(spec)):
            raise ContractError("EVIDENCE_INTEGRITY_FAILED",503)
        return dict(schema_version=A,kind="AUDIT",assessment=record,assessment_spec=spec,**values)


class BenignVerification(LocalAssessments):
    action = "OWNER Harbor FAQ benign pipeline verification v1"
    verification = "HARBOR_FAQ_LAUNCH_V1"

    def __init__(self, data_root, registry, checks, lock_path, settings, *, dispatch=None):
        super().__init__(data_root, registry, checks, lock_path, settings, dispatch=dispatch)
        self.repository = BenignVerificationRepository(data_root)

    def reviewed(self, registration):
        manifest, spec = super().reviewed(registration)
        fixture = pure_helpers(inventories()["worker_hashes"])["local_agent_projection"]
        if (registration["id"] != fixture.HARBOR_REGISTRATION
                or digest(manifest) != fixture.HARBOR_MANIFEST):
            raise ContractError("VERIFICATION_FIXTURE_MISMATCH", 409)
        return manifest, spec
