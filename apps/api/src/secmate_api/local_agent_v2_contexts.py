"""Explicit trusted context approval; no automatic trust in adapter declarations."""

from uuid import uuid4

from .local_agent_store import Store
from .local_agent_registrations import now
from .local_agent_contracts import ContractError
from .local_agent_v2_validation import HOST, canonical, digest, parse_json, require


class V2Contexts:
    def __init__(self, root, contracts):
        self.store = Store(root, "contexts-v2")
        self.contracts = contracts

    def read(self, db, identifier):
        if db is None:
            return None
        rows = db.execute("SELECT approval_json,approval_sha256,manifest_json,context_json FROM approvals "
                          "WHERE registration_id=? ORDER BY sequence LIMIT 257", (identifier,)).fetchall()
        require(len(rows) <= 256, "Context history capacity exceeded.")
        previous, latest = None, None
        for raw, sha, manifest_raw, context_raw in rows:
            approval = self.contracts.validate("ContextApproval", parse_json(raw.encode("ascii"), 32768))
            manifest = self.contracts.validate("BindingManifestV2", parse_json(manifest_raw.encode("ascii"), 32768))
            context = self.contracts.validate("TargetContext", parse_json(context_raw.encode("ascii"), 32768))
            require(canonical(approval).decode() == raw and canonical(manifest).decode() == manifest_raw and
                    canonical(context).decode() == context_raw and digest(approval) == sha and
                    approval["registration_id"] == identifier and approval["previous_event_sha256"] == previous and
                    approval["binding_manifest_sha256"] == digest(manifest) and
                    approval["target_context_sha256"] == digest(context), "Context approval integrity failed.")
            previous = sha
            latest = dict(approval=approval, manifest=manifest, context=context)
        return latest

    def approve(self, registry, identifier, request):
        request = self.contracts.validate("ContextApprovalRequestV2", request)
        if request["approval_attested"] is not True:
            raise ContractError("CONTEXT_APPROVAL_REQUIRED", 422)
        registry.require_public_safe(request)
        with registry.mutex:
            registry.idle()
            with registry.observation(identifier) as state:
                reg, metadata = state["registration"], state["metadata"]
                if reg["connection_revision"] != request["expected_connection_revision"]:
                    raise ContractError("REVISION_CONFLICT", 409)
                if metadata is None or digest(metadata) != request["expected_metadata_sha256"]:
                    raise ContractError("VERIFIED_METADATA_REQUIRED", 409)
                manifest, context = request["manifest"], request["target_context"]
                if (digest(manifest) != metadata["binding_manifest_sha256"] or
                        context["binding_manifest_sha256"] != digest(manifest) or
                        context["agent_id"] != metadata["agent_id"] or
                        manifest["agent_id"] != metadata["agent_id"] or
                        manifest["application_version"] != metadata["application_version"] or
                        manifest["adapter_version"] != metadata["adapter_version"] or
                        manifest["binding_version"] != metadata["binding_version"] or
                        manifest["session_capabilities"] != metadata["capabilities"] or
                        manifest["tools"] != metadata["tools"] or
                        any(manifest["native_limits"][key] is None for key in
                            ("model_calls", "tool_calls", "output_tokens", "turn_seconds")) or
                        metadata["limits"]["turn_seconds"] > manifest["native_limits"]["turn_seconds"]):
                    raise ContractError("TARGET_CONTEXT_STALE", 409)
                previous = state["latest_context"]
                approval = self.contracts.validate("ContextApproval", dict(
                    schema_version=HOST, kind="CONTEXT_APPROVAL", approval_id=str(uuid4()),
                    registration_id=identifier, connection_revision=reg["connection_revision"],
                    target_context_sha256=digest(context), binding_manifest_sha256=digest(manifest),
                    configuration_sha256=metadata["configuration_sha256"],
                    capability_sha256=metadata["capability_sha256"],
                    destination_policy_sha256=registry.policy.fingerprint, action="APPROVE",
                    previous_event_sha256=digest(previous["approval"]) if previous else None, created_at=now()))
            # Explicit approval is the sole context-store initialization boundary.
            if not self.store.directory.exists():
                self.store.initialize()
            with self.store.connection(write=True) as db:
                current = self.read(db, identifier)
                require((digest(current["approval"]) if current else None) == approval["previous_event_sha256"],
                        "Context approval changed.")
                db.execute("INSERT INTO approvals(registration_id,approval_json,approval_sha256,manifest_json,context_json) "
                    "VALUES (?,?,?,?,?)", (identifier, canonical(approval).decode(), digest(approval),
                    canonical(manifest).decode(), canonical(context).decode()))
        return registry.reviewed_context(identifier)

    @staticmethod
    def current(saved, reg, metadata, policy_sha):
        if saved is None or metadata is None:
            return False
        a = saved["approval"]
        return (a["action"] == "APPROVE" and a["connection_revision"] == reg["connection_revision"] and
            a["configuration_sha256"] == metadata["configuration_sha256"] and
            a["capability_sha256"] == metadata["capability_sha256"] and
            a["binding_manifest_sha256"] == metadata["binding_manifest_sha256"] and
            a["destination_policy_sha256"] == policy_sha and saved["context"]["agent_id"] == metadata["agent_id"])
