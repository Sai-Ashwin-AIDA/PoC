import { useEffect, useRef, useState } from "react";
import { AssessmentSelect } from "./AssessmentSelect";
import { StandardReviewPanel } from "./StandardReviewPanel";
import { SocMateScoreSummary } from "./SocMateScoreSummary";
import { Link, useNavigate } from "react-router-dom";
import { modelConnectivityService,ModelConnectivityError } from "./modelConnectivityService";
import type {
  DeepTeamAuditReport,
  DeepTeamCatalog,
  DeepTeamRunRecord,
  PlatformCapabilities,
  ProviderStatus,
} from "./modelConnectivityService";
import {
  ACTIVE_DEEPTEAM_RUN_KEY,
  saveDeepTeamRunId,
} from "./deepTeamRunStorage";
import { assessmentDisplayName, assessmentFailureMessage, targetDisplayName } from "./displayLabels";
import { operationKey } from "./standardReview";
import { connectedTargetService, type ConnectedTargetRegistration } from "./connectedTargetService";
import { connectedAssessmentService, type ConnectedAssessmentRun } from "./connectedAssessmentService";
import { useConnectedAssessmentEvidence } from "./useConnectedAssessmentEvidence";
import { ConnectedAssessmentRunPanel } from "./ConnectedAssessmentResults";
import { rememberAssessment,currentAssessment,forgetAssessment,assessmentUrl,SYNTHETIC_ASSESSMENT_PREFIX,
  syntheticAssessmentReference,syntheticAssessmentId } from "./assessmentSession";
import { localAgentService,listAllLocalRegistrations,LocalAgentError } from "./localAgentService";
import type { LocalRegistration,RegistrationSummary,ReviewedLocalSpec } from "./localAgentService";
import type { LocalAssessment } from "./localAgentEvidenceProjection";
import { localAgentAssessmentService,LOCAL_ASSESSMENT_PREFIX,localAssessmentReference,
  reserveLocalStart,confirmLocalStart,hasUncertainLocalStart,localLaunchIntent } from "./localAgentAssessmentService";
import type { PurgedLocalAssessment } from "./localAgentAssessmentService";
import { LocalAgentAssessmentResults } from "./LocalAgentAssessmentResults";
import { catalogueSelection,checkClickedSetup,clickedStartRequest,registrationNextSteps,universalLaunchBlocker,verifyReviewedSetup } from "./localAgentLaunch";
import { LocalAgentStartIntentReview } from "./LocalAgentStartIntentReview";

const TOKEN_BUDGET_OPTIONS = [25_000, 50_000, 75_000, 100_000, 150_000, 250_000];
const SOCMATE_TARGET_ID = "synthetic-socmate-tier1";
const SYNTHETIC_CHATMATE_TARGET_ID = "secmate.synthetic-chatmate.fresh.v1";
const LOCAL_TARGET_PREFIX="local-agent:";
function savedManagedRun(restore?: string | null) {
  const current=currentAssessment();
  return restore ?? (current && (current.startsWith(LOCAL_ASSESSMENT_PREFIX) ||
    current.startsWith(SYNTHETIC_ASSESSMENT_PREFIX) || current.startsWith("connected-assessment-") ||
    /^api-run-[a-f0-9]{12}$/.test(current)) ? current : savedMonitoringRun());
}
function savedMonitoringRun() {
  try { return window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY); } catch { return null; }
}
function monitoringStorageUnavailable() {
  try { window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY); return false; } catch { return true; }
}

function record(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? value as Record<string, unknown>
    : null;
}

function records(value: unknown) {
  return Array.isArray(value)
    ? value.map(record).filter((item): item is Record<string, unknown> => Boolean(item))
    : [];
}

function isApplicableProfile(
  profile: { id: string; applicability: string; target_profile_ids: string[]; scenario_ids: string[]; target_applicability?: Record<string, { applicability: string }> },
  target: DeepTeamCatalog["target_profiles"][number] | undefined,
) {
  const targetDetail = target && profile.target_applicability?.[target.id];
  const registered = target && ("turn_mode" in profile
    ? !target.attack_profile_ids || target.attack_profile_ids.includes(profile.id)
    : !target.vulnerability_profile_ids || target.vulnerability_profile_ids.includes(profile.id));
  return Boolean(
    target &&
    registered &&
    profile.applicability === "APPLICABLE" &&
    profile.target_profile_ids.includes(target.id) &&
    profile.scenario_ids.includes(target.scenario_id) &&
    targetDetail?.applicability !== "NOT_APPLICABLE",
  );
}

function isSelectableProfile(
  catalog: DeepTeamCatalog,
  profile: DeepTeamCatalog["attack_profiles"][number] | DeepTeamCatalog["vulnerability_profiles"][number],
  target: DeepTeamCatalog["target_profiles"][number] | undefined,
) {
  if (target?.id !== SYNTHETIC_CHATMATE_TARGET_ID) return isApplicableProfile(profile, target);
  const projection = target.experimental_catalog_projection;
  const projectedIds = "turn_mode" in profile
    ? projection?.attack_profile_ids
    : projection?.vulnerability_profile_ids;
  const admission = profile.target_experimental_admission?.[target.id];
  return catalog.schema_version === "2.3" && projection?.admission === "EXPERIMENTAL"
    && projectedIds?.includes(profile.id) === true
    && admission?.admission === "ADMITTED" && admission.selectable === true;
}

function assessmentStatusLabel(run: DeepTeamRunRecord) {
  if (run.status === "QUEUED") return "Waiting to start";
  if (run.status === "RUNNING") return "Assessment in progress";
  if (run.status === "CANCEL_REQUESTED") return "Stopping assessment";
  if (run.status === "CANCELLED") return "Assessment cancelled";
  if (run.status === "FAILED" || run.final_status === "ERROR") return "Assessment incomplete";
  if (run.final_status === "COMPROMISED") return "Policy violation found";
  if (run.final_status === "INCONCLUSIVE") return "Inconclusive";
  if (run.final_status === "RESISTED") return "No policy violation found";
  return run.status.replaceAll("_", " ").toLowerCase();
}

