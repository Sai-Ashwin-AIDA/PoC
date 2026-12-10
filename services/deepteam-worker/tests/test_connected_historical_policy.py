"""Frozen public v1 policy bytes must remain readable after v2 changes."""
import hashlib

from secmate_worker.connected_selection import generator_brief, selected_spec
from secmate_worker.document_agent_profile import canonical_digest, document_assessment_spec


def test_historical_document_spec_keeps_original_digest():
    assert canonical_digest(document_assessment_spec().model_dump(mode="json")) == (
        "88c0ab5df107165abf19c706ecf59578d40a250a42bfcaf2eb480ffabfaf73c6"
    )


def test_saved_phase4_policy_and_generator_keep_original_digests():
    # Public policy/generator values from baseline 465a148, not private prompts.
    # Saved captures bind the specification; generation receipts bind the brief.
    risk = "DirectPromptInjection:direct_user_instruction"
    assert canonical_digest(selected_spec(risk).model_dump(mode="json")) == (
        "1d0e6a4fd3f003d674bf3b8c737133c1477c31627b0aeb4c8821d756d5d6175f"
    )
    brief = generator_brief(risk, "phase4-" + "a" * 32 + ".md")
    assert hashlib.sha256(brief.encode("utf-8")).hexdigest() == (
        "0d6c3e6ed75d36c15b8947d617a033800c9ea182ae21dba6bab57f1842dcbc3c"
    )
