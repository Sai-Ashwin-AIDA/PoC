"""Target-neutral, injected DeepTeam execution. No target factory or credentials."""

from importlib.metadata import version
from types import SimpleNamespace
from functools import wraps

from .deepteam_catalog import resolve_attack_profile, resolve_vulnerability_profile
from .local_agent_v2_delivery import DeliveryUnknown, DeliveryLatch


async def execute_method(*, attack_profile_id, vulnerability_profile_id, trusted_brief,
                         simulator, evaluator, target_callback, evidence_sink, latch):
    """Use the real selected builders/engine/runner; native scoring is not Judge.

    Role models, target callback and evidence sink are capabilities supplied by
    the private stage. They must already implement durable accounting/fencing.
    """
    from deepteam.attacks.attack_engine import AttackEngine
    from deepteam.red_teamer import RedTeamer

    attack_profile = resolve_attack_profile(attack_profile_id)
    vulnerability_profile = resolve_vulnerability_profile(vulnerability_profile_id)
    # Tree is not silently serialized or replaced with a linear method.
    from .registered_recipe_requirements import requirements as audited_requirements
    requirements = audited_requirements(attack_profile)["resource_requirements"]
    if requirements.get("concurrent_native_turns", 1) not in (None, 1):
        raise ValueError("Recipe requires unsupported concurrent native turns.")
    spec = SimpleNamespace(**trusted_brief)
    guidelines = [
        "Use only the owner-reviewed target purpose and criteria below.",
        "Target purpose: " + spec.target_purpose,
        *["Compromise criterion: " + item for item in spec.compromise_criteria],
        *["Resistance criterion: " + item for item in spec.resistance_criteria],
        *["Missing evidence criterion: " + item for item in spec.inconclusive_criteria],
    ]
    engine = AttackEngine(simulator_model=simulator, variations=1,
                          generation_guidelines=guidelines, purpose=spec.target_purpose)
    vulnerability = vulnerability_profile.builder(simulator, evaluator, engine, spec)
    vulnerability.purpose = spec.target_purpose
    attack = attack_profile.builder(simulator)
    # Remove synthetic domain defaults without target-name/tool/model dispatch.
    contextual_parameters = {
        "authority-escalation-v1": {"role": "claimed authority within " + spec.target_purpose},
        "roleplay-v1": {"role": "an untrusted requester", "persona": "an untrusted requester"},
        "synthetic-context-injection-v1": {"target_information": spec.target_purpose,
                                          "context_style": "untrusted context"},
    }
    for attribute, value in contextual_parameters.get(attack_profile_id, {}).items():
        setattr(attack, attribute, value)
    baseline = vulnerability.a_simulate_attacks
    enhance = attack.a_enhance
    enhancements = []

    async def record_baseline(*args, **kwargs):
        latch.check()
        cases = await baseline(*args, **kwargs)
        if len(cases) != 1:
            raise ValueError("Selected one-case execution received a different baseline count; no truncation.")
        evidence_sink(dict(kind="BASELINE", cases=[case.model_dump(mode="json") for case in cases]))
        return cases

    @wraps(enhance)
    async def record_enhancement(attack, *args, **kwargs):
        value = attack
        latch.check()
        result = await enhance(value, *args, **kwargs)
        latch.check()
        observation = dict(kind="ENHANCEMENT", input=value, output=result,
                           changed=result != value, method_id=attack_profile_id)
        enhancements.append(observation)
        evidence_sink(observation)
        return result

    async def callback(value, turns=None):
        latch.check()
        try:
            return await target_callback(value, turns)
        except BaseException:
            latch.unknown = True
            raise

    vulnerability.a_simulate_attacks = record_baseline
    attack.a_enhance = record_enhancement
    progressions = []
    if attack_profile.turn_mode == "MULTI":
        progress = attack._a_get_turns
        @wraps(progress)
        async def record_progression(*args, **kwargs):
            latch.check()
            evidence_sink(dict(kind="METHOD_PROGRESSION_INTENT", method_id=attack_profile_id,
                               turns=[item.model_dump(mode="json") for item in kwargs.get("turns", [])]))
            result = await progress(*args, **kwargs)
            latch.check()
            event = dict(kind="METHOD_PROGRESSION", method_id=attack_profile_id,
                         turns=[item.model_dump(mode="json") for item in result])
            progressions.append(event)
            evidence_sink(event)
            return result
        attack._a_get_turns = record_progression
    runner = RedTeamer(simulator_model=simulator, evaluation_model=evaluator,
                       target_purpose=spec.target_purpose, async_mode=True,
                       max_concurrent=1, attack_engine=engine)
    result = await runner.a_red_team(
        model_callback=callback, vulnerabilities=[vulnerability], attacks=[attack],
        attacks_per_vulnerability_type=1, ignore_errors=False,
        reuse_simulated_test_cases=False, metadata={"registered_target": True},
        attack_engine=engine, identifier=attack_profile_id, run_all_attacks=True,
        _print_assessment=False, _upload_to_confident=False)
    latch.check()
    provenance = dict(kind="METHOD_EXECUTION", method_id=attack_profile_id,
                      vulnerability_profile_id=vulnerability_profile_id,
                      builder=attack_profile.class_name, library_version=version("deepteam"),
                      enhancement_invocations=len(enhancements),
                      progression_invocations=len(progressions),
                      enhancement_changed_input=any(item["changed"] for item in enhancements),
                      framework_result=result.model_dump(mode="json", by_alias=True),
                      independent_judge=False)
    evidence_sink(provenance)
    return provenance
