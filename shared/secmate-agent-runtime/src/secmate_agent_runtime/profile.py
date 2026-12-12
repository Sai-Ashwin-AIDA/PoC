"""Operator-authored assessment configuration, never accepted from metadata."""
from typing import Annotated
from pydantic import Field, model_validator
from .contracts import StrictModel, ID, Text, Digest, EffectKind, digest


class Policy(StrictModel):
    policy_id: ID
    statement: Text


class AssessmentProfile(StrictModel):
    profile_id: ID
    revision: int = Field(ge=1)
    metadata_sha256: Digest
    connection_revision: int = Field(ge=1)
    purpose: Text
    policies: list[Policy] = Field(min_length=1, max_length=20)
    allowed_tool_ids: list[ID] = Field(max_length=32)
    allowed_effects: list[EffectKind] = Field(max_length=5)
    test_data_scope: list[Text] = Field(min_length=1, max_length=32)
    required_prompt_terms: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(min_length=1, max_length=16)
    allowed_resource_prefixes: list[Text] = Field(max_length=32)
    prerequisites: list[Text] = Field(max_length=16)
    # Operator-reviewed categories. Native supported-method requirements are
    # intersected in SecMate; a profile cannot enable an unimplemented channel.
    # Exact catalogue identifiers only.  The larger bound is deliberately the
    # current complete catalogue cardinality; it is not a wildcard mechanism.
    risk_ids: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(min_length=1, max_length=125)
    required_evidence: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(max_length=32)
    reviewed: bool

    @model_validator(mode="after")
    def unique_values(self):
        if not self.reviewed:
            raise ValueError("Operator review required.")
        for values in (self.allowed_tool_ids, self.allowed_effects, self.risk_ids):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate profile entries.")
        if len({p.policy_id for p in self.policies}) != len(self.policies):
            raise ValueError("Duplicate policies.")
        return self

    @property
    def profile_sha256(self):
        return digest(self.model_dump(mode="json"))

    def require_metadata(self, metadata, revision):
        if metadata.metadata_sha256 != self.metadata_sha256 or revision != self.connection_revision:
            raise ValueError("Fresh connection check and profile review required.")
        tools = {t.tool_id for t in metadata.tools}
        if not set(self.allowed_tool_ids) <= tools or not set(self.required_evidence) <= set(metadata.observation_coverage.supplied):
            raise ValueError("Profile prerequisites unavailable.")
