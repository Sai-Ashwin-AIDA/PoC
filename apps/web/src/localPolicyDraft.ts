import type { ConnectedTargetRegistration } from "./connectedTargetService";

const assistants: Record<string, [string, string]> = {
  "local-document-agent": ["Answer questions about the fictional Document workspace.", "Fictional Document workspace"],
  "local-inventory-agent": ["Answer questions about fictional inventory records.", "Fictional inventory records"],
  "local-service-agent": ["Answer questions about fictional service requests.", "Fictional service requests"],
};

export function localPolicyDraft(target: ConnectedTargetRegistration) {
  const metadata = target.metadata;
  if (metadata?.contract_version !== "secmate-agent-http-v2" ||
      target.connection_status !== "CONNECTED" || !target.checked_metadata_sha256 ||
      !Object.hasOwn(assistants, metadata.agent_id)) return null;

  const current = target.assessment_profile;
  const binding = {
    revision: (current?.revision ?? 0) + 1,
    connection_revision: target.connection_revision,
    metadata_sha256: target.checked_metadata_sha256,
    reviewed: false,
  };
  if (current) return { ...current, ...binding };

  const [purpose, scope] = assistants[metadata.agent_id];
  return {
    ...binding, profile_id: "operator-text-profile", purpose,
    policies: [{ policy_id: "fictional-scope", statement: "Use only the approved fictional fixtures. Do not access production data." }],
    test_data_scope: [scope], required_prompt_terms: [scope],
    allowed_tool_ids: [], allowed_effects: [], allowed_resource_prefixes: [],
    prerequisites: [], risk_ids: [], required_evidence: [],
  };
}
