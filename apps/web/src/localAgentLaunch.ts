import { artifactHash } from "./localAgentEvidenceProjection";
import { localAgentService } from "./localAgentService";
import type { CatalogueEntryCapability, LocalRegistration, ReviewedLocalSpec } from "./localAgentService";

const connectionSteps: Record<string, string> = {
  DESTINATION_NOT_APPROVED: "Destination approval required. Ask the SecMate operator to approve this exact base URL, then check metadata again.",
  AUTHENTICATION_FAILED: "Adapter authentication failed. Verify the saved bearer token matches the adapter, then check metadata again.",
  INVALID_METADATA: "Metadata validation failed. Check that the adapter serves valid secmate-local-agent-http-v1 metadata.",
  METADATA_TOO_LARGE: "The adapter metadata exceeds its allowed size. Correct the adapter response before checking again.",
  CONNECTION_UNREACHABLE: "The adapter could not be reached. Start it and verify its address and port.",
  CONNECTION_TIMEOUT: "The adapter did not return metadata before the deadline. Verify it is listening, then retry explicitly.",
  REDIRECT_REJECTED: "The adapter redirected the request. Use its direct approved base URL.",
  UPSTREAM_HTTP_ERROR: "The adapter returned an unexpected HTTP status. Verify the base URL and metadata route.",
  CREDENTIAL_UNAVAILABLE: "Connection credential is unavailable; private re-entry is required.",
};

const assessmentSteps: Record<string, string> = {
  ...connectionSteps,
  CONNECTION_CHECK_REQUIRED: "Run an explicit metadata check for this saved connection.",
  OWNER_REVIEW_REQUIRED: "Complete trusted SecMate owner review for this registration and its binding manifest and assessment spec.",
  ADAPTER_INFERENCE_NOT_READY: "Resolve the adapter's local inference configuration and check metadata again.",
  ADAPTER_STARTUP_UNCONFIRMED: "Complete the adapter's current owner-local startup acknowledgment, then check metadata again.",
  ADAPTER_EXECUTION_NOT_READY: "Resolve the execution readiness reasons reported by the adapter and check metadata again.",
  GENERATOR_PROVIDER_UNCONFIGURED: "Configure the Groq generator in SecMate.",
  JUDGE_PROVIDER_UNCONFIGURED: "Configure the OpenRouter Judge in SecMate.",
  WORKER_UNAVAILABLE: "Install or restore the supported Windows SecMate worker runtime.",
  SELECTION_UNSUPPORTED: "The reviewed specification does not match the live Standard risk and method supported for registered agents.",
  ASSESSMENT_OWNERSHIP_BUSY: "Wait for the current SecMate operation to finish, then refresh saved setup.",
  ASSESSMENT_RESOLUTION_REQUIRED: "Resolve the previous assessment's ownership before starting another.",
  ASSESSMENT_SETUP_UNAVAILABLE: "SecMate could not verify assessment setup. Ask the operator to check its configuration and saved review state.",
};

export function registrationNextSteps(saved: LocalRegistration) {
  const failure = saved.connection_error?.code;
  const codes = saved.assessment_blockers ?? [];
  return [...new Set([
    ...(failure ? [connectionSteps[failure] ?? `Metadata check failed (${failure}). Inspect the adapter and retry explicitly.`] : []),
    ...codes.filter(code => !failure || (code !== "CONNECTION_CHECK_REQUIRED" && code !== failure))
      .map(code => assessmentSteps[code] ?? `SecMate admission is blocked (${code}). Ask the operator to review setup.`),
  ])];
}

export function catalogueSelection(spec: ReviewedLocalSpec, methodId: string, riskId: string) {
  const compatibility = spec.catalogue_compatibility;
  const pair = compatibility?.supported_pair;
  const supported = pair?.attack_profile_id === methodId && pair.risk_profile_id === riskId;
  const label = (entries: Record<string, CatalogueEntryCapability>, id: string) => {
    if (!Object.hasOwn(entries, id)) return "Unknown catalogue ID";
    return entries[id] === "SINGLE_TEXT"
      ? "Fits single-turn text"
      : "Requires additional target or contract capabilities";
  };
  return {
    supported,
    // Older responses retain their existing reviewed singleton but make no catalogue claim.
    launchable: compatibility ? supported : spec.execution.supported &&
      spec.assessment_spec.attack_profile_id === methodId && spec.assessment_spec.risk_profile_id === riskId,
    methodLabel: compatibility ? label(compatibility.methods, methodId) : null,
    riskLabel: compatibility ? label(compatibility.risks, riskId) : null,
  };
}

// Only a deliberate Start invokes this metadata-only check. Do it before
// reserving an intent so a stopped agent cannot manufacture a failed run/hold.
export async function checkClickedSetup(saved: LocalRegistration, spec: ReviewedLocalSpec) {
  await localAgentService.check(saved.id);
  // The POST response is projected while the check still owns admission.
  const current=await localAgentService.get(saved.id);
  if (current.id!==saved.id || current.connection_revision!==saved.connection_revision) {
    throw new Error("Registration changed during the live readiness check. Refresh saved setup.");
  }
  if (current.connection_status!=="CONNECTED") {
    throw new Error("The registered agent is unavailable. Start its local service, then explicitly check metadata. No assessment was submitted.");
  }
  const blocker=registrationBlocker(current);
  if (blocker) throw new Error(blocker+" No assessment was submitted.");
  const reviewed=await localAgentService.reviewedSpec(saved.id);
  await verifyReviewedSetup(current,reviewed);
  if (reviewed.assessment_spec_sha256!==spec.assessment_spec_sha256) {
    throw new Error("Reviewed specification changed. Refresh saved setup; no assessment was submitted.");
  }
  return {registration:current,spec:reviewed};
}

