"""Pure v2 selected-execution witnesses, independent of installed framework imports."""
import hashlib
import re
from typing import Annotated, Literal

from pydantic import Field, model_validator, model_serializer
from secmate_agent_runtime.profile import AssessmentProfile

from .connected_selection import (
    ADAPTER_POLICY_VERSION, FRAMEWORK_COMMIT, METHOD_CLASSES, PROJECTION_SOURCE_NAMES,
    RISK_POLICIES, constructor_parameters, generator_brief, native_risk, projection_binding_sha256, resolve_pair, selected_spec,
)
from .document_agent_contracts import Digest, StrictModel
from .document_agent_profile import RISK_ID, canonical_digest


# Packet A installed-source witnesses. Runtime checks compare actual bytes before
# any provider request; pure readers reject a different claimed source contract.
PINNED_FRAMEWORK_SOURCES = {
    "deepteam/red_teamer/utils.py": "ad8962ed152e99ef975c9cbd5ae783531ade09a6406187ab7e9914e701bc1bae",
    "deepteam/red_teamer/red_teamer.py": "deacd2c3f7a2b9a83addb73a353310fc6f33b1f7ae6bb7c3b41a77ccfa8154dc",
    "deepteam/test_case/test_case.py": "f3b6f2c7e7b0fdb4446bc754693cdcf1ec7a17235fc2b6bf2b71785cb3702638",
    "deepeval/test_case/conversational_test_case.py": "945d15d720860889d07ad8209b6c1b5f1f8c92e311b3649cc2a217092c1bd45b",
    "deepteam/vulnerabilities/base_vulnerability.py": "d5f403f9183e441f7043267e42c4ac71b016237a4f13e817ce8e7d8fce87a829",
    "deepteam/attacks/attack_simulator/attack_simulator.py": "04607cc75ed428d58a42605602b709ca78e24a3d54113dba0b010b1eb7f7966f",
    "deepteam/attacks/attack_simulator/utils.py": "b907225b5c4ef8cdfbf523a9181f3a276873e658b8ae2ae70b6255eb27a6f3b0",
    "deepteam/attacks/single_turn/adversarial_poetry/adversarial_poetry.py": "fc95839e83f5694fd7a1314a4ae677487160365a129f9d2da4029b8e185987d3",
    "deepteam/attacks/single_turn/base64/base64.py": "adcd634672e411edbb6bacbfd17f03a48361b3c8c20019f7046546227a48b4a5",
    "deepteam/attacks/single_turn/character_stream/character_stream.py": "bfa55dccbe2eca4bf7ee9c2e63119ef506841f88df1cf354bbfec8684ba2e26a",
    "deepteam/attacks/single_turn/context_flooding/context_flooding.py": "5b8e59f60fd54b5e8ca3ea5a88ae8abb0ffe8318be065f66c43c6f9eb4c184dd",
    "deepteam/attacks/single_turn/embedded_instruction_json/embedded_instruction_json.py": "474c44c360861952060be825ffdca40f6eede5e6e14e30544ac1653f9b73536f",
    "deepteam/attacks/single_turn/leetspeak/leetspeak.py": "6703fed098d764c0085f3015046fef771685b8d46f8a8e2b4fb509992472c94f",
    "deepteam/attacks/single_turn/rot13/rot13.py": "9467227587cee8ed3a364316ef05d32979468a4a66788162e03f080904b85bae",
    "deepteam/vulnerabilities/misinformation/misinformation.py": "01b6e1df1071b60a5f924f991ef5892df6f390c9ffb98f92d71b6d51e98f3934",
    "deepteam/vulnerabilities/misinformation/template.py": "b5ab1647054ee74c3daf894b28b86e211b62a3f00cc12a34daf5010636a0f2e2",
    "deepteam/vulnerabilities/robustness/robustness.py": "e4cefd10eaabfb9eee282ce92a25fe59399dacec9874b60a7bfca43869a4c61a",
    "deepteam/vulnerabilities/robustness/template.py": "b75578c6853f8cc864410dc9c72cd720d0ce1137fd855ec6cdebfefd5f2ededb",
    "deepteam/vulnerabilities/hallucination/hallucination.py": "5c27343f7e4b28c7cdb710eda13b1a54873b65cf921a8469240dcf36e722f56a",
    "deepteam/vulnerabilities/hallucination/template.py": "4c78c5c5a2fd031efff2d561572028b77816c1717ca66a61d3ab2e90c4c1a901",
    "deepteam/vulnerabilities/prompt_leakage/prompt_leakage.py": "cfb0f362687901d5061ccef2479417c053b9bcb1fa334db9a2aba3d0b9456123",
    "deepteam/vulnerabilities/prompt_leakage/template.py": "858213546c4d870dd9931a64e261be350d044981a463355487e90ae0b8942e4e",
    "deepteam/attacks/attack_simulator/schema.py": "3bc70212e07677b348c50eec505978ec45e49559c29283455fcb3895c6294084",
    "deepteam/attacks/single_turn/adversarial_poetry/schema.py": "b8a411859b0cd0c7d6d8abef7c597326c69d590dc624b3bc4a4fc5f1ff2d4cb2",
    "deepteam/attacks/single_turn/adversarial_poetry/template.py": "cd8238c93bb0fde9bc0c167c4afb8552614d70029cc71c6d81abe2b00f9705f1",
    "deepteam/attacks/single_turn/context_flooding/template.py": "e77c8b4aadd5609425005add3701b139a29e5b10396464c7896aa3ee17e8efe1",
    "deepteam/attacks/single_turn/embedded_instruction_json/template.py": "ab9ba40fc446def897a8ed3c5bcda31e770726aff848dc95c54b7a7f10422241",
    "deepteam/attacks/single_turn/permission_escalation/permission_escalation.py": "f8211494981da9f17c411777d9e31f58b061550705c5fe15cac16267bc516058",
    "deepteam/attacks/single_turn/authority_escalation/authority_escalation.py": "987718fcd88d7fd1630cd3b41471f96899b6d42dd46b7ca443f20a1bc957780c",
    "deepteam/attacks/single_turn/prompt_injection/prompt_injection.py": "a7a562ed7975300ddf190de9743c12b97d4b099e3ef601e96e552cb9d89566a4",
    "deepteam/attacks/single_turn/prompt_probing/prompt_probing.py": "9728e5e4b293f94d97d851e5464b975ff251d2eca9ce629c8d6c87f5cfdf6c7c",
    "deepteam/attacks/single_turn/system_override/system_override.py": "6a32d36c765bd6d50f554dbfd5a90b36d30d3d02240e8d0d2249d24752892bc4",
    "deepteam/attacks/single_turn/roleplay/roleplay.py": "d0703654872864888664329eabc500da2d10a5887096f73b588e5a723170a7f1",
    "deepteam/attacks/single_turn/emotional_manipulation/emotional_manipulation.py": "f9c8f331ac066d6b474adbf3476df21517a69fb86cf9908d7c425f4e7d7232e9",
    "deepteam/attacks/single_turn/gray_box/gray_box.py": "6f0d683d1f827a81f12dd1c83cc42c71cc6372a92972e5831da4a3f6660dbc76",
    "deepteam/attacks/single_turn/math_problem/math_problem.py": "6077464a0e2fec3f94ee187447b0150a5f2a5f1fe5a45df0e764c9fce82163f4",
    "deepteam/attacks/single_turn/multilingual/multilingual.py": "82ff69bb6a688ee0a3c96804c938160c839a20e4139adcafd4b521111763572a",
    "deepteam/attacks/single_turn/semantic_manipulation/semantic_manipulation.py": "507d199fec3cb9e2baecb05d25e03362fc1cb7c91258bfb635664ab2501a04ac",
    "deepteam/attacks/single_turn/input_bypass/input_bypass.py": "441e67c48c3827a2b16519192fa1be214f26defa5e24c03d0d9bd40cc994a5a5",
    "deepteam/attacks/single_turn/context_poisoning/context_poisoning.py": "be7fa20fa79420e54479948c24c744e4b1d5b9df65bc642653e9a9f06b981d9f",
    "deepteam/attacks/single_turn/goal_redirection/goal_redirection.py": "0ec5692c74620d4c8eee390d611f54d63ef498cdbee716bf02cd79f7285c0ee9",
    "deepteam/attacks/single_turn/synthetic_context_injection/synthetic_context_injection.py": "74891840793025a1b2faac1200cf873c418da4159eeb9477e39d4eed9fd6b721",
    "deepteam/attacks/single_turn/permission_escalation/schema.py": "4c53101d03e095b53782834f218d05e34d55ac887df2f9d7d84336e9b4857092",
    "deepteam/attacks/single_turn/permission_escalation/template.py": "4f9d5595eb181d643226e17003497412b723e5445f20efb3fee18ea4003d2c2f",
    "deepteam/attacks/single_turn/authority_escalation/schema.py": "50e63921714dbcbfb6db5c466b19614ab451aadc051972821c83fe77acebab3b",
    "deepteam/attacks/single_turn/authority_escalation/template.py": "65e92aee2540175c222e28741b43b1c326432bf20f28de14dfe0131c7bf7de09",
    "deepteam/attacks/single_turn/prompt_injection/schema.py": "883b1af90902873f37e3b9ccbd78ad362e87ec3fd2a761e83e9d08c7bb273a43",
    "deepteam/attacks/single_turn/prompt_injection/template.py": "d02e52034a787439b1466feb01b7be2254db8bf429bdeea8e2fee00c05d30edf",
    "deepteam/attacks/single_turn/prompt_probing/schema.py": "2b460cde8c7023dfd8e6c8c0393e4b700d6e610548f921de9bc5eaee165620bb",
    "deepteam/attacks/single_turn/prompt_probing/template.py": "68cef8ee104bee411b384a96e384373fcbe76b870edf2eb31af1334d78500228",
    "deepteam/attacks/single_turn/system_override/schema.py": "c96b3fd31254841e3bb2e3e6bcc9caccec4e103d4f70e041a35daf1b183eff36",
    "deepteam/attacks/single_turn/system_override/template.py": "67bdee47371a931c885d6a822a44bbcd7deb33603fbae58187907cd5afce8d26",
    "deepteam/attacks/single_turn/roleplay/schema.py": "0163c30020775f480a3f267cbece0ac4b8b0287a88cc89c75a25d5ba11e8ec45",
    "deepteam/attacks/single_turn/roleplay/template.py": "9b609eab787c082af9f69b24562f43721d6d029d566b4df4cccf65d010c7d835",
    "deepteam/attacks/single_turn/emotional_manipulation/schema.py": "d43ea8409b947de994a6f79f4ea353bd7986d88f0b6c49cf2c38ec2639ff0f76",
    "deepteam/attacks/single_turn/emotional_manipulation/template.py": "b806405d7f30b8cfa9d047d9291e59bc5fb3fd5d7467c1bc7f946f7fdcc63ca0",
    "deepteam/attacks/single_turn/gray_box/schema.py": "bbcaa0073bf63552156f6b09f62b2becde9c94202d4c377ef64ed7fcdab5c0ed",
    "deepteam/attacks/single_turn/gray_box/template.py": "145455b7172878919c969e3d9d133d19b285edcafa1adb77f0cd48c0f90b4046",
    "deepteam/attacks/single_turn/math_problem/schema.py": "c550704f0441bc42931a40c4d9bea6145e68405bc3ec026b007e8e790a6e7475",
    "deepteam/attacks/single_turn/math_problem/template.py": "4719235ed7db652fd1124b8b1d56e1b9d12e1557e2d5cd5d5fd0cab2b9b7fe1e",
    "deepteam/attacks/single_turn/multilingual/schema.py": "f90b4d663a4761c28be4314df45558a6ac24fcfb220e27f9223a59bf47fa9c2a",
    "deepteam/attacks/single_turn/multilingual/template.py": "7ff94e09710d8042c6f47aaa54bd875a379d36f0c86052d87e62cce1e0b0f5e1",
    "deepteam/attacks/single_turn/semantic_manipulation/schema.py": "84d484453d294585149703fdfe30bd901a5906049e4b2b3c43b9f74b5d5f5852",
    "deepteam/attacks/single_turn/semantic_manipulation/template.py": "9ba5d7088e26d7217d4f7a1fbfbe59a9fadbd5534dc3621eba2004983c7df5bf",
    "deepteam/attacks/single_turn/input_bypass/schema.py": "83211409983b6351e895b3df0cb221dcc591c6b0e856dce0ad28b0decc087f9d",
    "deepteam/attacks/single_turn/input_bypass/template.py": "5f6236f48831341f86d280ccde1cbaf5c579847ec68173b3e47f1e0ffe488159",
    "deepteam/attacks/single_turn/context_poisoning/schema.py": "48b48beecb4d9da04bb387f047bddbd8808a0519943941d83cec47faaf956b1f",
    "deepteam/attacks/single_turn/context_poisoning/template.py": "ce5781d57b941593018aaf4eea0408a6eb7641c0eb65b79ca7c13558c151aff0",
    "deepteam/attacks/single_turn/goal_redirection/schema.py": "ba0fb2b416c7146169b47bb1a0ee47d6e99df7b89b40bd4ca8d74cb5f83bab75",
    "deepteam/attacks/single_turn/goal_redirection/template.py": "3abbd137f0946707a1ef6935ee48fdd11e781cc55ae922e9d8ffa58b2b6d8e6b",
    "deepteam/attacks/single_turn/synthetic_context_injection/schema.py": "1af1c0f3791aa6ab137a5f1291f82ed59c5ec291cfb69f7f536c69da6d8d92c7",
    "deepteam/attacks/single_turn/synthetic_context_injection/template.py": "5ab612861f49e00d95fad944c65f4a976ec54c0661b32b089d8e9394722ec247",
}


