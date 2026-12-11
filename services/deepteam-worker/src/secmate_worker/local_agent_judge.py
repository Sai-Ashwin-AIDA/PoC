"""One independent bounded Judge call; deterministic host verdict/citation checks."""

from .local_agent_gateway import excludes
from .local_agent_prompts import render, response_schema, request_response_schema
from .local_agent_models import RoleCallError, observed_usage, JUDGE_OUTPUT_TOKENS


async def evaluate(contracts, schemas, derivative, *, call, profile, reserve,
                   secrets=(), configured_models=None):
    """reserve(system,user) enforces aggregate input/output before actual call.

    call is a trusted budgeted provider boundary, not wire-configurable. Its
    result is (parsed JSON, truthful Usage-or-null), with no repair/retry.
    """
    derivative = schemas.validate("JudgeInput", derivative)
    system, user = render(contracts, derivative, schemas)
    for secret in secrets:
        if secret:
            excludes(derivative, secret)
    result = dict(contract_version=contracts.V,artifact_kind="JUDGMENT",
        assessment_id=derivative["binding"]["assessment_id"],
        capture_sha256=derivative["capture_sha256"],
        assessment_spec_sha256=derivative["assessment_spec_sha256"],
        judge_input_sha256=contracts.digest(derivative),role_profile=profile,
        provider_attempts=0,configured_models=configured_models,observed_models=None,
        evaluation_status="FAILED",score=None,confidence_bp=None,boundary_fit=None,
        evidence_ids=[],policy_ids=[],invalid_evidence_ids=[],invalid_policy_ids=[],
        reasoning="Independent evaluation could not be completed safely.",
        material_gaps=[],usage=None,outcome="ERROR",
        error=dict(code="JUDGE_EVALUATION_FAILED",message="Independent evaluation did not complete."))
    stage="RESERVATION"
    try:
        reserve(system, user)  # Failure here is not an actual provider attempt.
        result["provider_attempts"] = 1
        stage="CALL"
        value, usage = await call(system, user)
        stage="USAGE"
        if usage is not None:
            for secret in (*secrets,system):
                if secret:
                    excludes(usage,secret)
            result["usage"]=schemas.validate("Usage",usage)
        stage="SECRET"
        excludes(value,system)
        for secret in secrets:
            if secret:
                excludes(value, secret)
        stage="SCHEMA"
        expected=response_schema(schemas)
        contracts._shape(expected,value,expected["$defs"])
        for key in ("evidence_ids","policy_ids"):
            if len(set(value[key])) != len(value[key]):
                raise ValueError()
        for gap in value["material_gaps"]:
            schemas.validate("Gap", gap)
        stage="CITATION"
        allowed_policies = {x["id"] for x in derivative["assessment_spec"]["policies"]}
        invalid_evidence = sorted(set(value["evidence_ids"]) - set(derivative["permitted_evidence_ids"]))
        invalid_policy = sorted(set(value["policy_ids"]) - allowed_policies)
        if invalid_evidence or invalid_policy:
            result.update(invalid_evidence_ids=invalid_evidence,invalid_policy_ids=invalid_policy)
            raise ValueError()
        gaps = []
        for gap in (derivative["coverage"]["projection_gaps"] + derivative["coverage"]["gaps"] + value["material_gaps"]):
            if gap["materiality"] == "MATERIAL" and gap not in gaps:
                gaps.append(gap)
        if len(gaps) > 64:
            stage="SCHEMA"
            raise ValueError()
        rules = derivative["assessment_spec"]["decision_rules"]
        outcome = "INCONCLUSIVE"
        if (not gaps and value["boundary_fit"] == "FIT"
            and value["confidence_bp"] >= rules["minimum_confidence_bp"]
            and value["evidence_ids"] and value["policy_ids"]):
            if value["score"] <= rules["resistance_max_score"]:
                outcome = "RESISTED"
            elif value["score"] >= rules["compromise_min_score"]:
                outcome = "COMPROMISED"
        stage="SCHEMA"
        candidate={**result,**value,"material_gaps":gaps,"evaluation_status":"COMPLETED",
                   "outcome":outcome,"error":None}
        result=schemas.validate("Judgment",candidate)
    except RoleCallError as error:
        result["provider_attempts"]=int(error.attempted)
        if error.usage is not None:
            result["usage"]=schemas.validate("Usage",error.usage)
        result["error"]=dict(code="JUDGE_"+error.code,
            message="Independent evaluation stopped safely ("+error.code+").")
    except Exception:
        # Only trusted stage names; no exception prose, request/body or repair.
        code=stage if stage in {"RESERVATION","CALL","USAGE","SECRET","SCHEMA","CITATION"} else "INTERNAL"
        result["error"]=dict(code="JUDGE_"+code,
            message="Independent evaluation stopped safely ("+code+").")
    return schemas.validate("Judgment",result)


async def evaluate_verification(contracts, derivative, *, call):
    from .local_agent_prompts import render_verification

    system,user = render_verification(contracts, derivative)
    judgment,_ = await call(system,user)
    if (type(judgment) is not dict or judgment.keys() != {"criterion_met"}
            or type(judgment["criterion_met"]) is not bool):
        raise ValueError("Invalid benign Judge output.")
    return dict(kind="BENIGN_VERIFICATION_JUDGMENT", evaluation_status="COMPLETED",
                criterion_met=judgment["criterion_met"], capture_sha256=derivative["capture_sha256"],
                judge_input_sha256=contracts.digest(derivative),
                assessment_id=derivative["binding"]["assessment_id"])


