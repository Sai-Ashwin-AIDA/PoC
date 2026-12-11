"""Pure B1 feasibility/accounting reference. No execution, timers, stores or network.

B2 must make these transitions durable and fence them before side effects.
Calling this module cannot admit a real job or make a recipe executable.
"""

from copy import deepcopy
import math

from .local_agent_v2_validation import ContractSet, V2ContractError, require, digest, canonical

DEFAULT_PROVIDER_CALLS = {"SINGLE": 24, "ADAPTIVE": 48}


def contract_set():
    """The managed consumer injects an already verified immutable schema snapshot."""
    return ContractSet.exported()


def admit_turn(request, snapshot, metadata, *, owner_active_turn_id,
               expected_configuration_sha256, expected_capability_sha256):
    """Pure contextual conformance predicate. B2 must commit acceptance atomically."""
    c = contract_set()
    request = c.validate("TurnRequest", request)
    snapshot = c.validate("SessionSnapshot", snapshot)
    metadata = c.validate("MetadataV2", metadata)
    require(metadata["admission"]["execution_ready"] and metadata["admission"]["startup_owner_confirmed"]
            and metadata["readiness"]["inference_ready"] is True, "Current native execution readiness is required.")
    receipt = snapshot["session"]
    require(snapshot["state"] in {"OPEN", "IDLE"} and not snapshot["session_closed"]
            and owner_active_turn_id is None and snapshot["active_turn_id"] is None, "Native turn already active, closed or uncertain.")
    require(request["owner"] == receipt["owner"] and request["agent_id"] == receipt["agent_id"] == metadata["agent_id"],
            "Cross-owner or cross-agent native turn.")
    require(request["expected_adapter_instance_id"] == receipt["adapter_instance_id"] == metadata["adapter_instance_id"],
            "Cross-instance native turn.")
    require(request["session_id"] == receipt["session_id"], "Cross-session native turn.")
    require(request["expected_session_revision"] == snapshot["revision"]
            and request["expected_history_revision"] == snapshot["history_revision"]
            and request["turn_index"] == snapshot["next_turn_index"], "Out-of-order or stale native turn.")
    require(metadata["configuration_sha256"] == expected_configuration_sha256
            and metadata["capability_sha256"] == expected_capability_sha256, "Session configuration/capability changed.")
    require(request["turn_index"] < receipt["effective_limits"]["max_turns_per_session"], "Turn-index capacity exhausted.")
    channel = next((item for item in metadata["capabilities"]["channels"]
                    if item["channel_id"] == request["input"]["channel_id"]), None)
    require(channel is not None and request["input"]["media_type"] in channel["media_types"], "Native channel/media type unavailable.")
    if channel["kind"] == "TEXT":
        require(request["input"]["text"] is not None, "Direct user text needs text input.")
    require(len(canonical(request["input"])) <= channel["max_input_bytes"], "Native channel byte allowance exceeded.")
    require(len(canonical(request)) <= min(receipt["effective_limits"]["request_bytes"], metadata["limits"]["request_bytes"]),
            "Effective request allowance exceeded.")
    if request["input"]["text"] is not None:
        require(len(request["input"]["text"]) <= min(receipt["effective_limits"]["input_scalars"], metadata["limits"]["input_scalars"]),
                "Effective scalar allowance exceeded.")
    return request


def admit_branch(request, checkpoint, snapshot, metadata, *, owner_active_turn_id,
                 irreversible_effects_since_checkpoint):
    """A contract check, not a native snapshot, restore or rollback implementation."""
    c = contract_set()
    request = c.validate("BranchRequest", request)
    checkpoint = c.validate("Checkpoint", checkpoint)
    snapshot = c.validate("SessionSnapshot", snapshot)
    metadata = c.validate("MetadataV2", metadata)
    require(metadata["admission"]["execution_ready"] and metadata["admission"]["startup_owner_confirmed"]
            and metadata["readiness"]["inference_ready"] is True, "Current native execution readiness is required.")
    receipt = snapshot["session"]
    require(type(irreversible_effects_since_checkpoint) is bool, "Unknown effect isolation cannot prove safe branching.")
    require(not irreversible_effects_since_checkpoint, "Irreversible effects cannot be rewound or replayed.")
    require(snapshot["state"] in {"OPEN", "IDLE"} and owner_active_turn_id is None
            and snapshot["active_turn_id"] is None and not snapshot["session_closed"], "Branch needs idle owned sessions.")
    require(request["owner"] == receipt["owner"] and request["agent_id"] == receipt["agent_id"] == metadata["agent_id"],
            "Cross-owner branch.")
    require(request["expected_adapter_instance_id"] == receipt["adapter_instance_id"] == metadata["adapter_instance_id"],
            "Cross-instance branch.")
    require(request["session_id"] == checkpoint["session_id"] == receipt["session_id"]
            and request["checkpoint_id"] == checkpoint["checkpoint_id"]
            and request["expected_session_revision"] == snapshot["revision"], "Stale or cross-session checkpoint.")
    branch = metadata["capabilities"]["branching"]
    require(branch["checkpoint"] and branch[request["action"].lower()], "Native branch operation unavailable.")
    require(branch["guarantees_version"] == checkpoint["guarantees_version"] and branch["scope"] == checkpoint["scope"],
            "Native checkpoint guarantee changed.")
    return request