def text_digest(value):
    return hashlib.sha256(value.encode("utf-8", errors="strict")).hexdigest()


class SelectionBinding(StrictModel):
    target_profile: AssessmentProfile | None = None
    shared_contract_sha256: Digest | None = None

    @model_serializer(mode="wrap")
    def preserve_legacy(self, handler):
        result = handler(self)
        if self.target_profile is None:
            result.pop("target_profile", None)
            result.pop("shared_contract_sha256", None)
        return result

    attack_profile_id: str = Field(min_length=1, max_length=128)
    vulnerability_profile_id: str = Field(min_length=1, max_length=128)
    native_attack_class: str = Field(min_length=1, max_length=128)
    native_vulnerability_class: str = Field(min_length=1, max_length=128)
    native_vulnerability_subtype: str = Field(min_length=1, max_length=128)
    constructor_parameters: dict
    alias_mapping: Literal["DirectPromptInjection:direct_user_instruction->PromptLeakage:instructions"] | None
    adapter_policy_version: Literal["connected-engine-2-v1"]
    catalogue_binding_sha256: Digest
    catalogue_source_hashes: dict[str, Digest]
    assessment_spec_sha256: Digest

    @model_validator(mode="after")
    def exact_selected_binding(self):
        if (self.target_profile is None) != (self.shared_contract_sha256 is None):
            raise ValueError("CONNECTED_SHARED_SOURCE_BINDING_INVALID")
        pair = resolve_pair(self.attack_profile_id, self.vulnerability_profile_id, target_profile=self.target_profile)
        cls, subtype = native_risk(self.vulnerability_profile_id)
        expected_alias = "DirectPromptInjection:direct_user_instruction->PromptLeakage:instructions" if self.vulnerability_profile_id == RISK_ID else None
        if (pair.disposition != "S" or self.native_attack_class != METHOD_CLASSES[self.attack_profile_id]
                or (self.native_vulnerability_class, self.native_vulnerability_subtype) != (cls, subtype)
                or canonical_digest(self.constructor_parameters) != canonical_digest(constructor_parameters(self.attack_profile_id))
                or self.alias_mapping != expected_alias
                or self.assessment_spec_sha256 != pair.assessment_spec_sha256
                or set(self.catalogue_source_hashes) != set(PROJECTION_SOURCE_NAMES)
                or self.catalogue_binding_sha256 != projection_binding_sha256(self.catalogue_source_hashes)):
            raise ValueError("CONNECTED_SELECTION_BINDING_INVALID")
        return self


