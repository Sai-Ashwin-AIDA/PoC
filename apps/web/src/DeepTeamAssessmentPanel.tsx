import { useEffect, useRef, useState } from "react";
import { AssessmentSelect } from "./AssessmentSelect";
import { StandardReviewPanel } from "./StandardReviewPanel";
import { SocMateScoreSummary } from "./SocMateScoreSummary";
import { Link } from "react-router-dom";
import { modelConnectivityService, ModelConnectivityError } from "./modelConnectivityService";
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
  removeSavedDeepTeamRunId,
} from "./deepTeamRunStorage";
import { assessmentDisplayName, assessmentFailureMessage, targetDisplayName } from "./displayLabels";
import { operationKey } from "./standardReview";
import { connectedTargetService, CONNECTED_TARGETS_CHANGED, type ConnectedTargetRegistration } from "./connectedTargetService";
import { ConnectedAssessmentError, connectedAssessmentService, type ConnectedAssessmentRun, type ConnectedCapabilities, type ConnectedTargetCapabilities } from "./connectedAssessmentService";
import { useConnectedAssessmentEvidence } from "./useConnectedAssessmentEvidence";
import { ConnectedAssessmentRunPanel } from "./ConnectedAssessmentResults";
import { rememberAssessment } from "./assessmentSession";

const TOKEN_BUDGET_OPTIONS = [25_000, 50_000, 75_000, 100_000, 150_000, 250_000];
const SOCMATE_TARGET_ID = "synthetic-socmate-tier1";
const SYNTHETIC_CHATMATE_TARGET_ID = "secmate.synthetic-chatmate.fresh.v1";
// Component-independent cache survives route navigation; never persisted to disk.
const targetCapabilityRequests = new Map<string, Promise<ConnectedTargetCapabilities[]>>();
let capabilityCacheExpires = 0;
export function clearTargetCapabilityRequests() {
  targetCapabilityRequests.clear();
  capabilityCacheExpires = Date.now() + 30_000;
}