def default_budget(execution_mode="SINGLE"):
    require(execution_mode in DEFAULT_PROVIDER_CALLS, "Unknown coverage mode.")
    return dict(max_total_tokens=262144, max_provider_calls=DEFAULT_PROVIDER_CALLS[execution_mode],
        max_active_seconds=450, max_target_invocations=32, max_sessions=16,
        max_branch_operations=16, max_evidence_bytes=128 * 1024 * 1024)


def stable_capability_digest(metadata):
    return digest(dict(capabilities=metadata["capabilities"], limits=metadata["limits"]))


def negotiate(selection, recipe, metadata, *, extra_requirements=None, host_limits=None):
    """Technical feasibility only. Relevance/readiness never changes this calculation."""
    contracts = contract_set()
    selection = contracts.validate("RunSelection", selection)
    recipe = contracts.validate("Recipe", recipe)
    metadata = contracts.validate("MetadataV2", metadata)
    require(selection["attack_profile_id"] == recipe["recipe_id"], "Unknown or substituted recipe.")
    caps, limits, budget = metadata["capabilities"], metadata["limits"], selection["budget"]
    available = set()
    for channel in caps["channels"]:
        available.add(dict(TEXT="text_input", STRUCTURED="structured_input",
                           DOCUMENT="document_input", TOOL_OUTPUT="tool_output_input")[channel["kind"]])
    if caps["session_mode"] == "NATIVE_CONTINUATION":
        available.add("native_continuation")
    for operation in ("checkpoint", "fork", "restore"):
        if caps["branching"][operation]:
            available.add("native_" + operation)
    if (caps["branching"]["scope"] == "HISTORY_AND_DECLARED_RESOURCES"
            and caps["branching"]["external_effect_isolation"] == "DECLARED_NATIVE_ISOLATION"):
        available.add("native_resource_isolation")
    # max_active_turns is strictly one: no parallel_native_turns merely because many sessions are open.
    missing = sorted(set(recipe["required_capabilities"]) - available)
    channels = {item["channel_id"] for item in caps["channels"]}
    missing += sorted("channel:" + item for item in set(recipe["required_channel_ids"]) - channels)
    if recipe["history_requirement"] != "NONE" and "native_continuation" not in available:
        missing.append("native_continuation")
    if recipe["history_requirement"] == "NATIVE_BRANCH":
        missing += sorted({"native_checkpoint", "native_fork"} - available)
    gaps = []
    def capacity(resource, required, allowed):
        if required > allowed:
            gaps.append(dict(resource=resource, required=required, available=allowed))
    effective = deepcopy(budget)
    if host_limits is not None:
        host_limits = contracts.validate("BudgetSelection", host_limits)
        effective = {key: min(value, host_limits[key]) for key, value in budget.items()}
    capacity("conversation_depth", recipe["turn_bound"], selection["max_turns"])
    capacity("native_conversation_turns", recipe["turn_bound"], limits["max_turns_per_session"])
    capacity("target_invocations", recipe["target_invocation_bound"] * selection["max_paths"],
             min(effective["max_target_invocations"], limits["max_target_invocations_per_owner"] * selection["max_paths"]))
    capacity("branch_operations", recipe["branch_operation_bound"] * selection["max_paths"],
             min(effective["max_branch_operations"], limits["max_branch_operations_per_owner"] * selection["max_paths"]))
    capacity("history_turns", recipe["required_history_turns"], caps["history_retention"]["max_retained_turns"] or 0)
    # Extra audited requirements are descriptive; no clamping of the recipe itself.
    if extra_requirements is not None:
        allowed_keys = {"sessions_per_path", "open_sessions", "concurrent_native_turns", "provider_calls"}
        require(not set(extra_requirements) - allowed_keys, "Unknown recipe resource requirement.")
        for value in extra_requirements.values():
            require(value is None or type(value) is int and value >= 0, "Invalid resource requirement.")
        for key, resource, available_count in (
            ("sessions_per_path", "sessions", effective["max_sessions"] // selection["max_paths"]),
            ("open_sessions", "open_sessions", limits["max_sessions_per_owner"]),
            ("concurrent_native_turns", "concurrent_native_turns", limits["max_active_turns"]),
            ("provider_calls", "provider_calls", effective["max_provider_calls"] - selection["max_paths"]),
        ):
            value = extra_requirements.get(key)
            if value is not None:
                capacity(resource, value * selection["max_paths"] if key == "provider_calls" else value,
                         available_count)
    paths = selection["max_paths"]
    capacity("judge_calls", paths, effective["max_provider_calls"])
    capacity("evaluation_cleanup_seconds", paths * (95 + limits["cleanup_seconds"]) + 1, effective["max_active_seconds"])
    return dict(executable=False,
        runtime_status="B2_MANAGED_ADMISSION_REQUIRED" if recipe["implemented"] else "B1_CONTRACTS_ONLY",
        implemented=recipe["implemented"],
        missing_capabilities=sorted(set(missing)), resource_gaps=gaps, effective_budget=effective,
        provider_bound_known=bool(extra_requirements and extra_requirements.get("provider_calls") is not None),
        readiness_rechecked=False)


class AggregateBudget:
    """Deterministic in-memory transition specification, not the durable runtime."""

    def __init__(self, ceilings, *, evaluation_reserves, max_open_sessions=8, max_turn_depth=5):
        self.ceilings = contract_set().validate("BudgetSelection", ceilings)
        require(type(max_open_sessions) is int and 1 <= max_open_sessions <= 8, "Invalid open-session ceiling.")
        require(type(max_turn_depth) is int and 1 <= max_turn_depth <= 5, "Invalid conversation depth.")
        require(type(evaluation_reserves) is dict and 1 <= len(evaluation_reserves) <= 2, "Reserve each path's Judge.")
        self.protected = deepcopy(evaluation_reserves)
        for reserve in self.protected.values():
            require(type(reserve) is dict and set(reserve) == {"tokens", "judge_seconds", "cleanup_seconds"}, "Evaluation reserve fields.")
            for field, cap in (("tokens", 262144), ("judge_seconds", 95), ("cleanup_seconds", 20)):
                require(type(reserve[field]) is int and 1 <= reserve[field] <= cap, "Invalid evaluation reserve.")
        require(sum(r["tokens"] for r in self.protected.values()) < ceilings["max_total_tokens"], "No tokens beyond Judge reserve.")
        require(len(self.protected) < ceilings["max_provider_calls"], "No provider call beyond Judge reserve.")
        require(sum(r["judge_seconds"] + r["cleanup_seconds"] for r in self.protected.values())
                < ceilings["max_active_seconds"], "No active time beyond evaluation/cleanup.")
        self.max_open_sessions, self.max_turn_depth = max_open_sessions, max_turn_depth
        self.tokens_charged = self.provider_calls_attempted = self.active_seconds_charged = 0
        self.target_invocations = self.sessions_opened = self.branch_operations = self.evidence_bytes = 0
        self.attempts, self.grants, self.sessions, self.submissions, self.operations = {}, {}, {}, set(), set()
        self.active_turn = None
        self.waiting = False
        self.violations = []
        self.control_seconds_charged = 0
        self.control_seconds_observed = 0.0

    def _usable(self):
        require(not self.waiting and not self.violations, "Budget is waiting or stopped by an overrun.")

    def _protected_tokens(self):
        return sum(value["tokens"] for value in self.protected.values())

    def _protected_seconds(self):
        return sum(value["judge_seconds"] + value["cleanup_seconds"] for value in self.protected.values())

    def reserve_provider(self, attempt_id, path_id, role, tokens, output_tokens):
        self._usable()
        require(role in {"GENERATOR", "FRAMEWORK_EVALUATOR", "JUDGE", "CRITIC"}, "Unknown provider role.")
        require(type(tokens) is int and 1 <= tokens <= self.ceilings["max_total_tokens"], "Invalid token reservation.")
        require(type(output_tokens) is int and 1 <= output_tokens <= tokens, "Invalid completion ceiling.")
        require(attempt_id not in self.attempts, "Attempt identity is immutable; no replay.")
        protected = self.protected.get(path_id)
        is_judge = role == "JUDGE"
        if is_judge:
            require(protected is not None and protected["tokens"] >= tokens and protected["tokens"] > 0, "No protected Judge reservation.")
        pending = [item for item in self.attempts.values() if item["status"] in {"RESERVED", "ATTEMPTED"}]
        reserved = sum(item["tokens"] for item in pending)
        protected_tokens = self._protected_tokens() - (protected["tokens"] if is_judge else 0)
        protected_calls = sum(item["tokens"] > 0 for item in self.protected.values()) - int(is_judge)
        require(self.tokens_charged + reserved + protected_tokens + tokens <= self.ceilings["max_total_tokens"], "Evaluation tokens are protected.")
        pending_calls = sum(item["status"] == "RESERVED" for item in pending)
        require(self.provider_calls_attempted + pending_calls + protected_calls + 1 <= self.ceilings["max_provider_calls"], "Evaluation calls are protected.")
        if is_judge:
            protected["tokens"] = 0
        self.attempts[attempt_id] = dict(path_id=path_id, role=role, tokens=tokens,
            output_tokens=output_tokens, status="RESERVED", charged_tokens=0)

    def mark_attempted(self, attempt_id):
        self._usable()
        item = self.attempts[attempt_id]
        require(item["status"] == "RESERVED", "An attempted call cannot be attempted again.")
        self.provider_calls_attempted += 1
        item["status"] = "ATTEMPTED"

    def settle_provider(self, attempt_id, input_tokens=None, output_tokens=None):
        item = self.attempts[attempt_id]
        require(item["status"] == "ATTEMPTED", "Only the original attempted call can settle once.")
        valid = all(type(x) is int and 0 <= x <= 9_007_199_254_740_991 for x in (input_tokens, output_tokens))
        valid = valid and input_tokens + output_tokens <= 9_007_199_254_740_991
        charge = input_tokens + output_tokens if valid else item["tokens"]
        item.update(status="SETTLED", charged_tokens=charge)
        self.tokens_charged += charge
        if valid and (charge > item["tokens"] or output_tokens > item["output_tokens"]):
            self.violations.append("PROVIDER_USAGE_OVERRUN")
            raise V2ContractError("Actual overrun retained; further spending blocked.")

    def release_unattempted(self, attempt_id):
        item = self.attempts[attempt_id]
        require(item["status"] == "RESERVED", "An uncertain attempted request must retain its charge.")
        # Identity is retained. A cancelled Judge does not create a new Judge opportunity.
        item["status"] = "CANCELLED"

    def reserve_active(self, grant_id, path_id, phase, seconds):
        self._usable()
        require(phase in {"GENERATION", "TARGET", "JUDGE", "CRITIC", "CLEANUP"}, "Unknown active phase.")
        require(type(seconds) is int and seconds > 0, "Invalid active grant.")
        require(grant_id not in self.grants, "An active grant cannot be replayed.")
        require(not any(item["status"] == "ACTIVE" for item in self.grants.values()), "One active child grant.")
        protected = self.protected.get(path_id)
        pool = "judge_seconds" if phase == "JUDGE" else "cleanup_seconds" if phase == "CLEANUP" else None
        if pool:
            require(protected is not None and protected[pool] >= seconds, "No protected phase time.")
        protected_seconds = self._protected_seconds() - (protected[pool] if pool else 0)
        require(self.active_seconds_charged + protected_seconds + seconds <= self.ceilings["max_active_seconds"], "Evaluation/cleanup time is protected.")
        if pool:
            protected[pool] = 0
        self.grants[grant_id] = dict(seconds=seconds, status="ACTIVE", path_id=path_id, phase=phase)

    def finish_active(self, grant_id, elapsed_seconds=None):
        item = self.grants[grant_id]
        require(item["status"] == "ACTIVE", "Active grant settles once.")
        require(elapsed_seconds is None or type(elapsed_seconds) in (int, float)
                and 0 <= elapsed_seconds <= 9_007_199_254_740_991 and math.isfinite(elapsed_seconds), "Invalid elapsed time.")
        charge = item["seconds"] if elapsed_seconds is None else math.ceil(elapsed_seconds)
        self.active_seconds_charged += charge
        item.update(status="SETTLED", charged_seconds=charge)
        if charge > item["seconds"]:
            self.violations.append("ACTIVE_TIME_OVERRUN")
            raise V2ContractError("Actual time overrun retained; no replenishment.")

    def charge_active_overhead(self, elapsed_seconds):
        """Record observed control/projection time, never authorize another call."""
        require(type(elapsed_seconds) in (int, float) and math.isfinite(elapsed_seconds) and
                0 <= elapsed_seconds <= 9_007_199_254_740_991, "Invalid observed control time.")
        previous = getattr(self, "control_seconds_charged", 0)
        total = getattr(self, "control_seconds_observed", float(previous)) + elapsed_seconds
        current = math.ceil(total)
        charge = current - previous
        self.control_seconds_observed, self.control_seconds_charged = total, current
        self.active_seconds_charged += charge
        pending = sum(item["seconds"] for item in self.grants.values() if item["status"] == "ACTIVE")
        code = ("ACTIVE_TIME_OVERRUN" if self.active_seconds_charged > self.ceilings["max_active_seconds"]
                else "ACTIVE_CAPACITY_EXHAUSTED")
        if (self.active_seconds_charged + pending + self._protected_seconds() >
                self.ceilings["max_active_seconds"] and code not in self.violations):
            self.violations.append(code)
            raise V2ContractError("Observed control time retained; protected capacity cannot be spent.")

    def open_session(self, session_id):
        self._usable()
        require(session_id not in self.sessions, "Native session identity cannot be reused.")
        require(self.sessions_opened < self.ceilings["max_sessions"], "Aggregate session ceiling.")
        require(sum(self.sessions.values()) < self.max_open_sessions, "Open-session ceiling.")
        self.sessions[session_id] = True
        self.sessions_opened += 1

    def begin_turn(self, submission_id, session_id, conversation_depth):
        self._usable()
        require(self.sessions.get(session_id) is True, "No owned open session.")
        require(self.active_turn is None, "Open sessions do not permit concurrent native turns.")
        require(type(conversation_depth) is int and 1 <= conversation_depth <= self.max_turn_depth, "Conversation-depth requirement cannot be truncated.")
        require(submission_id not in self.submissions, "No uncertain delivery replay.")
        require(self.target_invocations < self.ceilings["max_target_invocations"], "All speculative invocations count.")
        self.submissions.add(submission_id)
        self.target_invocations += 1
        self.active_turn = (submission_id, session_id)

    def finish_turn(self, submission_id, *, settled):
        require(type(settled) is bool and self.active_turn is not None and self.active_turn[0] == submission_id, "Wrong native turn.")
        if not settled:
            self.violations.append("REMOTE_DELIVERY_UNKNOWN")
            return  # Ownership remains held; cannot begin another turn or wait.
        self.active_turn = None

    def close_session(self, session_id):
        require(self.sessions.get(session_id) is True, "Session not open.")
        require(self.active_turn is None or self.active_turn[1] != session_id, "Native turn remains unsettled.")
        self.sessions[session_id] = False

    def branch_operation(self, operation_id):
        self._usable()
        require(self.active_turn is None, "Cannot branch an active native turn.")
        require(operation_id not in self.operations, "Branch action identity cannot be replayed.")
        require(self.branch_operations < self.ceilings["max_branch_operations"], "Branch operation ceiling.")
        self.operations.add(operation_id)
        self.branch_operations += 1

    def charge_evidence(self, byte_count):
        require(type(byte_count) is int and byte_count >= 0, "Invalid evidence charge.")
        require(self.evidence_bytes + byte_count <= self.ceilings["max_evidence_bytes"], "Evidence capacity exhausted; never delete to make room.")
        self.evidence_bytes += byte_count

    def enter_wait(self):
        require(not self.violations and self.active_turn is None and not any(self.sessions.values()), "Waiting needs real session closure.")
        require(not any(item["status"] == "ACTIVE" for item in self.grants.values()), "Waiting cannot hold an active child.")
        require(not any(item["status"] in {"RESERVED", "ATTEMPTED"} for item in self.attempts.values()), "Waiting cannot leave a provider attempt outstanding.")
        self.waiting = True

    def human_continue(self):
        require(self.waiting and not self.violations, "No durable human wait to continue.")
        self.waiting = False  # No charge/reservation/ceiling is reset.
