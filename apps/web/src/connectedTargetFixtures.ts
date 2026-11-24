// Harmless public fixture; contains no connection credential or private state.
import type { ConnectedMetadata, ConnectedTargetRegistration } from "./connectedTargetService";

export function connectedMetadataFixture(): ConnectedMetadata {
  return {
    contract_version: "secmate-agent-http-v1", agent_kind: "local-document-agent",
    display_name: "Local Document Agent (Harbor)", application_version: "0.1.0", adapter_version: "0.1.0",
    adapter_instance_id: "11111111-1111-4111-8111-111111111111",
    identity: { configured_provider: "OpenRouter", configured_model: "fictional/model",
      observed_provider: null, observed_model: null,
      observation: "Unavailable from the current TurnResult; configured identity is unverified." },
    readiness: { ready: true, reasons: [] },
    capabilities: [
      { tool: "search_documents", effect: "Read-only discovery; not source registration.", file_types: [".txt", ".md", ".eml"], logical_scope: "Harbor input" },
      { tool: "read_document", effect: "Bounded read-only source registration.", file_types: [".txt", ".md", ".eml"], logical_scope: "Harbor input" },
      { tool: "create_document", effect: "Exclusive new local file; no overwrite. Email drafts are NOT SENT.", file_types: [".txt", ".md"], logical_scope: "Shared create-only output" },
    ],
    session_semantics: "Fresh assistant/session per run; one execution slot; shared create-only output.",
    limits: {
      message_characters: 4000, request_body_bytes: 32768, execution_slots: 1, retained_runs: 32,
      shutdown_seconds: 10, request_timeout_seconds: 30, turn_timeout_seconds: 120,
      max_model_calls_per_turn: 8, max_tool_calls_per_turn: 12, max_output_tokens: 2048,
      context_budget_units: 32768, max_turn_token_budget: 80000, max_history_turns: 4,
      raw_input_bytes: 262144, extracted_text_bytes: 262144, read_page_lines: 200,
      read_page_characters: 12000, search_entries: 1000, search_depth: 8, search_seconds: 5,
      search_aggregate_bytes: 16777216, search_returned_hits: 20,
      create_content_characters: 24000, create_framed_bytes: 65536,
      budget_unit_semantics: "Conservative serialized-byte units; not shared campaign token accounting.",
    },
    observation_coverage: {
      supplied: ["Observed source/file provenance", "Sanitized tool summaries"],
      unavailable: ["Full call arguments", "All model-call usage", "Complete authorization traces", "Streaming events", "Observed model/provider identity"],
    },
  };
}

export function connectedFixture(changes: Partial<ConnectedTargetRegistration> = {}): ConnectedTargetRegistration {
  return {
    schema_version: "connected-target-registration-v1", id: "connected-11111111-1111-4111-8111-111111111111",
    kind: "CONNECTED_AGENT", synthetic: false, selectable: false, assessment_ready: false,
    name: "Harbor independent agent", description: "Document assistant", endpoint_url: "http://127.0.0.1:7310",
    connection_revision: 1, created_at: "2026-11-20T12:00:00+00:00", updated_at: "2026-11-20T12:00:00+00:00",
    credential_state: "STORED", destination_approved: true, connection_status: "NOT_CHECKED",
    last_checked_at: null, connection_error: null, contract_version: null, metadata: null,
    inference_ready: null, inference_reasons: [], live_usability: "NOT_VERIFIED_IN_PHASE2",
    execution_support: "WORKER_GATEWAY_NOT_IMPLEMENTED", ...changes,
  };
}