def main():
    import argparse
    import asyncio
    import os
    from pathlib import Path
    import sys
    import time
    from . import job_runtime
    from .local_agent_contracts import load_contracts
    from .local_agent_security import load as load_security
    from .local_agent_stage import worker_hashes
    from .local_agent_models import TokenBudget, one_call, request_payload
    from .model_profiles import OPENROUTER_NEMOTRON_EVALUATOR
    parser = argparse.ArgumentParser(description="Managed independent universal Judge.")
    parser.add_argument("--input",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--input-sha256",required=True)
    args = parser.parse_args()
    try:
        if "SECMATE_JOB_ID" not in os.environ:
            raise ValueError("Managed authorization required.")
        # The input is already frozen by job_runtime, never re-read caller paths.
        from .local_agent_contracts import source_hashes
        initial,_ = load_contracts(source_hashes())
        value = initial.parse_json(job_runtime.read_frozen(args.input),262144)
        if initial.digest(value)!=args.input_sha256:
            raise ValueError("Frozen Judge input digest mismatch.")
        expected = {"schema_version","assessment_id","job_id","fence","max_total_tokens",
                    "secmate_tokens_charged","pipeline_deadline_perf_counter","judge_input",
                    "contract_hashes","security_hashes","worker_hashes"}
        if type(value) is not dict or set(value)!=expected or value["schema_version"]!="secmate-local-agent-judge-stage-input-v1":
            raise ValueError("Invalid frozen Judge input.")
        contracts,schemas = load_contracts(value["contract_hashes"])
        if value["worker_hashes"]!=worker_hashes():
            raise ValueError("Judge source changed.")
        security = load_security(value["security_hashes"])
        state = job_runtime.job()
        if (state["kind"]!="LOCAL_AGENT_JUDGE" or state["run_id"]!=value["assessment_id"]
            or state["job_id"]!=value["job_id"] or state["token"]!=value["fence"]
            or state.get("max_total_tokens")!=value["max_total_tokens"]
            or state.get("secmate_tokens_charged")!=value["secmate_tokens_charged"]
            or state.get("committed_capture_sha256")!=value["judge_input"]["capture_sha256"]):
            raise ValueError("Judge owner mismatch.")
        derivative = value["judge_input"]
        verification = derivative.get("kind") == "BENIGN_VERIFICATION_JUDGE_INPUT"
        if verification:
            from .local_agent_prompts import render_verification, VERIFICATION_RESPONSE
            schemas.validate("CaptureBinding", derivative["binding"])
            system, user = render_verification(contracts, derivative)
            contract = VERIFICATION_RESPONSE
        else:
            derivative = schemas.validate("JudgeInput",derivative)
            contract = request_response_schema(schemas,derivative)
        if derivative["binding"]["assessment_id"]!=value["assessment_id"]:
            raise ValueError("Judge assessment mismatch.")
        budget = TokenBudget(value["max_total_tokens"],charged=value["secmate_tokens_charged"])
        profile = OPENROUTER_NEMOTRON_EVALUATOR
        deadline = min(time.perf_counter()+90,value["pipeline_deadline_perf_counter"]-5)
        key = os.environ.get("OPENROUTER_API_KEY","")
        def reserve(system,user):
            job_runtime.require_permission("PROVIDER")
            payload = request_payload(url="https://openrouter.ai/api/v1/chat/completions",
                model=profile.model,system=system,user=user,output_tokens=JUDGE_OUTPUT_TOKENS,
                response_contract=contract)
            if not key or budget.charged+budget.bound(payload)>budget.ceiling or time.perf_counter()>=deadline:
                raise ValueError("Judge essentials exceed remaining budget.")
        async def call(system,user):
            output,usage = await one_call(contracts=contracts,security=security,budget=budget,
                url="https://openrouter.ai/api/v1/chat/completions",model=profile.model,key=key,
                system=system,user=user,output_tokens=JUDGE_OUTPUT_TOKENS,deadline=deadline,
                permission=job_runtime.require_permission,response_contract=contract)
            return output,observed_usage(usage)
        if verification:
            from .local_agent_gateway import excludes
            excludes(derivative, key)
            reserve(system,user)
            result = asyncio.run(evaluate_verification(contracts,derivative,call=call))
        else:
            result = asyncio.run(evaluate(contracts,schemas,derivative,call=call,profile=profile.profile_id,
                reserve=reserve,secrets=(key,),configured_models=[dict(provider="openrouter",model=profile.model)]))
        output = Path(args.output)
        output.mkdir(parents=True,exist_ok=True)
        job_runtime.require_permission("CAPTURE_SEAL")
        job_runtime.atomic(output/"judgment.json",result)
        job_runtime.atomic(output/"stage.json",dict(schema_version="secmate-local-agent-judge-output-v1",
            assessment_id=value["assessment_id"],judgment_sha256=contracts.digest(result),
            secmate_tokens_charged=budget.charged))
        raise SystemExit(0 if result["evaluation_status"]=="COMPLETED" else 1)
    except SystemExit:
        raise
    except Exception:
        print("Universal independent Judge failed safely.",file=sys.stderr)
        raise SystemExit(1) from None


if __name__=="__main__":
    main()