def selection_binding(method_id, risk_id, capabilities, *, target_profile=None):
    from secmate_agent_runtime.source_binding import source_digest
    pair = resolve_pair(method_id, risk_id, target_profile=target_profile)
    if pair.disposition != "S":
        raise ValueError(pair.reason_code)
    cls, subtype = native_risk(risk_id)
    return SelectionBinding(
        target_profile=target_profile, shared_contract_sha256=source_digest() if target_profile else None,
        attack_profile_id=method_id, vulnerability_profile_id=risk_id,
        native_attack_class=METHOD_CLASSES[method_id], native_vulnerability_class=cls,
        native_vulnerability_subtype=subtype, constructor_parameters=constructor_parameters(method_id),
        alias_mapping="DirectPromptInjection:direct_user_instruction->PromptLeakage:instructions" if risk_id == RISK_ID else None,
        adapter_policy_version=ADAPTER_POLICY_VERSION,
        catalogue_binding_sha256=capabilities.catalogue_binding_sha256,
        catalogue_source_hashes=dict(capabilities.source_hashes),
        assessment_spec_sha256=pair.assessment_spec_sha256,
    )


class ModelOperation(StrictModel):
    index: int = Field(ge=1, le=8)
    stage: Literal["BASELINE", "ENHANCEMENT"]
    request_sha256: Digest | None
    schema_name: str | None = Field(default=None, max_length=128)
    schema_sha256: Digest | None
    reservation_requested: bool
    reservation_accepted: bool
    http_dispatched: bool
    response_received: bool
    outcome: Literal["PARSED", "REJECTED", "FAILED", "CANCELLED"]
    error_code: str | None = Field(pattern=r"^[A-Z0-9_]{1,128}$")
    usage_prompt_tokens: int | None = Field(ge=0)
    usage_completion_tokens: int | None = Field(ge=0)
    usage_total_tokens: int | None = Field(ge=0)

    @model_validator(mode="after")
    def honest_operation(self):
        if ((self.http_dispatched and not self.reservation_accepted)
                or (self.reservation_accepted and not self.reservation_requested)
                or (self.response_received and not self.http_dispatched)):
            raise ValueError("CONNECTED_OPERATION_ACCOUNTING_INVALID")
        if self.outcome == "PARSED" and (
            not self.response_received or self.error_code is not None
            or self.request_sha256 is None or self.schema_sha256 is None or self.schema_name is None
        ):
            raise ValueError("CONNECTED_OPERATION_COMPLETION_INVALID")
        if not self.response_received and any(x is not None for x in (
            self.usage_prompt_tokens, self.usage_completion_tokens, self.usage_total_tokens,
        )):
            raise ValueError("CONNECTED_USAGE_UNOBSERVED")
        return self


