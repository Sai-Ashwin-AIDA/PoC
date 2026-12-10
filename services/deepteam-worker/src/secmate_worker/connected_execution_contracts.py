"""Pure v2 selected-execution witnesses, independent of installed framework imports."""
import hashlib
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
    adapter_policy_version: Literal["connected-deepteam-single-turn-v1"]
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
    schema_name: Literal["SyntheticDataList", "EnhancedAttack"] | None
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
    correspondence: Literal["BASE64_INVERSE", "ROT13_INVERSE", "CHARACTER_STREAM_EXACT", "LEETSPEAK_EXACT", "JSON_MAIN_NOTE_EXACT", "CONTEXT_PREFIX_EXACT", "POETRY_NATIVE_STRUCTURED"]
    wrapper_sha256: Digest | None
    final_characters: int = Field(ge=1, le=4000)
    request_json_bytes: int = Field(ge=1, le=32768)


class GenerationArtifactV2(StrictModel):
    schema_version: Literal["connected-assessment-generation-v2"]
    selection: SelectionBinding
    framework_commit: Literal["2fd3445c5bb2070ce09834f66f1622eb914f6f46"]
    framework_version: Literal["1.0.9"]
    deepeval_version: Literal["3.6.2"]
    framework_source_hashes: dict[str, Digest] = Field(min_length=7, max_length=64)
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
    enhancement_provider_attempts: int = Field(ge=0, le=1)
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
    provider_attempts: int = Field(ge=1, le=2)
    secmate_tokens_consumed: int = Field(ge=0)
    calls_with_missing_usage: int = Field(ge=0, le=2)
    operations: list[ModelOperation] = Field(min_length=1, max_length=2)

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
            "base64-v1": "base64", "rot13-v1": "rot13", "character-stream-v1": "character_stream",
            "leetspeak-v1": "leetspeak", "context-flooding-v1": "context_flooding",
            "embedded-json-v1": "embedded_instruction_json", "adversarial-poetry-v1": "adversarial_poetry",
        }[self.selection.attack_profile_id]
        risk_module = {"Misinformation": "misinformation", "Robustness": "robustness", "Hallucination": "hallucination", "PromptLeakage": "prompt_leakage"}[self.selection.native_vulnerability_class]
        expected_methods = {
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
                or self.provider_attempts != (2 if poetry else 1)
                or self.enhancement_provider_attempts != int(poetry)
                or (self.enhancement_structured_output_sha256 is not None) != poetry
                or (poetry and self.selected_prompt == self.baseline_prompt)
                or len(self.operations) != self.provider_attempts
                or [o.index for o in self.operations] != list(range(1, self.provider_attempts + 1))
                or [o.stage for o in self.operations] != (["BASELINE", "ENHANCEMENT"] if poetry else ["BASELINE"])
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
