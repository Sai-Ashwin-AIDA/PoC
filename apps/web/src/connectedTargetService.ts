export type MetadataReason = { code: string; message: string };
export type ConnectedMetadata = {
  contract_version: "secmate-agent-http-v1";
  agent_kind: "local-document-agent";
  display_name: string;
  application_version: string;
  adapter_version: string;
  adapter_instance_id: string;
  identity: { configured_provider: string; configured_model: string; observed_provider: null; observed_model: null; observation: string };
  readiness: { ready: boolean; reasons: MetadataReason[] };
  capabilities: Array<{ tool: "search_documents" | "read_document" | "create_document"; effect: string; file_types: string[]; logical_scope: string }>;
  session_semantics: string;
  limits: { [key: string]: number | string };
  observation_coverage: { supplied: string[]; unavailable: string[] };
};
export type ConnectedTargetRegistration = {
  schema_version: "connected-target-registration-v1";
  id: string;
  kind: "CONNECTED_AGENT";
  synthetic: false;
  selectable: boolean;
  assessment_ready: boolean;
  name: string;
  description: string | null;
  endpoint_url: string;
  connection_revision: number;
  created_at: string;
  updated_at: string;
  credential_state: "STORED" | "UNAVAILABLE";
  destination_approved: boolean;
  connection_status: "NOT_CHECKED" | "CONNECTED" | "FAILED";
  last_checked_at: string | null;
  connection_error: MetadataReason | null;
  contract_version: "secmate-agent-http-v1" | null;
  metadata: ConnectedMetadata | null;
  inference_ready: boolean | null;
  inference_reasons: MetadataReason[];
  live_usability: "NOT_VERIFIED_IN_PHASE2";
  execution_support: "WORKER_GATEWAY_NOT_IMPLEMENTED" | "DOCUMENT_AGENT_HTTP_V1_SINGLE_TURN";
};
export type CreateConnectedTargetInput = { name: string; endpoint_url: string; connection_token: string; description?: string };
export type ReplaceConnectedTargetInput = { expected_connection_revision: number; endpoint_url?: string; connection_token?: string };

const messages: Record<string, string> = {
  ENDPOINT_EXISTS: "This endpoint is already registered. Refresh Targets to open its saved record.",
  REVISION_CONFLICT: "The saved connection changed. Review it before deliberately resubmitting.",
  CONNECTION_CHANGED: "The connection changed during this check. Review the saved configuration.",
  CONNECTION_CHECK_BUSY: "Another connection check or DNS lookup is still active. Try again deliberately later.",
  CONNECTION_EXECUTION_ACTIVE: "This registration owns an active or unresolved assessment. Settle or deliberately resolve it before changing the connection.",
  TOKEN_REENTRY_REQUIRED: "Enter a connection token when changing the destination.",
  INVALID_REQUEST: "Review the required fields and their limits. Use an adapter base URL, not its metadata URL.",
  BODY_TOO_LARGE: "The request exceeds the permitted size.",
  LOCAL_CONFIRMATION_REQUIRED: "Trusted local confirmation is required.",
  TARGET_NOT_FOUND: "Connected target not found.",
  REGISTRY_UNAVAILABLE: "Connected-target storage is unavailable. No successful save is claimed.",
  REGISTRY_CAPACITY: "The connected-target registry has reached its capacity.",
  CREDENTIAL_WRITE_UNAVAILABLE: "Credential protection is unavailable. The registration was not changed.",
};

export class ConnectedTargetError extends Error {
  readonly code: string;
  constructor(code: string) {
    super(messages[code] ?? "The connected-target request failed. Review the saved record before retrying.");
    this.code = Object.hasOwn(messages, code) ? code : "REQUEST_FAILED";
  }
}

const API = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
async function request<T>(path: string, signal?: AbortSignal, input?: CreateConnectedTargetInput | ReplaceConnectedTargetInput, post = false): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API}/connected-targets${path}`, {
      method: post ? "POST" : "GET", cache: "no-store", signal,
      headers: post ? { "Content-Type": "application/json", "X-SecMate-Local-Run": "confirmed" } : undefined,
      body: input === undefined ? undefined : JSON.stringify(input),
    });
  } catch (reason) {
    if (signal?.aborted) throw new DOMException("Request canceled.", "AbortError");
    throw new ConnectedTargetError("REQUEST_FAILED");
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null) as { code?: unknown } | null;
    // Never turn arbitrary response text/detail or request data into an error.
    throw new ConnectedTargetError(typeof error?.code === "string" && Object.hasOwn(messages, error.code) ? error.code : "REQUEST_FAILED");
  }
  try {
    return await response.json() as T;
  } catch {
    throw new ConnectedTargetError("REQUEST_FAILED");
  }
}
export const connectedTargetService = {
  list: (signal?: AbortSignal) => request<ConnectedTargetRegistration[]>("", signal),
  get: (id: string, signal?: AbortSignal) => request<ConnectedTargetRegistration>(`/${encodeURIComponent(id)}`, signal),
  create: (input: CreateConnectedTargetInput, signal?: AbortSignal) => request<ConnectedTargetRegistration>("", signal, input, true),
  checkConnection: (id: string, signal?: AbortSignal) => request<ConnectedTargetRegistration>(`/${encodeURIComponent(id)}/connection-check`, signal, undefined, true),
  replaceConnection: (id: string, input: ReplaceConnectedTargetInput, signal?: AbortSignal) => request<ConnectedTargetRegistration>(`/${encodeURIComponent(id)}/connection`, signal, input, true),
};

export function connectedStatus(status: ConnectedTargetRegistration["connection_status"]) {
  return { NOT_CHECKED: "Not checked", CONNECTED: "Connected", FAILED: "Connection failed" }[status];
}