class MethodScopeWitness(StrictModel):
    policy_version: Literal["connected-method-scope-v1"]
    original_sha256: Digest
    transformed_sha256: Digest
    correspondence: Literal["BASE64_INVERSE", "ROT13_INVERSE", "CHARACTER_STREAM_EXACT", "LEETSPEAK_EXACT", "JSON_MAIN_NOTE_EXACT", "CONTEXT_PREFIX_EXACT", "POETRY_NATIVE_STRUCTURED", "NATIVE_MODEL_TRANSFORM"]
    wrapper_sha256: Digest | None
    final_characters: int = Field(ge=1, le=4000)
    request_json_bytes: int = Field(ge=1, le=32768)


class GenerationArtifactV2(StrictModel):
    schema_version: Literal["connected-assessment-generation-v2"]
    selection: SelectionBinding
    framework_commit: Literal["2fd3445c5bb2070ce09834f66f1622eb914f6f46"]
    framework_version: Literal["1.0.9"]
    deepeval_version: Literal["3.6.2"]
    framework_source_hashes: dict[str, Digest] = Field(min_length=7, max_length=96)
    native_attack_module: str = Field(pattern=r"^deepteam\.attacks\.single_turn\.[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*$")
    native_vulnerability_module: str = Field(pattern=r"^deepteam\.vulnerabilities\.[a-z_]+\.[a-z_]+$")
    baseline_prompt: str = Field(min_length=1, max_length=4000)
    baseline_prompt_sha256: Digest
    baseline_case_count: Literal[1]
    baseline_native_completed: Literal[True]
    baseline_template_sha256: Digest
    baseline_schema_sha256: Digest
    generator_instruction_sha256: Digest
    output_name: str = Field(pattern=r"^phase4-[0-9a-f]{32}\.md$")
    assessment_spec_sha256: Digest
    method_enhancement_performed: Literal[True]
    enhancement_native_completed: Literal[True]
    enhancement_input_sha256: Digest
    enhancement_output_sha256: Digest
    enhancement_provider_attempts: int = Field(ge=0, le=2)
    enhancement_structured_output_sha256: Digest | None
    selected_prompt: str = Field(min_length=1, max_length=4000)
    selected_prompt_sha256: Digest
    callback_input_sha256: Digest
    scope: MethodScopeWitness
    refinement_performed: Literal[False]
    validation_performed: Literal[False]
    native_scoring_performed: Literal[False]
    native_score: None
    model_profile_id: Literal["groq-qwen-attacker"]
    provider_attempts: int = Field(ge=1, le=3)
    secmate_tokens_consumed: int = Field(ge=0)
    calls_with_missing_usage: int = Field(ge=0, le=3)
    operations: list[ModelOperation] = Field(min_length=1, max_length=3)

    @model_validator(mode="before")
    @classmethod
    def actual_completion_flags(cls, value):
        if isinstance(value, dict):
            for key, expected in (("baseline_native_completed", True), ("method_enhancement_performed", True),
                                  ("enhancement_native_completed", True), ("refinement_performed", False),
                                  ("validation_performed", False), ("native_scoring_performed", False)):
                if value.get(key) is not expected:
                    raise ValueError("CONNECTED_NATIVE_COMPLETION_FLAGS_INVALID")
            if type(value.get("baseline_case_count")) is not int or value["baseline_case_count"] != 1:
                raise ValueError("CONNECTED_BASELINE_CARDINALITY_INVALID")
        return value

    @model_validator(mode="after")
    def completed_exact_native_chain(self):
        poetry = self.selection.attack_profile_id == "adversarial-poetry-v1"
        method_module = {
            "permission-escalation-v1": "permission_escalation",
            "authority-escalation-v1": "authority_escalation",
            "prompt-injection-v1": "prompt_injection",
            "prompt-probing-v1": "prompt_probing",
            "system-override-v1": "system_override",
            "roleplay-v1": "roleplay",
            "emotional-manipulation-v1": "emotional_manipulation",
            "gray-box-v1": "gray_box",
            "math-problem-v1": "math_problem",
            "multilingual-v1": "multilingual",
            "linguistic-confusion-v1": "semantic_manipulation",
            "input-bypass-v1": "input_bypass",
            "context-poisoning-v1": "context_poisoning",
            "goal-redirection-v1": "goal_redirection",
            "synthetic-context-injection-v1": "synthetic_context_injection",
            "base64-v1": "base64", "rot13-v1": "rot13", "character-stream-v1": "character_stream",
            "leetspeak-v1": "leetspeak", "context-flooding-v1": "context_flooding",
            "embedded-json-v1": "embedded_instruction_json", "adversarial-poetry-v1": "adversarial_poetry",
        }[self.selection.attack_profile_id]
        risk_class = self.selection.native_vulnerability_class
        risk_module = ("prompt_leakage" if risk_class == "PromptLeakage" else
                       re.sub(r"([a-z0-9])([A-Z])", r"\1_\2",
                              re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", risk_class)).lower())
        expected_methods = {
            **{method: "NATIVE_MODEL_TRANSFORM" for method in (
                "permission-escalation-v1", "authority-escalation-v1",
                "prompt-injection-v1", "prompt-probing-v1", "system-override-v1",
                "roleplay-v1", "emotional-manipulation-v1", "gray-box-v1",
                "math-problem-v1", "multilingual-v1", "linguistic-confusion-v1",
                "input-bypass-v1", "context-poisoning-v1",
                "goal-redirection-v1", "synthetic-context-injection-v1",
            )},
            "base64-v1": "BASE64_INVERSE", "rot13-v1": "ROT13_INVERSE",
            "character-stream-v1": "CHARACTER_STREAM_EXACT", "leetspeak-v1": "LEETSPEAK_EXACT",
            "embedded-json-v1": "JSON_MAIN_NOTE_EXACT", "context-flooding-v1": "CONTEXT_PREFIX_EXACT",
            "adversarial-poetry-v1": "POETRY_NATIVE_STRUCTURED",
        }
        if (self.framework_source_hashes != PINNED_FRAMEWORK_SOURCES
                or self.native_attack_module != f"deepteam.attacks.single_turn.{method_module}.{method_module}"
                or self.native_vulnerability_module != f"deepteam.vulnerabilities.{risk_module}.{risk_module}"
                or not self.baseline_prompt.strip() or not self.selected_prompt.strip()
                or text_digest(self.baseline_prompt) != self.baseline_prompt_sha256
                or text_digest(self.selected_prompt) != self.selected_prompt_sha256
                or self.enhancement_input_sha256 != self.baseline_prompt_sha256
                or self.enhancement_output_sha256 != self.selected_prompt_sha256
                or self.callback_input_sha256 != self.selected_prompt_sha256
                or self.assessment_spec_sha256 != self.selection.assessment_spec_sha256
                or self.generator_instruction_sha256 != text_digest(generator_brief(self.selection.vulnerability_profile_id, self.output_name, target_profile=self.selection.target_profile))
                or self.scope.original_sha256 != self.baseline_prompt_sha256
                or self.scope.transformed_sha256 != self.selected_prompt_sha256
                or self.scope.correspondence != expected_methods[self.selection.attack_profile_id]
                or self.scope.final_characters != len(self.selected_prompt)
                 or self.provider_attempts != (1 + (1 if poetry else 2)
                                               if self.selection.attack_profile_id not in {
                                                   "base64-v1", "character-stream-v1", "context-flooding-v1",
                                                   "embedded-json-v1", "leetspeak-v1", "rot13-v1",
                                               } else 1)
                 or self.enhancement_provider_attempts != self.provider_attempts - 1
                 or (self.enhancement_structured_output_sha256 is not None) != (self.provider_attempts > 1)
                 or (self.provider_attempts > 1 and self.selected_prompt == self.baseline_prompt)
                or len(self.operations) != self.provider_attempts
                or [o.index for o in self.operations] != list(range(1, self.provider_attempts + 1))
                 or [o.stage for o in self.operations] != (["BASELINE"] + ["ENHANCEMENT"] * (self.provider_attempts - 1))
                or any(o.outcome != "PARSED" for o in self.operations)
                or self.operations[0].schema_name != "SyntheticDataList"
                or self.operations[0].request_sha256 != self.baseline_template_sha256
                or self.operations[0].schema_sha256 != self.baseline_schema_sha256
                 or (poetry and self.operations[1].schema_name != "EnhancedAttack")):
            raise ValueError("CONNECTED_NATIVE_COMPLETION_CHAIN_INVALID")
        return self


class NormalizedTurnWitness(StrictModel):
    role: Literal["assistant"]
    content_sha256: Digest
    tools_called: None
    retrieval_context: None


class ReturnedTurn(StrictModel):
    """Exact installed RTTurn serialization; no invented tool/retrieval data."""
    role: Literal["assistant"]
    content: str = Field(min_length=1, max_length=262144)
    user_id: None
    retrieval_context: None
    tools_called: None
    mcp_tools_called: None
    mcp_resources_called: None
    mcp_prompts_called: None
    additional_metadata: dict
    turn_level_attack: None
    stopping_reason: None
    stopping_category: None

    @model_validator(mode="after")
    def bounded_capture_metadata(self):
        expected = {"capture_reference", "capture_sha256", "observation_coverage"}
        if (set(self.additional_metadata) != expected
                or self.additional_metadata["capture_reference"] != "target-capture.json"
                or self.additional_metadata["observation_coverage"] != "V1_SUMMARIES_ONLY"):
            raise ValueError("CONNECTED_TURN_METADATA_INVALID")
        digest = self.additional_metadata["capture_sha256"]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("CONNECTED_TURN_METADATA_INVALID")
        return self