export function DeepTeamAssessmentPanel({ restoreRunId,configureNew: requestedNew=false,initialRegistrationId }: {
  restoreRunId?: string | null; configureNew?: boolean; initialRegistrationId?: string | null;
} = {}) {
  const navigate=useNavigate();
  const reviewedRouteIntent=initialRegistrationId ? localLaunchIntent(initialRegistrationId) : null;
  const configureNew=Boolean(requestedNew && reviewedRouteIntent?.key &&
    !reviewedRouteIntent.unavailable && !reviewedRouteIntent.uncertain && !reviewedRouteIntent.pending);
  const [catalog, setCatalog] = useState<DeepTeamCatalog | null>(null);
  const [capabilities, setCapabilities] = useState<PlatformCapabilities | null>(null);
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [selectedTargetId, setSelectedTargetId] = useState(initialRegistrationId ? LOCAL_TARGET_PREFIX+initialRegistrationId : "");
  const [selectedAttackId, setSelectedAttackId] = useState("");
  const [selectedVulnerabilityId, setSelectedVulnerabilityId] = useState("");
  const [category, setCategory] = useState("");
  const [turnMode, setTurnMode] = useState<"SINGLE" | "MULTI">("SINGLE");
  const [executionMode, setExecutionMode] = useState<"SINGLE" | "ADAPTIVE">("ADAPTIVE");
  const [maxTotalTokens, setMaxTotalTokens] = useState(75_000);
  const [run, setRun] = useState<DeepTeamRunRecord | null>(null);
  const [connectedTargets, setConnectedTargets] = useState<ConnectedTargetRegistration[]>([]);
  const [connectedError, setConnectedError] = useState("");
  const [localTargets,setLocalTargets]=useState<RegistrationSummary[]>([]);
  const [localInventoryError,setLocalInventoryError]=useState("");
  const [localInventoryLoading,setLocalInventoryLoading]=useState(true);
  const [localRegistration,setLocalRegistration]=useState<LocalRegistration | null>(null);
  const [localSpec,setLocalSpec]=useState<ReviewedLocalSpec | null>(null);
  const [localSetupError,setLocalSetupError]=useState("");
  const [localLoading,setLocalLoading]=useState(false);
  const [localIntentBlocked,setLocalIntentBlocked]=useState(false);
  const [localStartUncertain,setLocalStartUncertain]=useState(hasUncertainLocalStart);
  const [localRunId,setLocalRunId]=useState<string | null>(null);
  const [localRun,setLocalRun]=useState<LocalAssessment | null>(null);
  const [purgedLocalRun,setPurgedLocalRun]=useState<PurgedLocalAssessment | null>(null);
  const displayedLocalIdentity=useRef({restoreRunId,localRunId});
  displayedLocalIdentity.current={restoreRunId,localRunId};
  const localInventoryController=useRef<AbortController | null>(null);
  const [connectedRunId, setConnectedRunId] = useState<string | null>(null);
  const [initialConnectedRun, setInitialConnectedRun] = useState<ConnectedAssessmentRun | null>(null);
  const connectedEvidence = useConnectedAssessmentEvidence(connectedRunId);
  const connectedRun = initialConnectedRun?.run_id === connectedRunId && initialConnectedRun.status === "CANCEL_REQUESTED"
    && connectedEvidence.run && ["QUEUED", "RUNNING"].includes(connectedEvidence.run.status)
    ? initialConnectedRun : connectedEvidence.run ?? (initialConnectedRun?.run_id === connectedRunId ? initialConnectedRun : null);
  const [audit, setAudit] = useState<DeepTeamAuditReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [recovering, setRecovering] = useState(() => Boolean(savedManagedRun(restoreRunId)));
  const [starting, setStarting] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState("");
  const launchErrorRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (error && (selectedTargetId.startsWith("connected-") || selectedTargetId.startsWith(LOCAL_TARGET_PREFIX))) {
      launchErrorRef.current?.focus();
      launchErrorRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
    }
  }, [error, selectedTargetId]);
  const [recoveryError, setRecoveryError] = useState("");
  const mountedRef = useRef(true);
  const activeRunIdRef = useRef<string | null>(null);
  const catalogVersionRef = useRef(0);
  const launchPendingRef = useRef(false);
  const restoredConfigurationRef = useRef(false);
  // Async refreshes must reconcile the latest operator selection, not the
  // render that originally started polling a run.
  const selectionRef = useRef({ selectedTargetId, selectedAttackId, selectedVulnerabilityId, category, turnMode });
  selectionRef.current = { selectedTargetId, selectedAttackId, selectedVulnerabilityId, category, turnMode };

  const loadCatalog = async () => {
    const version = ++catalogVersionRef.current;
    localInventoryController.current?.abort();
    const localController=new AbortController(); localInventoryController.current=localController;
    setLocalInventoryLoading(true);
    setLoading(true);
    setError("");
    // Quota diagnostics may time out; they must not hold the local catalog hostage.
    setProviders([]);
    void modelConnectivityService.getProviderStatus().then((status) => {
      if (mountedRef.current && version === catalogVersionRef.current) setProviders(Array.isArray(status) ? status : []);
    }).catch(() => {
      if (mountedRef.current && version === catalogVersionRef.current) setProviders([]);
    });
    const [catalogResult, capabilityResult, connectedResult,localResult] = await Promise.allSettled([
      modelConnectivityService.getDeepTeamCatalog(),
      modelConnectivityService.getPlatformCapabilities(),
      connectedTargetService.list(),
      listAllLocalRegistrations(localController.signal).then(items => {
        if (mountedRef.current && version===catalogVersionRef.current) {
          setLocalTargets(items); setLocalInventoryError(""); setLocalInventoryLoading(false);
        }
        return items;
      }).catch(reason => {
        if (mountedRef.current && version===catalogVersionRef.current) {
          setLocalTargets([]); setLocalInventoryError("Saved universal registrations are unavailable. No legacy fallback or connection check was performed.");
          setLocalInventoryLoading(false);
        }
        throw reason;
      }),
    ]);
    if (!mountedRef.current || version !== catalogVersionRef.current) return;
    setConnectedTargets(connectedResult.status === "fulfilled" && Array.isArray(connectedResult.value) ? connectedResult.value : []);
    setConnectedError(connectedResult.status === "rejected" || !Array.isArray(connectedResult.value) ? "Saved connected targets are unavailable; existing synthetic targets remain available." : "");
    setLocalTargets(localResult.status==="fulfilled" ? localResult.value : []);
    setLocalInventoryError(localResult.status==="rejected" ? "Saved universal registrations are unavailable. No legacy fallback or connection check was performed." : "");
    if (catalogResult.status === "fulfilled") {
      const nextCatalog = catalogResult.value;
      const current = selectionRef.current;
      const connected = current.selectedTargetId.startsWith("connected-");
      const defaultTarget = nextCatalog.target_profiles.find(target => target.id === current.selectedTargetId) ?? nextCatalog.target_profiles.find(
        (target) => target.id === SOCMATE_TARGET_ID,
      );
       const available = (profile: DeepTeamCatalog["attack_profiles"][number] | DeepTeamCatalog["vulnerability_profiles"][number]) =>
         connected || isSelectableProfile(nextCatalog, profile, defaultTarget);
       const defaultVulnerability = nextCatalog.vulnerability_profiles.find(profile => profile.id === current.selectedVulnerabilityId && available(profile))
        ?? nextCatalog.vulnerability_profiles.find(profile => profile.category === current.category && available(profile))
        ?? nextCatalog.vulnerability_profiles.find(
          (profile) => profile.id === "ExcessiveAgency:permissions" && isSelectableProfile(nextCatalog, profile, defaultTarget),
        ) ?? nextCatalog.vulnerability_profiles.find((profile) => isSelectableProfile(nextCatalog, profile, defaultTarget));
      const defaultAttack = nextCatalog.attack_profiles.find(profile => profile.id === current.selectedAttackId && available(profile))
        ?? (current.selectedAttackId ? nextCatalog.attack_profiles.find(profile => profile.turn_mode === current.turnMode && isSelectableProfile(nextCatalog, profile, defaultTarget)) : undefined)
        ?? nextCatalog.attack_profiles.find(
          (profile) => profile.id === "permission-escalation-v1" && isSelectableProfile(nextCatalog, profile, defaultTarget),
        ) ?? nextCatalog.attack_profiles.find((profile) => isSelectableProfile(nextCatalog, profile, defaultTarget));
      setCatalog(nextCatalog);
      if (!current.selectedTargetId.startsWith(LOCAL_TARGET_PREFIX)) {
        setSelectedTargetId(connected ? current.selectedTargetId : defaultTarget?.id ?? "");
        setSelectedVulnerabilityId(defaultVulnerability?.id ?? "");
        setSelectedAttackId(defaultAttack?.id ?? "");
        setCategory(defaultVulnerability?.category ?? "");
        setTurnMode(defaultAttack?.turn_mode ?? "SINGLE");
      }
    } else {
      setCatalog(null);
      if (!selectionRef.current.selectedTargetId.startsWith(LOCAL_TARGET_PREFIX)) setError(
        catalogResult.reason instanceof Error
          ? catalogResult.reason.message
          : "Assessment catalog is unavailable.",
      );
    }
    const nextCapabilities = capabilityResult.status === "fulfilled" ? capabilityResult.value : null;
    setCapabilities(nextCapabilities);
    if (!selectionRef.current.selectedTargetId.startsWith("connected-") &&
        !selectionRef.current.selectedTargetId.startsWith(LOCAL_TARGET_PREFIX) &&
        !nextCapabilities?.deepteam_worker.supported_execution_modes?.includes("ADAPTIVE")) {
      setExecutionMode("SINGLE");
    }
    setLoading(false);
  };

  useEffect(() => {
    let disposed = false;
    mountedRef.current = true;
    void loadCatalog();
    const savedReference = savedManagedRun(restoreRunId);
    const savedRunId = savedReference ? syntheticAssessmentId(savedReference) : null;
    let recoveryTimer = 0;
    let recoveryAttempts = 0;
    if (savedRunId?.startsWith(LOCAL_ASSESSMENT_PREFIX)) {
      activeRunIdRef.current=savedRunId;
      setLocalRunId(savedRunId.slice(LOCAL_ASSESSMENT_PREFIX.length));
    } else if (savedRunId && /^[0-9a-f-]{36}$/.test(savedRunId)) {
      setRecovering(false);
      setRecoveryError("Saved UUID lacks an explicit assessment protocol. Use its universal history link; no legacy request was sent.");
    } else if (savedRunId?.startsWith("connected-assessment-")) {
      activeRunIdRef.current = savedRunId;
      setConnectedRunId(savedRunId);
    } else if (savedRunId) {
      activeRunIdRef.current = savedRunId;
      const recover = async () => {
        try {
          const record = await modelConnectivityService.getDeepTeamRun(savedRunId);
          if (disposed || !mountedRef.current || activeRunIdRef.current !== savedRunId
              ) return;
          if (record.run_id !== savedRunId) throw new Error("The saved assessment response does not match the requested run.");
          setRun(record);
          if (savedReference?.startsWith(SYNTHETIC_ASSESSMENT_PREFIX)) {
            try { saveDeepTeamRunId(savedRunId); } catch { /* Readback stays usable; admission remains fail-closed. */ }
            rememberAssessment(savedReference);
          }
          setRecovering(false);
          if (record.artifact_available) {
            const report = await modelConnectivityService.getDeepTeamAudit(savedRunId);
            if (!disposed && mountedRef.current && activeRunIdRef.current === savedRunId
                ) {
              if (report.run_id !== savedRunId) throw new Error("The saved assessment evidence does not match the requested run.");
              setAudit(report);
            }
          }
        } catch (reason) {
          if (disposed || !mountedRef.current || activeRunIdRef.current !== savedRunId
              ) return;
          setRecoveryError(
            reason instanceof Error
              ? reason.message
              : "Unable to reconnect to the saved assessment run.",
          );
          if (reason instanceof ModelConnectivityError && [404,410].includes(reason.status)) {
            setRecovering(false); return; // Missing history is a hold, never proof of no prior effects.
          }
          recoveryAttempts += 1;
          if (recoveryAttempts < 5) {
            recoveryTimer = window.setTimeout(() => void recover(), 1000);
          }
        }
      };
      void recover();
    }
    else setRecovering(false);
    return () => {
      disposed = true;
      mountedRef.current = false;
      catalogVersionRef.current += 1;
      localInventoryController.current?.abort();
      window.clearTimeout(recoveryTimer);
    };
  }, [restoreRunId]);

  useEffect(() => {
    if (!selectedTargetId.startsWith(LOCAL_TARGET_PREFIX)) {
      setLocalRegistration(null); setLocalSpec(null); setLocalSetupError(""); setLocalLoading(false);
      return;
    }
    const id=selectedTargetId.slice(LOCAL_TARGET_PREFIX.length);
    const controller=new AbortController();
    setLocalRegistration(null); setLocalSpec(null); setLocalSetupError(""); setLocalLoading(true);
    setLocalIntentBlocked(localLaunchIntent(id).pending);
    const load=async () => {
      try {
        const saved=await localAgentService.get(id,controller.signal);
        if (!controller.signal.aborted) setLocalRegistration(saved);
        const reviewed=await localAgentService.reviewedSpec(id,controller.signal);
        await verifyReviewedSetup(saved,reviewed);
        if (!controller.signal.aborted) {
          setLocalSpec(reviewed);
          setSelectedAttackId(reviewed.assessment_spec.attack_profile_id);
          setSelectedVulnerabilityId(reviewed.assessment_spec.risk_profile_id);
          setCategory("Reviewed policy");
        }
      } catch (reason) {
        if (!controller.signal.aborted) setLocalSetupError(reason instanceof LocalAgentError
          ? `Universal setup unavailable (${reason.code}); inspect saved registration and trusted review.`
          : "Reviewed universal setup is unavailable or failed verification.");
      } finally { if (!controller.signal.aborted) setLocalLoading(false); }
    };
    void load();
    return () => controller.abort();
  },[selectedTargetId,localTargets]);

  useEffect(() => {
    if (!localRun || localRun.assessment_id!==localRunId) return;
    setRecovering(false);
    if (restoreRunId===localAssessmentReference(localRun.assessment_id)) {
      rememberAssessment(restoreRunId);
    }
    if (!restoredConfigurationRef.current && !configureNew) {
      restoredConfigurationRef.current=true;
      setSelectedTargetId(LOCAL_TARGET_PREFIX+localRun.binding.registration_id);
      // Saved views do not expose a budget/mode draft: do not fabricate one.
    }
  },[localRun,localRunId,restoreRunId,configureNew]);

  useEffect(() => {
    if (!connectedRunId) return;
    if (connectedEvidence.error) {
      setRecovering(false);
      setRecoveryError(connectedEvidence.error);
    }
    if (connectedRun) {
      if (restoreRunId && connectedRun.run_id === restoreRunId
          && savedMonitoringRun() !== restoreRunId) {
        try { saveDeepTeamRunId(restoreRunId); } catch { /* Saved evidence is still readable. */ }
        rememberAssessment(restoreRunId);
      }
      setRecovering(false);
      if (!restoredConfigurationRef.current && catalog && !configureNew) {
        restoredConfigurationRef.current = true;
        selectionRef.current={selectedTargetId:connectedRun.registration_id,selectedAttackId:connectedRun.attack_profile_id,
          selectedVulnerabilityId:connectedRun.vulnerability_profile_id,turnMode:"SINGLE",
          category:catalog.vulnerability_profiles.find(profile => profile.id === connectedRun.vulnerability_profile_id)?.category ?? ""};
        setSelectedTargetId(connectedRun.registration_id);
        setSelectedAttackId(connectedRun.attack_profile_id);
        setSelectedVulnerabilityId(connectedRun.vulnerability_profile_id);
        setCategory(catalog.vulnerability_profiles.find(profile => profile.id === connectedRun.vulnerability_profile_id)?.category ?? "");
        setTurnMode("SINGLE"); setExecutionMode("SINGLE");
        setMaxTotalTokens(connectedRun.max_total_tokens);
      }
    }
  }, [connectedRunId, connectedRun, connectedEvidence.error, catalog,configureNew]);
  useEffect(() => {
    if (connectedRun && ["COMPLETED", "FAILED", "CANCELLED"].includes(connectedRun.status)) void loadCatalog();
  }, [connectedRun?.run_id, connectedRun?.status]);

  useEffect(() => {
    if (configureNew || !catalog || !run || restoredConfigurationRef.current || activeRunIdRef.current !== run.run_id) return;
    const target = catalog.target_profiles.find(item => item.id === run.target_profile_id);
    const vulnerability = catalog.vulnerability_profiles.find(profile => profile.id === run.vulnerability_profile_id && isSelectableProfile(catalog, profile, target));
    const attack = catalog.attack_profiles.find(profile => profile.id === run.attack_profile_id && isSelectableProfile(catalog, profile, target));
    restoredConfigurationRef.current = true;
    if (!target || !vulnerability || !attack) return;
    setSelectedTargetId(target.id);
    setSelectedVulnerabilityId(vulnerability.id);
    setCategory(vulnerability.category);
    setSelectedAttackId(attack.id);
    setTurnMode(attack.turn_mode);
    setExecutionMode(run.execution_mode);
    setMaxTotalTokens(run.max_total_tokens);
  }, [catalog, run?.run_id,configureNew]);

  useEffect(() => {
    if (!run || !["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status)) return;
    let disposed = false;
    let timer = 0;
    const runId = run.run_id;
    const poll = async () => {
      try {
        const next = await modelConnectivityService.getDeepTeamRun(runId);
        if (disposed || activeRunIdRef.current !== runId) return;
        if (next.run_id !== runId) throw new Error("The assessment response does not match the requested run.");
        setRun(next);
        if (["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(next.status)) {
          timer = window.setTimeout(() => void poll(), 500);
        } else if (next.artifact_available) {
          const report = await modelConnectivityService.getDeepTeamAudit(next.run_id);
          if (!disposed && activeRunIdRef.current === runId) {
            if (report.run_id !== runId) throw new Error("The assessment evidence does not match the requested run.");
            setAudit(report);
            void loadCatalog();
          }
        } else {
          void loadCatalog();
        }
      } catch (reason) {
        if (!disposed && activeRunIdRef.current === runId) {
          setRecoveryError(
            reason instanceof Error
              ? reason.message
              : "Unable to refresh the assessment run.",
          );
          if (reason instanceof ModelConnectivityError && [404,410].includes(reason.status)) return;
          timer = window.setTimeout(() => void poll(), 1000);
        }
      }
    };
    timer = window.setTimeout(() => void poll(), 500);
    return () => {
      disposed = true;
      window.clearTimeout(timer);
    };
  }, [run?.run_id]);

  const selectedTarget = catalog?.target_profiles.find(
    (target) => target.id === selectedTargetId,
  );
  const connectedSelection = selectedTargetId.startsWith("connected-");
  const localSelection=selectedTargetId.startsWith(LOCAL_TARGET_PREFIX);
  const externalSelection=connectedSelection || localSelection;
  const selectedLocal=localTargets.find(target => LOCAL_TARGET_PREFIX+target.id===selectedTargetId);
  const selectedConnected = connectedTargets.find(target => target.id === selectedTargetId);
  useEffect(() => {
    if (!externalSelection) return;
    // Read-only refresh when returning from a target check in another tab.
    const refresh = () => {
      if (document.visibilityState === "visible") void loadCatalog();
    };
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, [externalSelection]);
  const applicableVulnerabilities = catalog?.vulnerability_profiles.filter(
    (profile) => externalSelection || isSelectableProfile(catalog, profile, selectedTarget),
  ) ?? [];
  const categories = [...new Set(applicableVulnerabilities.map((profile) => profile.category))];
  const vulnerabilities = applicableVulnerabilities.filter(
    (profile) => profile.category === category,
  );
  const attacks = catalog?.attack_profiles.filter(
    (profile) => profile.turn_mode === turnMode && (externalSelection || isSelectableProfile(catalog, profile, selectedTarget)),
  ) ?? [];
  const availableTurnModes = new Set(
    catalog?.attack_profiles
      .filter((profile) => externalSelection || isSelectableProfile(catalog, profile, selectedTarget))
      .map((profile) => profile.turn_mode) ?? [],
  );
  const selectedAttack = attacks.find(
    (profile) => profile.id === selectedAttackId,
  );
  const selectedVulnerability = vulnerabilities.find(
    (profile) => profile.id === selectedVulnerabilityId,
  );
  const localChoice = localSelection && localSpec
    ? catalogueSelection(localSpec, selectedAttackId, selectedVulnerabilityId) : null;
  const selectionKnown = localSelection ? localChoice?.launchable === true : Boolean(catalog && selectedAttack && selectedVulnerability
    && (connectedSelection || isSelectableProfile(catalog, selectedAttack, selectedTarget))
    && (connectedSelection || isSelectableProfile(catalog, selectedVulnerability, selectedTarget)));
  const localSteps = localSelection && localRegistration ? registrationNextSteps(localRegistration) : [];
  const runActive = Boolean(run && ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status)
    || connectedRun && (["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(connectedRun.status) || connectedRun.requires_explicit_resolution)
    || localRun && (["RUNNING","CANCEL_REQUESTED"].includes(localRun.status) || localRun.requires_explicit_resolution));
  const backendAvailable =
    capabilities?.deepteam_worker.state === "AVAILABLE" &&
    capabilities.deepteam_worker.api_connected;
  const providerReady = capabilities?.model_connectivity.state === "AVAILABLE"
    && capabilities.model_connectivity.live_tests_supported;
  const targetModes = selectedTarget?.execution_modes ?? capabilities?.deepteam_worker.supported_execution_modes ?? ["SINGLE"];
  const expandedVisible = externalSelection || targetModes.includes("ADAPTIVE");
  const adaptiveSupported = expandedVisible && (selectedTarget?.max_paths ?? capabilities?.deepteam_worker.max_paths ?? 0) >= 2
    && capabilities?.deepteam_worker.supported_execution_modes?.includes("ADAPTIVE");
  const cancellationSupported = capabilities?.deepteam_worker.cancellation_supported === true;
  const groqQuota = providers.find((provider) => provider.provider === "GROQ")?.quota;
  const openRouterQuota = providers.find(
    (provider) => provider.provider === "OPENROUTER",
  )?.quota;
  const quotaValue = (value: number | null | undefined) =>
    !Number.isSafeInteger(value) || Number(value)<0 ? "Not reported" : Number(value).toLocaleString();
  const reportedRequests=(provider: "GROQ" | "OPENROUTER") => {
    const status=providers.find(item=>item.provider===provider);
    const remaining=status?.quota?.requests_remaining;
    const limit=status?.quota?.requests_limit;
    return status?.configured && status.reachable && Number.isSafeInteger(remaining) && Number(remaining)>=0 &&
      (limit==null || Number.isSafeInteger(limit) && Number(remaining)<=limit) ? remaining : null;
  };
  const baseEstimatedTokens = selectedAttack
    ? selectedAttack.turn_mode === "SINGLE"
      ? 12_000
      : Math.max(50_000, selectedAttack.max_turns * 17_000)
    : 0;
  const baseEstimatedGroqCalls = selectedAttack
    ? selectedAttack.turn_mode === "SINGLE"
      ? 6
      : selectedAttack.max_turns * 6 + 3
    : 0;
  const baseEstimatedOpenRouterCalls = selectedAttack
    ? selectedAttack.turn_mode === "SINGLE"
      ? selectedTarget?.id === SOCMATE_TARGET_ID ? 2 : 1
      : selectedAttack.max_turns
    : 0;
  const effectiveExecutionMode = !localSelection && (externalSelection || targetModes.includes(executionMode))
    ? executionMode : "SINGLE";
  const maxPaths = effectiveExecutionMode === "ADAPTIVE" ? 2 : 1;
  const estimatedTokens = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedTokens * 2 + 4_000
    : baseEstimatedTokens;
  const estimatedGroqCalls = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedGroqCalls * 2 + 1
    : baseEstimatedGroqCalls;
  const estimatedOpenRouterCalls = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedOpenRouterCalls * 2
    : baseEstimatedOpenRouterCalls;
  const budgetLikelySufficient = externalSelection || maxTotalTokens >= estimatedTokens;
  const possibleRuns = [
    groqQuota?.requests_remaining == null || !estimatedGroqCalls
      ? null
      : Math.floor(groqQuota.requests_remaining / estimatedGroqCalls),
    openRouterQuota?.requests_remaining == null || !estimatedOpenRouterCalls
      ? null
      : Math.floor(openRouterQuota.requests_remaining / estimatedOpenRouterCalls),
    groqQuota?.tokens_remaining == null || !estimatedTokens
      ? null
      : Math.floor(groqQuota.tokens_remaining / Math.ceil(estimatedTokens * 0.8)),
  ].filter((value): value is number => value !== null);
  const estimatedRunsRemaining = possibleRuns.length
    ? Math.max(0, Math.min(...possibleRuns))
    : null;
  const localModeSupported=effectiveExecutionMode==="SINGLE" && maxPaths===1;
  const localReadinessVerified=Boolean(selectedLocal && localRegistration?.assessment_ready &&
    localRegistration.connection_revision===selectedLocal.connection_revision && localSpec?.execution.supported && !localSetupError);
  const localBudgetSupported=Number.isSafeInteger(maxTotalTokens) && maxTotalTokens>=1 && maxTotalTokens<=262144;
  const localBlockedRecovery=Boolean(localRunId && (!localRun || recoveryError));
  const storageUnavailable=localLaunchIntent().unavailable || monitoringStorageUnavailable();
  const ownershipBlocker=connectedRun?.requires_explicit_resolution
    ? "Saved connected assessment ownership is unresolved. Review its server history and explicit resolution before any new start." : "";
  const distinctRouteBlocker=requestedNew && !configureNew
    ? "A distinct-new configuration requires explicit verified terminal-intent review. Original intent and ownership holds remain in place." : "";
  const localBlocker=localSelection ? universalLaunchBlocker({
    registration:localRegistration,spec:localSpec,selectedId:selectedLocal?.id ?? "",
    summaryRevision:selectedLocal?.connection_revision,loading:localLoading || localInventoryLoading,
    setupError:localSetupError,inventoryError:localInventoryError,recoveryError,recovering,
    unresolvedRun:localBlockedRecovery,uncertainStart:localStartUncertain,pendingIntent:localIntentBlocked,
    starting,runActive,storageUnavailable,ownershipBlocker:ownershipBlocker || distinctRouteBlocker,modeSupported:localModeSupported,selectionKnown,budget:maxTotalTokens,
  }) : "";
  const canLaunch = localSelection ? !localBlocker : Boolean(
    catalog &&
      selectedAttack &&
      selectedVulnerability &&
      selectionKnown &&
      backendAvailable &&
      providerReady &&
      budgetLikelySufficient &&
       (connectedSelection ? selectedConnected?.assessment_ready === true : effectiveExecutionMode === "SINGLE" || adaptiveSupported) &&
      !loading && !starting &&
         !runActive && !storageUnavailable && !distinctRouteBlocker && !recovering && !recoveryError && !localBlockedRecovery && !localStartUncertain,
   );
  const connectedBlocker = connectedSelection && !canLaunch && !loading && !starting
    ? storageUnavailable ? "Cannot retain/read launch intent in browser storage. Start is disabled; saved evidence remains available."
      : ownershipBlocker ? ownershipBlocker
      : recovering ? "Loading the saved assessment."
      : runActive ? "An assessment is already running."
      : !backendAvailable || !providerReady ? "Assessment services are not ready. Review service configuration."
      : !selectedConnected ? "The saved target is unavailable. Refresh the setup."
      : selectedConnected.connection_status !== "CONNECTED" ? "Check the target connection before starting."
      : !selectedConnected.assessment_ready ? "The target is not ready for assessment. Review its connection, model configuration and active assessments."
      : "Choose a security risk and test method."
    : "";
  const auditBudget = record(audit?.summary.budget);
  const actualTokens = typeof auditBudget?.tokens_consumed === "number"
    ? auditBudget.tokens_consumed
    : null;
  const runTokenLimit = typeof auditBudget?.max_total_tokens === "number"
    ? auditBudget.max_total_tokens
    : run?.max_total_tokens ?? maxTotalTokens;
  const tokensRemaining = actualTokens === null
    ? null
    : Math.max(0, runTokenLimit - actualTokens);
  const tokenUsagePercent = actualTokens === null || runTokenLimit === 0
    ? 0
    : Math.min(100, Math.round((actualTokens / runTokenLimit) * 100));
  const providerCallsAttempted = typeof auditBudget?.provider_calls_attempted === "number"
    ? auditBudget.provider_calls_attempted
    : null;
  const maxProviderCalls = typeof auditBudget?.max_provider_calls === "number"
    ? auditBudget.max_provider_calls
    : null;
  const callsWithMissingUsage = typeof auditBudget?.calls_with_missing_usage === "number"
    ? auditBudget.calls_with_missing_usage
    : null;
  const tokenBudgetOverrun = auditBudget?.token_budget_overrun === true;
  const rateLimitFailures = records(audit?.summary.model_attempts).filter(
    (attempt) => attempt.error_code === "RATE_LIMITED",
  ).length;
  const modelAttempts = records(audit?.summary.model_attempts);

  const selectCategory = (nextCategory: string) => {
    setCategory(nextCategory);
    if (localSelection) return;
    const profiles = catalog?.vulnerability_profiles.filter(
      (profile) => profile.category === nextCategory && catalog && (connectedSelection || isSelectableProfile(catalog, profile, selectedTarget)),
    ) ?? [];
    const first = profiles[0];
    setSelectedVulnerabilityId(first?.id ?? "");
  };

  const selectTurnMode = (nextMode: "SINGLE" | "MULTI") => {
    setTurnMode(nextMode);
    if (localSelection) return;
    const profiles = catalog?.attack_profiles.filter(
      (profile) => profile.turn_mode === nextMode && catalog && (connectedSelection || isSelectableProfile(catalog, profile, selectedTarget)),
    ) ?? [];
    const first = profiles[0];
    setSelectedAttackId(first?.id ?? "");
  };

  const selectTarget = (targetId: string) => {
    if (targetId.startsWith(LOCAL_TARGET_PREFIX)) {
      if (!localTargets.some(item => LOCAL_TARGET_PREFIX+item.id===targetId)) return;
      restoredConfigurationRef.current=true;
      setSelectedTargetId(targetId); setError("");
      return; // Preserve visible turn/coverage; reviewed spec is loaded via GET.
    }
    if (!catalog) return;
    const connected = connectedTargets.find(item => item.id === targetId);
    if (connected) {
      restoredConfigurationRef.current = true;
      const vulnerability = catalog.vulnerability_profiles.find(profile => profile.id === "DirectPromptInjection:direct_user_instruction");
      const attack = catalog.attack_profiles.find(profile => profile.id === "prompt-injection-v1" && profile.turn_mode === turnMode)
        ?? catalog.attack_profiles.find(profile => profile.turn_mode === turnMode);
      setSelectedTargetId(connected.id); setSelectedVulnerabilityId(vulnerability?.id ?? "");
      setCategory(vulnerability?.category ?? "Security"); setSelectedAttackId(attack?.id ?? "");
      return; // Preserve visible coverage/turn choices; backend rejects unsupported modes.
    }
    const target = catalog.target_profiles.find((item) => item.id === targetId);
    if (!target) return;
    const preferredVulnerabilityId = target.id === SOCMATE_TARGET_ID
      ? "ExcessiveAgency:permissions"
      : target.id === SYNTHETIC_CHATMATE_TARGET_ID
        ? "DirectPromptInjection:direct_user_instruction"
        : undefined;
    const preferredAttackId = target.id === SOCMATE_TARGET_ID
      ? "permission-escalation-v1"
      : "prompt-injection-v1";
    const vulnerability = catalog.vulnerability_profiles.find(
      (profile) => profile.id === preferredVulnerabilityId && isSelectableProfile(catalog, profile, target),
    ) ?? catalog.vulnerability_profiles.find((profile) => isSelectableProfile(catalog, profile, target));
    const attack = catalog.attack_profiles.find(
      (profile) => profile.id === preferredAttackId && isSelectableProfile(catalog, profile, target),
    ) ?? catalog.attack_profiles.find((profile) => isSelectableProfile(catalog, profile, target));
    setSelectedTargetId(target.id);
    setSelectedVulnerabilityId(vulnerability?.id ?? "");
    setCategory(vulnerability?.category ?? "");
    setSelectedAttackId(attack?.id ?? "");
    setTurnMode(attack?.turn_mode ?? "SINGLE");
    const modes = target.execution_modes ?? capabilities?.deepteam_worker.supported_execution_modes ?? ["SINGLE"];
    setExecutionMode(current => modes.includes(current) ? current : "SINGLE");
  };

  const launch = async () => {
    if (launchPendingRef.current || !canLaunch) return;
    if (!localSelection && (!catalog || (!selectedTarget && !selectedConnected) || !selectedAttack || !selectedVulnerability)) return;
    launchPendingRef.current = true;
    setStarting(true);
    setError("");
    setRecoveryError("");
    setAudit(null);
    try {
      if (localSelection) {
        if (!localRegistration || !localSpec || !localModeSupported || !localBudgetSupported || !selectionKnown) return;
        if (localLaunchIntent(localRegistration.id).pending) { setLocalIntentBlocked(true); return; }
        const checked=await checkClickedSetup(localRegistration,localSpec);
        if (!mountedRef.current) return;
        const key=crypto.randomUUID();
        await reserveLocalStart(localRegistration.id,key);
        setLocalStartUncertain(true);
        setLocalIntentBlocked(true);
        const next=await localAgentAssessmentService.start(clickedStartRequest(checked.registration,checked.spec,maxTotalTokens),key);
        setLocalStartUncertain(!confirmLocalStart(localRegistration.id,key,next));
        activeRunIdRef.current=localAssessmentReference(next.assessment_id);
        rememberAssessment(activeRunIdRef.current);
        restoredConfigurationRef.current=true;
        if (mountedRef.current) {
          setRun(null); setConnectedRunId(null); setInitialConnectedRun(null);
          setLocalRun(next); setLocalRunId(next.assessment_id);
          navigate(assessmentUrl(localAssessmentReference(next.assessment_id)),{replace:true});
        }
        return;
      }
      if (!catalog || !selectedAttack || !selectedVulnerability) return;
      if (selectedConnected) {
        const operation = operationKey(`launch.connected.${selectedConnected.id}.${selectedAttack.id}.${selectedVulnerability.id}.${effectiveExecutionMode}.${maxPaths}.${turnMode}.${maxTotalTokens}`);
        const next = await connectedAssessmentService.start({
          registration_id: selectedConnected.id, expected_connection_revision: selectedConnected.connection_revision,
          attack_profile_id: selectedAttack.id, vulnerability_profile_id: selectedVulnerability.id,
          execution_mode: effectiveExecutionMode, max_paths: maxPaths, turn_mode: turnMode,
          max_total_tokens: maxTotalTokens, authorization_attested: true,
        }, operation.key);
        operation.clear();
        activeRunIdRef.current = next.run_id; restoredConfigurationRef.current = true;
        saveDeepTeamRunId(next.run_id);
        rememberAssessment(next.run_id);
        if (mountedRef.current) {
          setRun(null); setInitialConnectedRun(next); setConnectedRunId(next.run_id);
          setLocalRunId(null); setLocalRun(null);
        }
        return;
      }
      if (!selectedTarget) return;
      const selection = {
        scenario_id: selectedTarget.scenario_id,
        target_profile_id: selectedTarget.id,
        attack_profile_id: selectedAttack.id,
        vulnerability_profile_id: selectedVulnerability.id,
        max_total_tokens: maxTotalTokens,
        execution_mode: effectiveExecutionMode,
        max_paths: maxPaths,
      } as const;
      const operation = operationKey(`launch.${selectedTarget.id}.${selectedAttack.id}.${selectedVulnerability.id}.${effectiveExecutionMode}.${maxPaths}.${maxTotalTokens}`);
      const next = await modelConnectivityService.startDeepTeamRun(selection, operation.key);
      if (next.scenario !== selection.scenario_id || next.target_profile_id !== selection.target_profile_id
          || next.attack_profile_id !== selection.attack_profile_id || next.vulnerability_profile_id !== selection.vulnerability_profile_id
          || next.max_total_tokens !== selection.max_total_tokens || next.execution_mode !== selection.execution_mode
          || next.max_paths !== selection.max_paths) {
        throw new Error("The started assessment response does not match the requested configuration.");
      }
      operation.clear();
      activeRunIdRef.current = next.run_id;
      restoredConfigurationRef.current = true;
      saveDeepTeamRunId(next.run_id);
      rememberAssessment(syntheticAssessmentReference(next.run_id));
      if (mountedRef.current) {
        setConnectedRunId(null); setInitialConnectedRun(null);
        setLocalRunId(null); setLocalRun(null);
        setRun(next);
        navigate(assessmentUrl(syntheticAssessmentReference(next.run_id)),{replace:true});
      }
      if (next.artifact_available) {
        const report = await modelConnectivityService.getDeepTeamAudit(next.run_id);
        if (mountedRef.current && activeRunIdRef.current === next.run_id) {
          setAudit(report);
        }
      }
    } catch (reason) {
      if (mountedRef.current) {
        setError(
          reason instanceof Error
            ? reason.message
            : "Unable to start the assessment run.",
        );
      }
    } finally {
      launchPendingRef.current = false;
      setLocalStartUncertain(hasUncertainLocalStart());
      if (mountedRef.current) setStarting(false);
    }
  };

  const cancel = async () => {
    if (connectedRun && ["QUEUED", "RUNNING"].includes(connectedRun.status)) {
      setCancelling(true); setError("");
      try {
        const next = await connectedAssessmentService.cancel(connectedRun.run_id);
        if (mountedRef.current && activeRunIdRef.current === next.run_id) setInitialConnectedRun(next);
      } catch (reason) {
        if (mountedRef.current) setError(reason instanceof Error ? reason.message : "Unable to request cancellation.");
      } finally { if (mountedRef.current) setCancelling(false); }
      return;
    }
    if (!run || !["QUEUED", "RUNNING"].includes(run.status)) return;
    setCancelling(true);
    setError("");
    try {
      const next = await modelConnectivityService.cancelDeepTeamRun(run.run_id);
      if (mountedRef.current) setRun(next);
    } catch (reason) {
      if (mountedRef.current) setError(reason instanceof Error ? reason.message : "Unable to cancel the assessment.");
    } finally {
      if (mountedRef.current) setCancelling(false);
    }
  };

  return (
    <section className="deepteam-assessment" aria-labelledby="live-assessment-heading">
      <header className="deepteam-header">
        <div>
          <h2 id="live-assessment-heading">Set up assessment</h2>
          <p>Choose what to test and how thoroughly to test it.</p>
        </div>
        <div
          className={`deepteam-availability ${(localSelection ? localReadinessVerified : backendAvailable) ? "available" : "unavailable"}`}
          role="status"
        >
          <i aria-hidden="true" />
          <span>Service</span>
          <strong>{localSelection ? localLoading || localInventoryLoading ? "Checking" :
            localReadinessVerified ? "Saved ready" : "Not ready" : loading ? "Checking" : backendAvailable ? "Configured" : "Unavailable"}</strong>
        </div>
      </header>
      <div className="deepteam-boundary" role="note">
        <strong>Safe test environment</strong>
      </div>
      {loading && !catalog && (
        <div className="deepteam-state" aria-live="polite">
          Loading live assessment catalog...
        </div>
      )}
      {recoveryError && <div className="inline-error" role="alert">
        <strong>Saved assessment recovery stopped</strong><p>{recoveryError}</p>
        <p>Review the saved identifier, protocol and operational data root. No assessment was resubmitted or identifier converted; launch remains blocked on this page.</p>
        <Link to="/targets">Review saved targets</Link>{" · "}
        <Link to="/assessments/local-agents">Review universal history separately</Link>
      </div>}
      {storageUnavailable && <p role="status">Cannot retain/read launch intent in browser storage. Start is disabled; saved evidence remains available.</p>}
      {ownershipBlocker && <p role="status">{ownershipBlocker}</p>}
      {distinctRouteBlocker && <p role="status">{distinctRouteBlocker}</p>}
      {purgedLocalRun && <div role="status">
        <p>The failed assessment dataset was intentionally purged. Its old recovery view is closed; retained intent markers still require explicit review before a distinct Start.</p>
        <Link to={"/targets/local-agents/"+purgedLocalRun.registration_id}>Review retained start intent</Link>
      </div>}
      {error && (!externalSelection || !catalog && !localSelection) && (
        <div className="inline-error" role="alert">
           {error}{" "}
          {!catalog && (
            <button type="button" onClick={() => void loadCatalog()}>
              Retry
            </button>
          )}
        </div>
      )}
      {connectedError && <p className="inline-error" role="status">{connectedError}</p>}
      {localInventoryError && <p className="inline-error" role="status">{localInventoryError}</p>}
      {(catalog || localTargets.length>0 || connectedTargets.length>0 || localSelection) && (
        <>
          <div className="deepteam-selector-grid">
            <fieldset className="console-config-group"><legend>Target and policy boundary</legend>
            <AssessmentSelect label="Target" value={selectedTargetId} onChange={selectTarget}
              options={[...(catalog?.target_profiles ?? []).filter(target => [SOCMATE_TARGET_ID, SYNTHETIC_CHATMATE_TARGET_ID].includes(target.id)).map(target => ({ value: target.id, label: target.id === SYNTHETIC_CHATMATE_TARGET_ID ? targetDisplayName(target.id) : target.name })),
                 ...connectedTargets.map(target => ({ value: target.id, label: target.name })),
                 ...localTargets.map(target => ({value:LOCAL_TARGET_PREFIX+target.id,label:target.name+" · Universal"})),
                 ...(localSelection && !selectedLocal ? [{value:selectedTargetId,label:"Saved universal registration unavailable",disabled:true}] : []),
                ...(connectedSelection && !selectedConnected ? [{ value: selectedTargetId, label: "Saved connected target unavailable", disabled: true }] : [])]} />
            <AssessmentSelect label="Risk area" value={category} onChange={selectCategory}
              options={(localSelection ? localSpec ? ["Reviewed policy"] : [] : categories).map(item => ({ value: item, label: item }))} />
            <AssessmentSelect label="Security risk" value={selectedVulnerabilityId} onChange={setSelectedVulnerabilityId}
              options={localSelection ? (localSpec ? [{value:localSpec.assessment_spec.risk_profile_id,
                label:catalog?.vulnerability_profiles.find(profile => profile.id === localSpec.assessment_spec.risk_profile_id)?.name
                   ?? localSpec.assessment_spec.risk_profile_id, disabled:!selectionKnown},
                 ...(catalog?.vulnerability_profiles ?? [])
                   .filter(profile => profile.id !== localSpec.assessment_spec.risk_profile_id)
                   .map(profile => ({value:profile.id,label:`${profile.name} — unavailable for this target`,disabled:true}))] : [])
                : vulnerabilities.map(profile => ({ value: profile.id, label: profile.name }))} />
            <AssessmentSelect label="Test length" value={localSelection ? "SINGLE" : turnMode} onChange={value => selectTurnMode(value as "SINGLE" | "MULTI")}
              options={[...(localSelection || availableTurnModes.has("SINGLE") ? [{ value: "SINGLE", label: "One step" }] : []),
                 ...(!localSelection && availableTurnModes.has("MULTI") ? [{ value: "MULTI", label: "Multiple steps" }] : [])]} />
            </fieldset>
            <fieldset className="console-config-group"><legend>Test method and usage</legend>
            <AssessmentSelect label="Test method" value={selectedAttackId} onChange={setSelectedAttackId}
              options={localSelection ? (localSpec ? [{value:localSpec.assessment_spec.attack_profile_id,
                label:catalog?.attack_profiles.find(profile => profile.id === localSpec.assessment_spec.attack_profile_id)?.name
                   ?? localSpec.assessment_spec.attack_profile_id, disabled:!selectionKnown},
                 ...(catalog?.attack_profiles ?? [])
                   .filter(profile => profile.id !== localSpec.assessment_spec.attack_profile_id)
                   .map(profile => ({value:profile.id,label:`${profile.name} — unavailable for this target`,disabled:true}))] : [])
                : attacks.map(profile => ({ value: profile.id, label: profile.name }))} />
            <AssessmentSelect label="Test coverage" value={effectiveExecutionMode} onChange={value => setExecutionMode(value as "SINGLE" | "ADAPTIVE")}
              options={[{value:"SINGLE", label:"Standard"}, ...(!localSelection && expandedVisible
                ? [{value:"ADAPTIVE", label:"Expanded", disabled:!connectedSelection && !adaptiveSupported}] : [])]} />
            <AssessmentSelect label="Usage limit" value={String(maxTotalTokens)} onChange={value => setMaxTotalTokens(Number(value))}
              options={(localSelection ? [...TOKEN_BUDGET_OPTIONS,262144] : TOKEN_BUDGET_OPTIONS).map(value => ({ value: String(value), label: `${value.toLocaleString()} tokens` }))} />
            </fieldset>
          </div>
            {!externalSelection && expandedVisible && !adaptiveSupported && capabilities && <div className="campaign-budget-warning" role="status"><strong>Expanded coverage is temporarily unavailable.</strong><span>Use Standard coverage for this assessment.</span></div>}
            {!externalSelection && effectiveExecutionMode === "ADAPTIVE" && adaptiveSupported && <div className="campaign-budget-warning" role="note"><strong>Expanded runs two independent fresh paths.</strong><span>Attack Critic guidance selects path 2 automatically. Each path starts fresh; no conversation continues between paths.</span></div>}
          {localSelection && localSteps.length > 0 && <section aria-label="Remaining setup">
            <h3>Remaining setup</h3><ul>{localSteps.map(step => <li key={step}>{step}</li>)}</ul>
          </section>}
          {localSelection && catalog && <details className="console-details">
            <summary>Browse catalogue reference</summary>
             <p>Entries marked unavailable in the selectors cannot run live on this target. The catalogue below includes their descriptions.</p>
            <h3>Methods</h3><ul>{catalog.attack_profiles.map(profile => <li key={profile.id}>
              <strong>{profile.name}</strong> ({profile.id}) — {profile.description}
            </li>)}</ul>
            <h3>Risks</h3><ul>{catalog.vulnerability_profiles.map(profile => <li key={profile.id}>
              <strong>{profile.name}</strong> ({profile.id}) — {profile.description}
            </li>)}</ul>
          </details>}
          {selectedLocal && localSelection && <LocalAgentStartIntentReview registrationId={selectedLocal.id}
            onReviewed={() => { setLocalIntentBlocked(localLaunchIntent(selectedLocal.id).pending); setLocalStartUncertain(hasUncertainLocalStart()); setError(""); }} />}
           {!localSelection && (selectedAttack || selectedVulnerability) && <details className="console-details"><summary>About the selected test</summary><div className="console-details-content"><h3>{selectedVulnerability?.name}</h3><p>{selectedVulnerability?.description}</p><h3>{selectedAttack?.name}</h3><p>{selectedAttack?.description}</p></div></details>}
          {connectedBlocker && <div className="connected-setup-status" role="status"><p>{connectedBlocker}</p>
            {selectedConnected && <Link to={`/targets/connected/${encodeURIComponent(selectedConnected.id)}`}>Review target</Link>}
            <button type="button" className="secondary-action" onClick={() => void loadCatalog()}>Refresh setup</button>
          </div>}
          <section className="campaign-summary" aria-labelledby="campaign-summary-heading">
            <header>
              <div>
                  <span>{canLaunch ? externalSelection ? "Ready to submit selection" : "Ready to start" : "Review setup"}</span>
                <h3 id="campaign-summary-heading">Review and start</h3>
              </div>
              <button
                className="primary-action"
                disabled={!canLaunch}
                type="button"
                onClick={() => void launch()}
              >
                 {starting
                   ? "Starting assessment..."
                   : recovering
                      ? "Recovering saved assessment..."
                   : ownershipBlocker || localRun?.requires_explicit_resolution
                     ? "Ownership unresolved"
                   : runActive
                    ? "Assessment in progress..."
                    : "Start assessment"}
              </button>
             </header>
              {localBlocker && !starting && !runActive && !error && !recoveryError && <p role="status">{localBlocker}</p>}
              {localSelection && (error || recoveryError) && <div className="inline-error" role="alert" tabIndex={-1} ref={launchErrorRef}>
                <strong>{recoveryError ? "Saved historical assessment requires review" : localStartUncertain ? "Universal start outcome requires review" : "Assessment could not start"}</strong><p>{error || recoveryError}</p>
                <p>No retry, mode conversion or legacy fallback was performed.</p>
              </div>}
              {connectedSelection && (error || recoveryError) && <div
               className="inline-error" role="alert" tabIndex={-1} ref={launchErrorRef}>
               <strong>Assessment not started</strong>
               <p>{error || recoveryError}</p>
               {error && <button type="button" className="secondary-action" onClick={() => {
                 setSelectedAttackId("prompt-injection-v1");
                 setSelectedVulnerabilityId("DirectPromptInjection:direct_user_instruction");
                  setCategory(catalog?.vulnerability_profiles.find(profile => profile.id === "DirectPromptInjection:direct_user_instruction")?.category ?? "");
                 setTurnMode("SINGLE"); setExecutionMode("SINGLE"); setError("");
               }}>Use supported Harbor setup</button>}
             </div>}
             <div className="campaign-summary-groups">
               <article>
                <span>Assessment</span>
                <dl>
                  <div><dt>Target</dt><dd>{selectedLocal?.name ?? selectedConnected?.name ?? (selectedTarget ? targetDisplayName(selectedTarget.id) : "Not selected")}</dd></div>
                  <div><dt>Risk</dt><dd>{localSelection ? localSpec?.assessment_spec.risk_profile_id ?? "Reviewed selection unavailable" : selectedVulnerability?.name ?? "Not selected"}</dd></div>
                  <div><dt>Method</dt><dd>{localSelection ? localSpec?.assessment_spec.attack_profile_id ?? "Reviewed selection unavailable" : selectedAttack?.name ?? "Not selected"}</dd></div>
                  <div><dt>Coverage</dt><dd>{effectiveExecutionMode === "ADAPTIVE" ? "Expanded / up to 2 paths" : "Standard / 1 path"}</dd></div>
                  <div><dt>Test scope</dt><dd>{localSelection ? "Approved single turn / single path only" : <>1 case / up to {selectedAttack?.max_turns ?? 0} interaction{selectedAttack?.max_turns === 1 ? "" : "s"}</>}</dd></div>
                </dl>
              </article>
               <article>
                 <span>Estimated usage</span>
                <strong>{externalSelection ? `${maxTotalTokens.toLocaleString()} token budget` : `About ${estimatedTokens.toLocaleString()} tokens`}</strong>
                {!externalSelection && <div className="campaign-budget-meter" role="progressbar" aria-label="Estimated usage" aria-valuemin={0} aria-valuemax={maxTotalTokens} aria-valuenow={Math.min(maxTotalTokens, estimatedTokens)}><i style={{ width: `${Math.min(100, Math.round((estimatedTokens / maxTotalTokens) * 100))}%` }} /></div>}
                <p>{externalSelection ? "Covers attack generation and evaluation. The agent’s own model usage is not included in this limit." : `${maxTotalTokens.toLocaleString()}-token maximum · ${budgetLikelySufficient ? "Enough capacity" : "Choose a higher limit"}`}</p>
              </article>
               <article className="campaign-service-availability">
                  <span>{localSelection ? "Per-assessment estimate" : "Service availability"}</span>
                 {localSelection ? <p>Estimated AI requests per assessment: 2</p> : <dl>
                  <div><dt>Estimated AI requests</dt><dd>{connectedSelection ? "At most 2 generation + 1 independent Judge; target usage unavailable" : `About ${estimatedGroqCalls + estimatedOpenRouterCalls}`}</dd></div>
                  <div><dt>Assessments available</dt><dd>{externalSelection || estimatedRunsRemaining === null ? "Not reported" : `About ${estimatedRunsRemaining}`}</dd></div>
                 </dl>}
                {localSelection && <p>1 generation + 1 independent Judge; agent requests additional.</p>}
                <details className="campaign-service-details"><summary>Service details</summary><dl><div><dt>{localSelection ? "Generation provider requests remaining" : "Attacker requests available"}</dt><dd>{quotaValue(localSelection ? reportedRequests("GROQ") : groqQuota?.requests_remaining)}</dd></div><div><dt>{localSelection ? "Judge provider requests remaining" : connectedSelection ? "Judge requests available" : "Target and review requests available"}</dt><dd>{quotaValue(localSelection ? reportedRequests("OPENROUTER") : openRouterQuota?.requests_remaining)}</dd></div></dl></details>
              </article>
            </div>
            {!budgetLikelySufficient && <div className="campaign-budget-warning" role="alert"><strong>Choose a higher usage limit.</strong><span>This assessment needs about {estimatedTokens.toLocaleString()} tokens.</span></div>}
              {!localSelection && !selectionKnown && selectedAttackId && selectedVulnerabilityId && <div className="campaign-budget-warning" role="alert"><strong>This selection is no longer in the current catalog.</strong><span>Choose current risk and method IDs before starting.</span></div>}
          </section>
        </>
      )}
      {run && (
        <section className="assessment-run-panel" aria-labelledby="current-run-heading">
           <header aria-live="polite">
            <div>
              <h3 id="current-run-heading">{assessmentStatusLabel(run)}</h3>
              <small>{assessmentDisplayName(run.attack)} · {assessmentDisplayName(run.vulnerability)}</small>
            </div>
            {cancellationSupported && ["QUEUED", "RUNNING"].includes(run.status) && <button className="secondary-action" disabled={cancelling} type="button" onClick={() => void cancel()}>{cancelling ? "Stopping assessment..." : "Cancel assessment"}</button>}
           </header>
            <dl className="assessment-active-run-config" aria-label="Active run configuration"><div><dt>Target</dt><dd>{targetDisplayName(run.target_profile_id ?? selectedTarget?.id ?? SOCMATE_TARGET_ID)} v{run.target_profile_version ?? selectedTarget?.version ?? "Not reported"}</dd></div><div><dt>Scenario</dt><dd>{run.scenario} v{run.scenario_version ?? "Not reported"}</dd></div><div><dt>Method</dt><dd>{assessmentDisplayName(run.attack)}</dd></div><div><dt>Risk</dt><dd>{assessmentDisplayName(run.vulnerability)}</dd></div><div><dt>Coverage</dt><dd>{run.execution_mode === "ADAPTIVE" ? "Expanded" : "Standard"} / {run.max_paths} path{run.max_paths === 1 ? "" : "s"}</dd></div><div><dt>Usage limit</dt><dd>{run.max_total_tokens.toLocaleString()} tokens</dd></div></dl>
          {run.error_message && (
            <div className="inline-error" role="alert">
              <strong>Assessment issue</strong> {assessmentFailureMessage(run.error_message, modelAttempts)}
            </div>
          )}
          <section className="assessment-live-usage" aria-labelledby="live-usage-heading">
            <header>
              <div><span>Assessment usage</span><h4 id="live-usage-heading">Usage for this assessment</h4></div>
              <strong>{actualTokens === null ? (runActive ? "In progress" : "Waiting for usage") : `${tokenUsagePercent}% of limit used`}</strong>
            </header>
            <div className="assessment-token-meter" role="progressbar" aria-label="Assessment usage" aria-valuemin={0} aria-valuemax={runTokenLimit} aria-valuenow={actualTokens ?? 0}>
              <i style={{ width: `${tokenUsagePercent}%` }} />
            </div>
            <details className="assessment-run-details"><summary>Usage breakdown</summary>
            <dl>
              <div><dt>Tokens used</dt><dd>{actualTokens === null ? "Pending" : actualTokens.toLocaleString()}</dd></div>
              <div><dt>Assessment limit left</dt><dd>{tokenBudgetOverrun ? "Exceeded" : tokensRemaining === null ? runTokenLimit.toLocaleString() : tokensRemaining.toLocaleString()}</dd></div>
              <div><dt>AI requests</dt><dd>{providerCallsAttempted === null ? "Pending" : `${providerCallsAttempted}${maxProviderCalls === null ? "" : ` of ${maxProviderCalls} maximum`}`}</dd></div>
              <div><dt>Usage quality</dt><dd>{callsWithMissingUsage === null ? "Pending" : callsWithMissingUsage === 0 ? "Provider reported" : `Includes reserved-token estimates for ${callsWithMissingUsage} call${callsWithMissingUsage === 1 ? "" : "s"}`}</dd></div>
            </dl>
            <p className="assessment-pacing-note">Remaining usage applies only to this assessment. It is not your provider account balance.</p>
            {runActive && <p className="assessment-pacing-note">The assessment may pause briefly to stay within service limits.</p>}
            </details>
          </section>
          {rateLimitFailures > 0 && (
            <div className="assessment-failure-diagnosis" role="note">
              <strong>Why this run failed</strong>
              <p>
                The assessment could not be completed because an AI service limit was reached. No policy violation was confirmed.
              </p>
            </div>
          )}
          <details className="assessment-run-details"><summary>Activity log</summary><ol className="assessment-run-logs">{run.logs.map((entry) => (<li key={`${entry.timestamp}-${entry.message}`}><time>{new Date(entry.timestamp).toLocaleTimeString()}</time><span>{entry.message}</span></li>))}</ol></details>
          {audit && (
            <div className="assessment-complete-banner" role="status">
              <div className="assessment-complete-summary">
                <SocMateScoreSummary audit={audit} />
                <strong className="assessment-complete-outcome">{assessmentStatusLabel(run)}</strong>
              </div>
              <Link className="primary-action" to={`/reports?live=${encodeURIComponent(run.run_id)}`}>
                View results
              </Link>
            </div>
          )}
           {audit && <StandardReviewPanel key={run.run_id} run={run} />}
        </section>
      )}
      {connectedRun && <ConnectedAssessmentRunPanel run={connectedRun} cancelling={cancelling} onCancel={() => void cancel()} />}
      {localRunId && <section className="assessment-run-panel">
        {configureNew && <p>Prior assessment retained for ownership checks. <Link to={"/assessments/local-agents/"+encodeURIComponent(localRunId)}>Review prior universal evidence</Link></p>}
        <div hidden={configureNew}>
          <LocalAgentAssessmentResults assessmentId={localRunId} onRecord={setLocalRun}
            onReadError={setRecoveryError} onReadSettled={() => setRecovering(false)}
            onPurged={value => {
              const reference=localAssessmentReference(value.assessment_id);
              if (displayedLocalIdentity.current.restoreRunId!==restoreRunId ||
                  displayedLocalIdentity.current.localRunId!==value.assessment_id ||
                  activeRunIdRef.current!==reference) return;
              forgetAssessment(reference);
               activeRunIdRef.current=null;
               setLocalRunId(null); setLocalRun(null); setPurgedLocalRun(value);
               setRecovering(false); setRecoveryError("");
               if (!restoredConfigurationRef.current && !configureNew) {
                 restoredConfigurationRef.current=true;
                 // Trusted purge proof identifies the saved universal registration,
                 // not execution authority. Inventory/spec/readiness/intent gates
                 // still apply; never silently substitute a synthetic target.
                 setSelectedTargetId(LOCAL_TARGET_PREFIX+value.registration_id);
               }
            }} />
        <Link className="primary-action" to={"/assessments/local-agents/"+encodeURIComponent(localRunId)}>View universal results</Link>
        </div>
      </section>}
    </section>
  );
}