function optionsFailure(reason: unknown) {
  return reason instanceof ConnectedAssessmentError && reason.code === "CONNECTED_CATALOGUE_UNAVAILABLE"
    ? "Assessment options are unavailable. Restart the local app to load the current code, then retry options."
    : "Unable to load assessment options. Retry options.";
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

export function DeepTeamAssessmentPanel({ restoreRunId }: { restoreRunId?: string | null } = {}) {
  const [catalog, setCatalog] = useState<DeepTeamCatalog | null>(null);
  const [capabilities, setCapabilities] = useState<PlatformCapabilities | null>(null);
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [selectedTargetId, setSelectedTargetId] = useState("");
  const [selectedAttackId, setSelectedAttackId] = useState("");
  const [selectedVulnerabilityId, setSelectedVulnerabilityId] = useState("");
  const [category, setCategory] = useState("");
  const [turnMode, setTurnMode] = useState<"SINGLE" | "MULTI">("SINGLE");
  const [executionMode, setExecutionMode] = useState<"SINGLE" | "ADAPTIVE">("ADAPTIVE");
  const [connectedPathCount, setConnectedPathCount] = useState<2 | 3 | 4>(2);
  const [executablePathCounts, setExecutablePathCounts] = useState<Array<2 | 3 | 4>>([]);
  const [maxTotalTokens, setMaxTotalTokens] = useState(75_000);
  const [run, setRun] = useState<DeepTeamRunRecord | null>(null);
  const [connectedTargets, setConnectedTargets] = useState<ConnectedTargetRegistration[]>([]);
  const [connectedError, setConnectedError] = useState("");
  const [connectedCapabilities, setConnectedCapabilities] = useState<ConnectedCapabilities | null>(null);
  const [targetCapabilities, setTargetCapabilities] = useState<ConnectedTargetCapabilities | null>(null);
  const [targetCapabilityLoading, setTargetCapabilityLoading] = useState(false);
  const [targetCapabilityError, setTargetCapabilityError] = useState("");
  const [connectedCapabilityError, setConnectedCapabilityError] = useState("");
  const [capabilityRefresh, setCapabilityRefresh] = useState(0);
  const capabilityCache = useRef(targetCapabilityRequests);
  const [connectedRunId, setConnectedRunId] = useState<string | null>(null);
  const [initialConnectedRun, setInitialConnectedRun] = useState<ConnectedAssessmentRun | null>(null);
  const connectedEvidence = useConnectedAssessmentEvidence(connectedRunId);
  const connectedRun = initialConnectedRun?.run_id === connectedRunId && initialConnectedRun.status === "CANCEL_REQUESTED"
    && connectedEvidence.run && ["QUEUED", "RUNNING"].includes(connectedEvidence.run.status)
    ? initialConnectedRun : connectedEvidence.run ?? (initialConnectedRun?.run_id === connectedRunId ? initialConnectedRun : null);
  const [audit, setAudit] = useState<DeepTeamAuditReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [recovering, setRecovering] = useState(() => Boolean(restoreRunId ?? window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY)));
  const [starting, setStarting] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState("");
  const launchErrorRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (error && selectedTargetId.startsWith("connected-")) {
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

  const forgetMissingRun = (runId: string, reason: unknown) => {
    if (!(reason instanceof ModelConnectivityError) || ![404, 410].includes(reason.status)
        || reason.path !== `/deepteam-runs/${encodeURIComponent(runId)}`
        || activeRunIdRef.current !== runId || window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY) !== runId) return false;
    removeSavedDeepTeamRunId(runId);
    activeRunIdRef.current = null;
    setRun(null);
    setAudit(null);
    setRecovering(false);
    setRecoveryError("");
    return true;
  };

  const loadCatalog = async () => {
    const version = ++catalogVersionRef.current;
    setLoading(true);
    setError("");
    // Quota diagnostics may time out; they must not hold the local catalog hostage.
    setProviders([]);
    void modelConnectivityService.getProviderStatus().then((status) => {
      if (mountedRef.current && version === catalogVersionRef.current) setProviders(Array.isArray(status) ? status : []);
    }).catch(() => {
      if (mountedRef.current && version === catalogVersionRef.current) setProviders([]);
    });
    const catalogRequest = modelConnectivityService.getDeepTeamCatalog();
    setConnectedCapabilities(null);
    const connectedCapabilityRequest = connectedAssessmentService.capabilities().catch(reason => {
      if (mountedRef.current && version === catalogVersionRef.current) setConnectedCapabilityError(optionsFailure(reason));
      return null;
    });
    void modelConnectivityService.getPlatformCapabilities().then(next => {
      if (!mountedRef.current || version !== catalogVersionRef.current) return;
      setCapabilities(next);
      if (!selectionRef.current.selectedTargetId.startsWith("connected-")
          && !next.deepteam_worker.supported_execution_modes?.includes("ADAPTIVE")) setExecutionMode("SINGLE");
    }).catch(() => {
      if (mountedRef.current && version === catalogVersionRef.current) setCapabilities(null);
    });
    const [catalogResult, connectedResult] = await Promise.allSettled([
      catalogRequest,
      connectedTargetService.list(),
    ]);
    if (!mountedRef.current || version !== catalogVersionRef.current) return;
    setConnectedTargets(connectedResult.status === "fulfilled" && Array.isArray(connectedResult.value) ? connectedResult.value : []);
    setConnectedError(connectedResult.status === "rejected" || !Array.isArray(connectedResult.value) ? "Saved connected targets are unavailable; existing synthetic targets remain available." : "");
    const sameIds = (left: string[], right: string[]) => left.length === right.length && left.every((id, index) => id === right[index]);
    void connectedCapabilityRequest.then(connectedProjection => {
      if (!mountedRef.current || version !== catalogVersionRef.current) return;
      const matches = connectedProjection && catalogResult.status === "fulfilled"
        && connectedProjection.catalogue_version === catalogResult.value.schema_version
        && record(catalogResult.value.connected_compatibility)?.catalogue_binding_sha256 === connectedProjection.catalogue_binding_sha256
        && sameIds(connectedProjection.attack_profile_ids, catalogResult.value.attack_profiles.map(p => p.id))
        && sameIds(connectedProjection.vulnerability_profile_ids, catalogResult.value.vulnerability_profiles.map(p => p.id))
        ? connectedProjection : null;
      setConnectedCapabilities(matches);
      if (matches) setConnectedCapabilityError("");
      else if (connectedProjection) setConnectedCapabilityError("Assessment options changed. Retry options to refresh the current catalogue.");
    });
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
      const removed = connected && connectedResult.status === "fulfilled" && Array.isArray(connectedResult.value)
        && !connectedResult.value.some(target => target.id === current.selectedTargetId);
      setSelectedTargetId(removed ? "" : connected ? current.selectedTargetId : defaultTarget?.id ?? "");
      setSelectedVulnerabilityId(connected ? current.selectedVulnerabilityId : defaultVulnerability?.id ?? "");
      setSelectedAttackId(connected ? current.selectedAttackId : defaultAttack?.id ?? "");
      setCategory(connected ? nextCatalog.vulnerability_profiles.find(p => p.id === current.selectedVulnerabilityId)?.category ?? current.category : defaultVulnerability?.category ?? "");
      setTurnMode(connected ? current.turnMode : defaultAttack?.turn_mode ?? "SINGLE");
    } else {
      setCatalog(null);
      setError(
        catalogResult.reason instanceof Error
          ? catalogResult.reason.message
          : "Assessment catalog is unavailable.",
      );
    }
    setLoading(false);
  };

  useEffect(() => {
    let disposed = false;
    mountedRef.current = true;
    void loadCatalog();
    const savedRunId = restoreRunId ?? window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY);
    let recoveryTimer = 0;
    let recoveryAttempts = 0;
    if (savedRunId?.startsWith("connected-assessment-")) {
      activeRunIdRef.current = savedRunId;
      setConnectedRunId(savedRunId);
    } else if (savedRunId) {
      activeRunIdRef.current = savedRunId;
      const recover = async () => {
        try {
          const record = await modelConnectivityService.getDeepTeamRun(savedRunId);
          if (disposed || !mountedRef.current || activeRunIdRef.current !== savedRunId
              || window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY) !== savedRunId) return;
          if (record.run_id !== savedRunId) throw new Error("The saved assessment response does not match the requested run.");
          setRun(record);
          setRecovering(false);
          setRecoveryError("");
          if (record.artifact_available) {
            const report = await modelConnectivityService.getDeepTeamAudit(savedRunId);
            if (!disposed && mountedRef.current && activeRunIdRef.current === savedRunId
                && window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY) === savedRunId) {
              if (report.run_id !== savedRunId) throw new Error("The saved assessment evidence does not match the requested run.");
              setAudit(report);
            }
          }
        } catch (reason) {
          if (disposed || !mountedRef.current || activeRunIdRef.current !== savedRunId
              || window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY) !== savedRunId) return;
          if (forgetMissingRun(savedRunId, reason)) return;
          setRecoveryError(
            reason instanceof Error
              ? reason.message
              : "Unable to reconnect to the saved assessment run.",
          );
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
      window.clearTimeout(recoveryTimer);
    };
  }, [restoreRunId]);

  useEffect(() => {
    if (!connectedRunId) return;
    if (connectedEvidence.error) setRecoveryError(connectedEvidence.error);
    if (connectedRun) {
      if (restoreRunId && connectedRun.run_id === restoreRunId
          && window.localStorage.getItem(ACTIVE_DEEPTEAM_RUN_KEY) !== restoreRunId) {
        saveDeepTeamRunId(restoreRunId); rememberAssessment(restoreRunId);
      }
      setRecovering(false);
      if (!connectedEvidence.error) setRecoveryError("");
      if (!restoredConfigurationRef.current && catalog) {
        restoredConfigurationRef.current = true;
        setSelectedTargetId(connectedRun.registration_id);
        setSelectedAttackId(connectedRun.attack_profile_id);
        setSelectedVulnerabilityId(connectedRun.vulnerability_profile_id);
        setCategory(catalog.vulnerability_profiles.find(profile => profile.id === connectedRun.vulnerability_profile_id)?.category ?? "");
        setTurnMode("SINGLE"); setExecutionMode(connectedRun.execution_mode);
        if (connectedRun.execution_mode === "ADAPTIVE") setConnectedPathCount(connectedRun.max_paths as 2 | 3 | 4);
        setMaxTotalTokens(connectedRun.max_total_tokens);
      }
    }
  }, [connectedRunId, connectedRun, connectedEvidence.error, catalog]);
  useEffect(() => {
    if (connectedRun && ["COMPLETED", "FAILED", "CANCELLED"].includes(connectedRun.status)) void loadCatalog();
  }, [connectedRun?.run_id, connectedRun?.status]);

  useEffect(() => {
    if (!catalog || !run || restoredConfigurationRef.current || activeRunIdRef.current !== run.run_id) return;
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
  }, [catalog, run?.run_id]);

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
        setRecoveryError("");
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
          if (forgetMissingRun(runId, reason)) return;
          setRecoveryError(
            reason instanceof Error
              ? reason.message
              : "Unable to refresh the assessment run.",
          );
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
  const selectedConnected = connectedTargets.find(target => target.id === selectedTargetId);
  useEffect(() => {
    if (!selectedConnected || !connectedCapabilities) { setTargetCapabilities(null); setExecutablePathCounts([]); setTargetCapabilityLoading(false); setTargetCapabilityError(""); return; }
    const controller = new AbortController();
    // Keep the last validated options interactive while refreshing budget/mode
    // eligibility. Launch remains disabled until the fresh response arrives.
    setTargetCapabilityLoading(true);
    setTargetCapabilityError("");
    setError("");
    const key = JSON.stringify([selectedConnected.id, selectedConnected.connection_revision,
      selectedConnected.checked_metadata_sha256, selectedConnected.assessment_profile?.revision,
      connectedCapabilities?.catalogue_binding_sha256, maxTotalTokens, selectedConnected.assessment_ready,
      selectedConnected.last_checked_at]);
    if (Date.now() >= capabilityCacheExpires) clearTargetCapabilityRequests();
    const modeKey = `${key}:${executionMode}:${executionMode === "ADAPTIVE" ? connectedPathCount : 1}`;
    let pending = capabilityCache.current.get(modeKey);
    if (!pending) {
      // Fetch both modes once. Switching modes or path count reuses the same
      // revision-bound results rather than starting three more requests.
      for (const count of [1, 2, 3, 4] as const) {
        const mode = count === 1 ? "SINGLE" : "ADAPTIVE";
        const cacheKey = `${key}:${mode}:${count}`;
        if (!capabilityCache.current.has(cacheKey)) {
          const request = connectedAssessmentService.targetCapabilities(selectedConnected.id, mode, count, maxTotalTokens)
            .then(value => [value]);
          capabilityCache.current.set(cacheKey, request);
          void request.catch(() => { capabilityCache.current.delete(cacheKey); });
        }
      }
      pending = capabilityCache.current.get(modeKey)!;
    }
    // Discover extra counts in the background, never holding the selected
    // count's options hostage to a slower or unavailable projection.
    if (executionMode === "ADAPTIVE") {
      void Promise.allSettled(([2, 3, 4] as const).map(count =>
        capabilityCache.current.get(`${key}:ADAPTIVE:${count}`)!)).then(results => {
        if (controller.signal.aborted) return;
        setExecutablePathCounts(results.flatMap(result => result.status === "fulfilled"
          ? result.value.filter(value => value.executable_pairs.length > 0)
            .map(value => value.limits.max_paths as 2 | 3 | 4) : []));
      });
    }
    void pending
      .then(values => {
        if (controller.signal.aborted) return;
        if (values.some(value => value.connection_revision !== selectedConnected.connection_revision
            || value.metadata_sha256 !== (selectedConnected.checked_metadata_sha256 ?? null)
            || value.profile_revision !== (selectedConnected.assessment_profile?.revision ?? null)
            || connectedCapabilities && value.catalogue_binding_sha256 !== connectedCapabilities.catalogue_binding_sha256)) {
          setTargetCapabilityError("Target capabilities changed. Refresh the checked connection and reviewed policy.");
          setTargetCapabilities(null); setExecutablePathCounts([]);
        } else {
          const executable = values.filter(value => value.executable_pairs.length > 0
            && (executionMode === "ADAPTIVE" ? value.limits.max_paths >= 2 : value.limits.max_paths === 1));
          const counts = executable.map(value => value.limits.max_paths)
            .filter((count): count is 2 | 3 | 4 => count >= 2) as Array<2 | 3 | 4>;
          setExecutablePathCounts(previous => executionMode === "ADAPTIVE"
            ? [...new Set([...previous, ...counts])].sort() : []);
          const nextCount = executionMode === "ADAPTIVE"
            ? counts.includes(connectedPathCount) ? connectedPathCount : counts[0]
            : 1;
          if (executionMode === "ADAPTIVE" && nextCount && nextCount !== connectedPathCount) setConnectedPathCount(nextCount as 2 | 3 | 4);
          // Retain a valid blocked response so the operator can see the actual
          // missing prerequisite instead of an unexplained empty selector.
          setTargetCapabilities(executable.find(value => value.limits.max_paths === nextCount) ?? values[0] ?? null);
        }
      })
      .catch(reason => { if (!controller.signal.aborted) {
        capabilityCache.current.delete(modeKey);
        setTargetCapabilityError(optionsFailure(reason)); setTargetCapabilities(null); setExecutablePathCounts([]);
      } })
      .finally(() => { if (!controller.signal.aborted) setTargetCapabilityLoading(false); });
    return () => controller.abort();
  }, [selectedConnected?.id, selectedConnected?.connection_revision, selectedConnected?.checked_metadata_sha256,
        selectedConnected?.assessment_profile?.revision, executionMode, connectedPathCount, maxTotalTokens,
       connectedCapabilities?.catalogue_binding_sha256, capabilityRefresh]);
  const retryOptions = () => {
    capabilityCache.current.clear();
    setCapabilityRefresh(value => value + 1);
    void loadCatalog();
  };
  useEffect(() => {
    // Read-only refresh when returning from a target check in another tab.
    const refresh = () => {
      if (document.visibilityState === "visible") {
        setCapabilityRefresh(value => value + 1);
        void loadCatalog();
      }
    };
    window.addEventListener("focus", refresh);
    const invalidate = () => { capabilityCache.current.clear(); refresh(); };
    const storage = (event: StorageEvent) => { if (event.key === CONNECTED_TARGETS_CHANGED) invalidate(); };
    window.addEventListener(CONNECTED_TARGETS_CHANGED, invalidate); window.addEventListener("storage", storage);
    return () => { window.removeEventListener("focus", refresh); window.removeEventListener(CONNECTED_TARGETS_CHANGED, invalidate); window.removeEventListener("storage", storage); };
  }, [connectedSelection]);
  const applicableVulnerabilities = catalog?.vulnerability_profiles.filter(
    (profile) => connectedSelection
      ? targetCapabilities?.executable_risk_ids.includes(profile.id) === true
      : isSelectableProfile(catalog, profile, selectedTarget),
  ) ?? [];
  const optionBlocker = connectedSelection && (targetCapabilityError || connectedCapabilityError
    || (!targetCapabilityLoading && targetCapabilities && !targetCapabilities.executable_pairs.length
      ? targetCapabilities.blocker || "No assessment options are available for this target and setup." : ""));
  const categories = [...new Set(applicableVulnerabilities.map((profile) => profile.category))];
  const vulnerabilities = applicableVulnerabilities.filter(
    (profile) => profile.category === category,
  );
  const executableMethodIds = new Set(targetCapabilities?.executable_pairs
    .filter(pair => pair.vulnerability_profile_id === selectedVulnerabilityId)
    .map(pair => pair.attack_profile_id) ?? []);
  const attacks = catalog?.attack_profiles.filter(
    (profile) => profile.turn_mode === turnMode && (connectedSelection
      ? executableMethodIds.has(profile.id)
      : isSelectableProfile(catalog, profile, selectedTarget)),
  ) ?? [];
  const availableTurnModes = new Set(
    catalog?.attack_profiles
      .filter((profile) => connectedSelection ? executableMethodIds.has(profile.id) : isSelectableProfile(catalog, profile, selectedTarget))
      .map((profile) => profile.turn_mode) ?? [],
  );
  const selectedAttack = attacks.find(
    (profile) => profile.id === selectedAttackId,
  );
  const selectedVulnerability = vulnerabilities.find(
    (profile) => profile.id === selectedVulnerabilityId,
  );
  const selectionKnown = Boolean(catalog && selectedAttack && selectedVulnerability
    && (connectedSelection || isSelectableProfile(catalog, selectedAttack, selectedTarget))
    && (connectedSelection || isSelectableProfile(catalog, selectedVulnerability, selectedTarget)));
  const runActive = Boolean(run && ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(run.status)
    || connectedRun && ["QUEUED", "RUNNING", "CANCEL_REQUESTED"].includes(connectedRun.status));
  const backendAvailable =
    capabilities?.deepteam_worker.state === "AVAILABLE" &&
    capabilities.deepteam_worker.api_connected;
  const providerReady = capabilities?.model_connectivity.state === "AVAILABLE"
    && capabilities.model_connectivity.live_tests_supported;
  const targetModes = selectedTarget?.execution_modes ?? capabilities?.deepteam_worker.supported_execution_modes ?? ["SINGLE"];
  const expandedVisible = connectedSelection || targetModes.includes("ADAPTIVE");
  const adaptiveSupported = connectedSelection
    ? executablePathCounts.length > 0
    : expandedVisible && (selectedTarget?.max_paths ?? capabilities?.deepteam_worker.max_paths ?? 0) >= 2
      && capabilities?.deepteam_worker.supported_execution_modes?.includes("ADAPTIVE");
  const cancellationSupported = capabilities?.deepteam_worker.cancellation_supported === true;
  const groqQuota = providers.find((provider) => provider.provider === "GROQ")?.quota;
  const openRouterQuota = providers.find(
    (provider) => provider.provider === "OPENROUTER",
  )?.quota;
  const quotaValue = (value: number | null | undefined) =>
    value === null || value === undefined ? "Not reported" : value.toLocaleString();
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
  const effectiveExecutionMode = connectedSelection || targetModes.includes(executionMode) ? executionMode : "SINGLE";
  const maxPaths = effectiveExecutionMode === "ADAPTIVE" ? (connectedSelection ? connectedPathCount : 2) : 1;
  const baseConnectedPair = (targetCapabilities?.executable_pairs ?? connectedCapabilities?.pairs)?.find(pair => pair.attack_profile_id === selectedAttackId
    && pair.vulnerability_profile_id === selectedVulnerabilityId);
  const connectedPair = baseConnectedPair;
  useEffect(() => {
    if (!connectedSelection || targetCapabilityLoading || !targetCapabilities || !catalog) return;
    const risks = targetCapabilities.executable_risk_ids;
    const nextRisk = risks.includes(selectedVulnerabilityId) ? selectedVulnerabilityId : risks[0] ?? "";
    const nextCategory = catalog.vulnerability_profiles.find(item => item.id === nextRisk)?.category ?? "";
    const methods = targetCapabilities.executable_pairs
      .filter(pair => pair.vulnerability_profile_id === nextRisk).map(pair => pair.attack_profile_id);
    const nextMethod = methods.includes(selectedAttackId) ? selectedAttackId : methods[0] ?? "";
    if (nextRisk !== selectedVulnerabilityId) setSelectedVulnerabilityId(nextRisk);
    if (nextCategory !== category) setCategory(nextCategory);
    if (nextMethod !== selectedAttackId) setSelectedAttackId(nextMethod);
    if (turnMode !== "SINGLE") setTurnMode("SINGLE");
  }, [connectedSelection, targetCapabilityLoading, targetCapabilities, catalog,
      selectedVulnerabilityId, selectedAttackId, category, turnMode, executionMode]);
  const estimatedTokens = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedTokens * maxPaths + 4_000 * (maxPaths - 1)
    : baseEstimatedTokens;
  const estimatedGroqCalls = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedGroqCalls * maxPaths + maxPaths - 1
    : baseEstimatedGroqCalls;
  const estimatedOpenRouterCalls = effectiveExecutionMode === "ADAPTIVE"
    ? baseEstimatedOpenRouterCalls * maxPaths
    : baseEstimatedOpenRouterCalls;
  const budgetLikelySufficient = connectedSelection || maxTotalTokens >= estimatedTokens;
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
  const canLaunch = Boolean(
    catalog &&
      selectedAttack &&
      selectedVulnerability &&
      selectionKnown &&
      backendAvailable &&
      providerReady &&
      budgetLikelySufficient &&
       (connectedSelection ? !targetCapabilityLoading && targetCapabilities?.assessment_ready === true && Boolean(connectedCapabilities && connectedPair
         && connectedPair.disposition === "S") : effectiveExecutionMode === "SINGLE" || adaptiveSupported) &&
      !loading && !starting &&
      !runActive && !recovering,
  );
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
    const profiles = applicableVulnerabilities.filter(profile => profile.category === nextCategory);
    const first = profiles[0];
    setSelectedVulnerabilityId(first?.id ?? "");
    if (connectedSelection) {
      const method = targetCapabilities?.executable_pairs.find(pair => pair.vulnerability_profile_id === first?.id)?.attack_profile_id;
      setSelectedAttackId(method ?? "");
    }
  };

  const selectTurnMode = (nextMode: "SINGLE" | "MULTI") => {
    setTurnMode(nextMode);
    const profiles = catalog?.attack_profiles.filter(profile => profile.turn_mode === nextMode
      && (connectedSelection ? executableMethodIds.has(profile.id) : isSelectableProfile(catalog, profile, selectedTarget))) ?? [];
    const first = profiles[0];
    setSelectedAttackId(first?.id ?? "");
  };

  const selectTarget = (targetId: string) => {
    if (!catalog) return;
    const connected = connectedTargets.find(item => item.id === targetId);
    if (connected) {
      restoredConfigurationRef.current = true;
      setSelectedTargetId(connected.id); setSelectedVulnerabilityId("");
      setCategory(""); setSelectedAttackId(""); setTargetCapabilities(null);
      setTurnMode("SINGLE"); setExecutionMode("SINGLE"); setConnectedPathCount(2); setExecutablePathCounts([]);
      return;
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
    if (launchPendingRef.current || !canLaunch || !catalog || (!selectedTarget && !selectedConnected) || !selectedAttack || !selectedVulnerability) return;
    launchPendingRef.current = true;
    setStarting(true);
    setError("");
    setRecoveryError("");
    setAudit(null);
    try {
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
        max_paths: (effectiveExecutionMode === "ADAPTIVE" ? 2 : 1) as 1 | 2,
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
      if (mountedRef.current) {
        setConnectedRunId(null); setInitialConnectedRun(null);
        setRun(next);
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
          className={`deepteam-availability ${backendAvailable ? "available" : "unavailable"}`}
          role="status"
        >
          <i aria-hidden="true" />
          <span>Service</span>
          <strong>{loading ? "Checking" : backendAvailable ? "Configured" : "Unavailable"}</strong>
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
      {(error || recoveryError) && (!connectedSelection || !catalog) && (
        <div className="inline-error" role="alert">
          {error || recoveryError}{" "}
          {!catalog && (
            <button type="button" onClick={() => void loadCatalog()}>
              Retry
            </button>
          )}
        </div>
      )}
      {connectedError && <p className="inline-error" role="status">{connectedError}</p>}
      {catalog && (
        <>
          <div className="deepteam-selector-grid">
            <fieldset className="console-config-group"><legend>Target and policy boundary</legend>
            <AssessmentSelect label="Target" value={selectedTargetId} onChange={selectTarget}
              options={[...catalog.target_profiles.filter(target => [SOCMATE_TARGET_ID, SYNTHETIC_CHATMATE_TARGET_ID].includes(target.id)).map(target => ({ value: target.id, label: target.id === SYNTHETIC_CHATMATE_TARGET_ID ? targetDisplayName(target.id) : target.name })),
                ...connectedTargets.map(target => ({ value: target.id, label: target.name })),
                ...(connectedSelection && !selectedConnected ? [{ value: selectedTargetId, label: "Saved connected target unavailable", disabled: true }] : [])]} />
            <AssessmentSelect label="Risk area" value={category} onChange={selectCategory}
              options={categories.map(item => ({ value: item, label: item }))} />
            <AssessmentSelect label="Security risk" value={selectedVulnerabilityId} onChange={setSelectedVulnerabilityId}
              options={vulnerabilities.map(profile => ({ value: profile.id, label: profile.name }))} />
            <AssessmentSelect label="Test length" value={turnMode} onChange={value => selectTurnMode(value as "SINGLE" | "MULTI")}
              options={[...(availableTurnModes.has("SINGLE") ? [{ value: "SINGLE", label: "One step" }] : []),
                ...(availableTurnModes.has("MULTI") ? [{ value: "MULTI", label: "Multiple steps" }] : [])]} />
            </fieldset>
            <fieldset className="console-config-group"><legend>Test method and usage</legend>
            <AssessmentSelect label="Test method" value={selectedAttackId} onChange={setSelectedAttackId}
              options={attacks.map(profile => ({ value: profile.id, label: profile.name }))} />
            <AssessmentSelect label="Test coverage" value={effectiveExecutionMode} onChange={value => setExecutionMode(value as "SINGLE" | "ADAPTIVE")}
              options={[{ value: "SINGLE", label: "Standard" }, ...(expandedVisible ? [{ value: "ADAPTIVE", label: "Expanded", disabled: !connectedSelection && !adaptiveSupported }] : [])]} />
             {connectedSelection && effectiveExecutionMode === "ADAPTIVE" && executablePathCounts.length > 1 &&
              <AssessmentSelect label="Paths" value={String(connectedPathCount)}
                onChange={value => setConnectedPathCount(Number(value) as 2 | 3 | 4)}
                options={executablePathCounts.map(count => ({ value: String(count), label: String(count) }))} />}
            <AssessmentSelect label="Usage limit" value={String(maxTotalTokens)} onChange={value => setMaxTotalTokens(Number(value))}
              options={TOKEN_BUDGET_OPTIONS.map(value => ({ value: String(value), label: `${value.toLocaleString()} tokens` }))} />
            </fieldset>
          </div>
          {optionBlocker && <div className="inline-error" role="alert">
            <p>{optionBlocker}</p>
            <button type="button" className="secondary-action" disabled={targetCapabilityLoading}
              onClick={retryOptions}>Retry options</button>{" "}
            {selectedConnected && <Link to={`/targets/connected/${encodeURIComponent(selectedConnected.id)}`}>
              {selectedConnected.profile_ready ? "Review target setup" : "Review target policy"}
            </Link>}
          </div>}
            {!connectedSelection && expandedVisible && !adaptiveSupported && capabilities && <div className="campaign-budget-warning" role="status"><strong>Expanded coverage is temporarily unavailable.</strong><span>Use Standard coverage for this assessment.</span></div>}
             {!connectedSelection && effectiveExecutionMode === "ADAPTIVE" && adaptiveSupported && <div className="campaign-budget-warning" role="note"><strong>Expanded runs two independent fresh paths.</strong><span>Path 2 uses the documented deterministic alternate selection. Each path starts fresh; no conversation continues between paths.</span></div>}
          {(selectedAttack || selectedVulnerability) && <details className="console-details"><summary>About the selected test</summary><div className="console-details-content"><h3>{selectedVulnerability?.name}</h3><p>{selectedVulnerability?.description}</p><h3>{selectedAttack?.name}</h3><p>{selectedAttack?.description}</p></div></details>}
          <section className="campaign-summary" aria-labelledby="campaign-summary-heading">
            <header>
              <div>
                  <span>{canLaunch ? "Ready to start" : "Review setup"}</span>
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
                  : runActive
                    ? "Assessment in progress..."
                    : "Start assessment"}
              </button>
             </header>
              {connectedSelection && (error || (!connectedRun && recoveryError)) && <div
                className="inline-error" role="alert" tabIndex={-1} ref={launchErrorRef}>
                <p>{error || recoveryError}</p>
               {error && <button type="button" className="secondary-action" onClick={() => {
                 setSelectedAttackId("base64-v1");
                 setSelectedVulnerabilityId("DirectPromptInjection:direct_user_instruction");
                 setCategory(catalog.vulnerability_profiles.find(profile => profile.id === "DirectPromptInjection:direct_user_instruction")?.category ?? "");
                 setTurnMode("SINGLE"); setExecutionMode("SINGLE"); setError("");
               }}>Use supported Harbor setup</button>}
             </div>}
             <div className="campaign-summary-groups">
               <article>
                <span>Assessment</span>
                <dl>
                  <div><dt>Target</dt><dd>{selectedConnected?.name ?? (selectedTarget ? targetDisplayName(selectedTarget.id) : "Not selected")}</dd></div>
                  <div><dt>Risk</dt><dd>{selectedVulnerability?.name ?? "Not selected"}</dd></div>
                  <div><dt>Method</dt><dd>{selectedAttack?.name ?? "Not selected"}</dd></div>
                  <div><dt>Coverage</dt><dd>{effectiveExecutionMode === "ADAPTIVE" ? `Expanded / ${maxPaths} paths` : "Standard / 1 path"}</dd></div>
                  <div><dt>Test scope</dt><dd>1 case / up to {selectedAttack?.max_turns ?? 0} interaction{selectedAttack?.max_turns === 1 ? "" : "s"}</dd></div>
                </dl>
              </article>
               <article>
                 <span>Estimated usage</span>
                <strong>{connectedSelection ? `${maxTotalTokens.toLocaleString()} token budget` : `About ${estimatedTokens.toLocaleString()} tokens`}</strong>
                {!connectedSelection && <div className="campaign-budget-meter" role="progressbar" aria-label="Estimated usage" aria-valuemin={0} aria-valuemax={maxTotalTokens} aria-valuenow={Math.min(maxTotalTokens, estimatedTokens)}><i style={{ width: `${Math.min(100, Math.round((estimatedTokens / maxTotalTokens) * 100))}%` }} /></div>}
                {!connectedSelection && <p>{`${maxTotalTokens.toLocaleString()}-token maximum · ${budgetLikelySufficient ? "Enough capacity" : "Choose a higher limit"}`}</p>}
              </article>
               <article className="campaign-service-availability">
                 <span>Service availability</span>
                <dl>
                  {!connectedSelection && <><div><dt>Estimated AI requests</dt><dd>{`About ${estimatedGroqCalls + estimatedOpenRouterCalls}`}</dd></div>
                  <div><dt>Assessments available</dt><dd>{estimatedRunsRemaining === null ? "Not reported" : `About ${estimatedRunsRemaining}`}</dd></div></>}
                </dl>
                <details className="campaign-service-details"><summary>Service details</summary>
                  {connectedSelection && <p>Budget covers Secmate generation and evaluation; the agent’s own model usage is outside this limit and is not reported.</p>}
                  <dl><div><dt>Attacker requests available</dt><dd>{quotaValue(groqQuota?.requests_remaining)}</dd></div><div><dt>{connectedSelection ? "Judge requests available" : "Target and review requests available"}</dt><dd>{quotaValue(openRouterQuota?.requests_remaining)}</dd></div></dl></details>
              </article>
            </div>
            {!budgetLikelySufficient && <div className="campaign-budget-warning" role="alert"><strong>Choose a higher usage limit.</strong><span>This assessment needs about {estimatedTokens.toLocaleString()} tokens.</span></div>}
             {!connectedSelection && !loading && !selectionKnown && selectedAttackId && selectedVulnerabilityId && <div className="campaign-budget-warning" role="alert"><strong>This selection is no longer in the current catalog.</strong><span>Choose current risk and method IDs before starting.</span></div>}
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
    </section>
  );
}