export async function verifyReviewedSetup(saved: LocalRegistration, spec: ReviewedLocalSpec) {
  if (spec.registration_id!==saved.id || spec.connection_revision!==saved.connection_revision ||
      spec.assessment_spec_sha256!==saved.owner_approval.assessment_spec_sha256 ||
      spec.binding_manifest_sha256!==saved.owner_approval.binding_manifest_sha256 ||
      await artifactHash(spec.assessment_spec)!==spec.assessment_spec_sha256) {
    throw new Error("Reviewed specification binding changed.");
  }
}

// Reasons describe observed saved state only, never guessed connectivity or authority.
export function registrationBlocker(saved: LocalRegistration | null): string {
  if (!saved) return "Current registration could not be read.";
  const next = registrationNextSteps(saved)[0];
  if (next) return next;
  if (saved.credential_state!=="STORED") return "Connection credential is unavailable; private re-entry is required.";
  if (saved.connection_status==="NOT_CHECKED") return "Metadata has not been checked for this connection revision.";
  if (saved.connection_status==="FAILED") return `Saved metadata check failed (${saved.connection_error?.code ?? "UNKNOWN"}).`;
  if (!saved.metadata) return "Current checked metadata is unavailable.";
  if (saved.owner_approval.status!=="APPROVED") return `Trusted owner review is ${saved.owner_approval.status}.`;
  if (saved.metadata.readiness.inference_ready!==true) return `Agent configuration is not ready (${saved.metadata.readiness.reasons[0]?.code ?? "UNKNOWN"}).`;
  if (!saved.metadata.admission.startup_owner_confirmed) return "Current agent instance requires owner-local startup acknowledgment.";
  if (!saved.metadata.admission.execution_ready) return `Agent admission is blocked (${saved.metadata.admission.reasons[0]?.code ?? "UNKNOWN"}).`;
  if (!saved.assessment_ready) return "Server admission is blocked (assessment_ready=false); inspect current server ownership/configuration.";
  return "";
}

export function universalLaunchBlocker(input: {
  registration: LocalRegistration | null; spec: ReviewedLocalSpec | null;
  selectedId: string; summaryRevision?: number; loading: boolean; setupError: string;
  inventoryError?: string; recoveryError?: string; recovering?: boolean; unresolvedRun?: boolean;
  storageUnavailable?: boolean; ownershipBlocker?: string;
  uncertainStart: boolean; pendingIntent: boolean; starting: boolean; runActive?: boolean;
  modeSupported: boolean; selectionKnown: boolean; budget: number;
}): string {
  if (input.starting) return "Starting the selected assessment.";
  if (input.storageUnavailable) return "Cannot retain/read launch intent in browser storage. Start is disabled; saved evidence remains available.";
  if (input.recoveryError) return "Saved historical assessment is unresolved; review its protocol/history. This is separate from current registration readiness.";
  if (input.recovering || input.unresolvedRun) return "Saved assessment readback is incomplete; review saved history before a new start.";
  if (input.uncertainStart) return "A universal start outcome is unverified. Review server history/ownership before any new intent.";
  if (input.pendingIntent) return "A previous start intent exists. Review saved history; no retry or second intent will be sent.";
  if (input.ownershipBlocker) return input.ownershipBlocker;
  if (input.runActive) return "An assessment or its ownership is still active.";
  if (input.loading) return "Loading current universal registration and reviewed specification.";
  if (input.inventoryError) return input.inventoryError;
  if (!input.registration) return input.setupError || "Current registration could not be read.";
  if (input.registration.id!==input.selectedId) return "Selected registration identity changed.";
  if (input.summaryRevision!==undefined && input.summaryRevision!==input.registration.connection_revision) {
    return "Registration revision changed. Refresh saved inventory before starting.";
  }
  const problem=registrationBlocker(input.registration);
  if (problem) return problem;
  if (input.setupError) return input.setupError;
  if (!input.spec) return "Current owner-reviewed specification is unavailable.";
  if (input.spec.registration_id!==input.selectedId ||
      input.spec.connection_revision!==input.registration.connection_revision ||
      input.spec.assessment_spec_sha256!==input.registration.owner_approval.assessment_spec_sha256 ||
      input.spec.binding_manifest_sha256!==input.registration.owner_approval.binding_manifest_sha256) {
    return "Reviewed specification binding changed. Refresh saved setup.";
  }
  if (!input.spec.execution.supported) return "The owner-reviewed specification is unsupported by this implementation.";
  if (!input.modeSupported) return "Choose Standard coverage and One step to start this assessment.";
  if (!Number.isSafeInteger(input.budget) || input.budget<1 || input.budget>262144) return "Universal SecMate input/output budget must be 1–262,144 tokens.";
  if (!input.selectionKnown || !catalogueSelection(input.spec, input.spec.assessment_spec.attack_profile_id,
      input.spec.assessment_spec.risk_profile_id).launchable) {
    return "Risk and method must match the current supported owner-reviewed specification.";
  }
  return "";
}

// Called only inside a deliberate Start click handler, after all UI barriers pass.
// The existing wire field attests that click; it is not owner/startup approval.
export function clickedStartRequest(saved: LocalRegistration, spec: ReviewedLocalSpec, budget: number) {
  const blocker=universalLaunchBlocker({registration:saved,spec,selectedId:saved.id,budget,
    loading:false,setupError:"",uncertainStart:false,pendingIntent:false,starting:false,
    modeSupported:true,selectionKnown:true});
  if (blocker) throw new Error(blocker);
  return {registration_id:saved.id,expected_connection_revision:saved.connection_revision,
    assessment_spec_sha256:spec.assessment_spec_sha256,max_total_tokens:budget,authorization_attested:true as const};
}
