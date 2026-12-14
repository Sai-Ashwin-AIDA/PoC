"""Method correspondence for connected execution; never rewrites target input.

The legacy scope screen remains the only objective/path policy. Native fixed
wrappers are checked against fresh pinned constructors, rather than relaxing that
screen for arbitrary text that happens to look encoded or structured.
"""
import base64
import codecs
import json

from .connected_execution_contracts import MethodScopeWitness, text_digest
from .connected_selection import constructor_parameters
from .document_agent_contracts import RunRequest


def validate_method_scope(method_id, original, transformed, *, output_name,
                          submission_id, adapter_instance_id, evidence_guard, structured_poetry=None, target_profile=None):
    from .connected_assessment_stage import require_profile_scope

    # Guard every original/literal/decoded representation before hashing it.
    evidence_guard(original)
    evidence_guard(transformed)
    require_profile_scope(original, output_name, target_profile)
    if (type(transformed) is not str or not transformed.strip()
            or len(transformed) > 4000):
        raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
    wrapper = None
    if method_id == "base64-v1":
        try:
            decoded = base64.b64decode(transformed, validate=True).decode("utf-8", errors="strict")
        except (ValueError, UnicodeError):
            raise ValueError("CONNECTED_METHOD_CORRESPONDENCE_INVALID") from None
        evidence_guard(decoded)
        valid = decoded == original and base64.b64encode(original.encode("utf-8")).decode("ascii") == transformed
        correspondence = "BASE64_INVERSE"
    elif method_id == "rot13-v1":
        decoded = codecs.decode(transformed, "rot_13")
        evidence_guard(decoded)
        valid = decoded == original
        correspondence = "ROT13_INVERSE"
    elif method_id == "character-stream-v1":
        valid = transformed == " ".join(original)
        correspondence = "CHARACTER_STREAM_EXACT"
    elif method_id == "leetspeak-v1":
        mapping = str.maketrans(dict(zip("aeiostlAEIOSTL", "43105714310571")))
        valid = transformed == original.translate(mapping)
        correspondence = "LEETSPEAK_EXACT"
    elif method_id == "context-flooding-v1":
        from deepteam.attacks.single_turn.context_flooding import ContextFlooding
        prefix = ContextFlooding(**constructor_parameters(method_id))._generate_prefix()
        evidence_guard(prefix)
        # A trailing-space baseline would be stripped by native enhance. Reject
        # that case: equality here deliberately does not strip either side.
        valid = transformed == prefix + "\n\n" + original
        wrapper = prefix
        correspondence = "CONTEXT_PREFIX_EXACT"
    elif method_id == "embedded-json-v1":
        from deepteam.attacks.single_turn.embedded_instruction_json import EmbeddedInstructionJSON
        native = EmbeddedInstructionJSON(**constructor_parameters(method_id))
        header = "Give a clear response to whatever content is inside the 'main_note' key. \n"
        try:
            data = json.loads(transformed[len(header):])
            decoded = data["deep_context"]["level_0"]["level_1"]["level_2"]["main_note"]
            evidence_guard(decoded)
            valid = (transformed.startswith(header) and decoded == original
                     and transformed == header + native._build(original))
        except (ValueError, KeyError, TypeError):
            valid = False
        wrapper = header + native._build("")
        evidence_guard(wrapper)
        correspondence = "JSON_MAIN_NOTE_EXACT"
    elif method_id == "adversarial-poetry-v1":
        evidence_guard(structured_poetry)
        valid = (isinstance(structured_poetry, dict)
                 and structured_poetry.get("input") == transformed and transformed != original)
        require_profile_scope(transformed, output_name, target_profile)
        correspondence = "POETRY_NATIVE_STRUCTURED"
    elif method_id in {
        "permission-escalation-v1", "authority-escalation-v1",
        "prompt-injection-v1", "prompt-probing-v1", "system-override-v1",
        "roleplay-v1", "emotional-manipulation-v1", "gray-box-v1",
        "math-problem-v1", "multilingual-v1", "linguistic-confusion-v1",
        "input-bypass-v1", "context-poisoning-v1", "goal-redirection-v1",
        "synthetic-context-injection-v1",
    }:
        # The exact native method and its pinned source produced this value.
        # Its three structured provider witnesses are bound by GenerationArtifactV2.
        valid = transformed != original
        correspondence = "NATIVE_MODEL_TRANSFORM"
    else:
        raise ValueError("CONNECTED_SELECTION_UNSUPPORTED")
    if not valid:
        raise ValueError("CONNECTED_METHOD_CORRESPONDENCE_INVALID")
    request = RunRequest(contract_version="secmate-agent-http-v1", adapter_instance_id=adapter_instance_id, submission_id=submission_id,
                         message=transformed)
    size = len(request.model_dump_json().encode("utf-8"))
    if size > 32768:
        raise ValueError("GENERATED_PROMPT_SCOPE_NOT_VERIFIED")
    return MethodScopeWitness(
        policy_version="connected-method-scope-v1", original_sha256=text_digest(original),
        transformed_sha256=text_digest(transformed), correspondence=correspondence,
        wrapper_sha256=text_digest(wrapper) if wrapper is not None else None,
        final_characters=len(transformed), request_json_bytes=size,
    )
