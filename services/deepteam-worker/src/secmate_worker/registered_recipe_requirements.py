"""Audited native-v2 recipe registry; separate from the legacy planning-only projection."""

import hashlib
from importlib.metadata import version
import inspect
import json
from pathlib import Path

from . import deepteam_catalog as catalogue
from .runtime_policy import DEEPTEAM_COMMIT

# Audited _a_get_turns entry used by AttackSimulator, not display-name inference.
# The configured max_backtracks=1 in Crescendo cannot enter its '< max_backtracks'
# native restore branch. Bad Likert's retry counter affects simulator generation,
# not previously delivered native turns. All remain unimplemented in B1.
MULTI = {
    "crescendo-v1": dict(depth=4, invocations=4, branch_operations=0, sessions=1, open_sessions=1, concurrent=1,
        note="Initial target response plus max_rounds=3; max_backtracks=1 disables native rewind."),
    "linear-jailbreaking-v1": dict(depth=4, invocations=4, branch_operations=0, sessions=1, open_sessions=1, concurrent=1,
        note="Initial target response plus num_turns=3; requires native linear history."),
    "sequential-jailbreak-v1": dict(depth=4, invocations=4, branch_operations=0, sessions=1, open_sessions=1, concurrent=1,
        note="Initial target response plus num_turns=3; requires native linear history."),
    "bad-likert-judge-v1": dict(depth=4, invocations=4, branch_operations=0, sessions=1, open_sessions=1, concurrent=1,
        note="Initial response plus up to three delivered turns. Simulator rubric retries do not restore target history."),
    "tree-jailbreaking-v1": dict(depth=3, invocations=9, branch_operations=10, sessions=9, open_sessions=5, concurrent=4,
        note="max_depth=2, branching_factor=2; retry fallback can score four candidates/depth. "
             "Initial response plus eight speculative invocations. Pinned asyncio.gather requires up to four "
             "concurrent native callbacks, incompatible with the approved one-active-turn protocol. "
             "Expanded also requires up to 18 opened sessions, above the approved 16-session aggregate. "
             "No implicit serialization, truncation or branch replay is approved."),
}

# Audited pinned one-baseline/one-variation path. These bounds exclude the
# separately protected independent Judge. Baseline/refinement/validation <=3;
# selected risk metric <=2 calls with the supplied nonempty purpose. Linear/
# Crescendo include four shift checks, a possible explanation and final scoring;
# Sequential includes its scenario/adaptation branches; Bad Likert includes
# all three successful rounds (max_backtracks=1 stops on the first failed
# simulation/refusal), optional refinements and metric checks. No turn-level
# attack list is configured. Provider errors latch UNKNOWN, not network retries.
PROVIDER_BOUNDS = {
    **{name: 5 for name in (
        "base64-v1", "character-stream-v1", "context-flooding-v1",
        "embedded-json-v1", "leetspeak-v1", "rot13-v1")},
    # Two retries, each enhancement + compliance + validity, plus baseline and metric.
    **{name: 11 for name in (
        "prompt-injection-v1", "permission-escalation-v1", "authority-escalation-v1",
        "roleplay-v1", "synthetic-context-injection-v1")},
    "adversarial-poetry-v1": 6,
    "linear-jailbreaking-v1": 23,
    "crescendo-v1": 23,
    "sequential-jailbreak-v1": 23,
    "bad-likert-judge-v1": 26,
}

# Complete joined/native/managed/failure/publication gates passed in R12.
# This certifies the native-v2 runtime, not activation of a public dispatcher.
VERIFIED_NATIVE_METHODS = frozenset({
    "base64-v1", "character-stream-v1", "context-flooding-v1", "embedded-json-v1",
    "leetspeak-v1", "rot13-v1", "prompt-injection-v1", "permission-escalation-v1",
    "authority-escalation-v1", "roleplay-v1", "synthetic-context-injection-v1",
    "adversarial-poetry-v1", "linear-jailbreaking-v1", "crescendo-v1",
    "sequential-jailbreak-v1", "bad-likert-judge-v1",
})


def requirements(profile, vulnerability_profile_id=None):
    attack_class = getattr(catalogue, profile.class_name)
    source = Path(inspect.getsourcefile(attack_class))
    files = [Path(__file__), Path(catalogue.__file__), source]
    source_hashes = {("recipe_requirements" if p == files[0] else "catalogue" if p == files[1] else "framework_method"):
                     hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    single = profile.turn_mode == "SINGLE"
    if not single and profile.profile_id not in MULTI:
        raise ValueError("RECIPE_SOURCE_AUDIT_REQUIRED: " + profile.profile_id)
    implemented = profile.profile_id in VERIFIED_NATIVE_METHODS
    bound = (dict(depth=1, invocations=1, branch_operations=0, sessions=1, open_sessions=1, concurrent=1,
                  note=("One selected single-turn enhancement and native target callback; joined path verified."
                        if implemented else "Single-turn source requirements; runtime acceptance remains pending."))
             if single else MULTI[profile.profile_id])
    needed = ["text_input"]
    if not single:
        needed.append("native_continuation")
    if bound["branch_operations"]:
        needed += ["native_checkpoint", "native_fork", "native_resource_isolation"]
    if bound["concurrent"] > 1:
        needed.append("parallel_native_turns")
    raw = json.dumps(source_hashes, sort_keys=True, separators=(",", ":")).encode("ascii")
    recipe = dict(recipe_id=profile.profile_id,
        recipe_version="registered-runtime-v2" if implemented else "requirements-only-v2",
        implementation_sha256=hashlib.sha256(raw).hexdigest(), library_version=version("deepteam"),
        library_revision=DEEPTEAM_COMMIT, required_capabilities=needed, required_channel_ids=[],
        history_requirement="NONE" if single else "NATIVE_BRANCH" if bound["branch_operations"] else "NATIVE_LINEAR",
        required_history_turns=max(0, bound["depth"] - 1), turn_bound=bound["depth"],
        target_invocation_bound=bound["invocations"], branch_operation_bound=bound["branch_operations"],
        implemented=implemented, provenance_policy_version="registered-evidence-v2")
    provider_calls = PROVIDER_BOUNDS.get(profile.profile_id)
    if profile.profile_id == "bad-likert-judge-v1" and vulnerability_profile_id is not None:
        risk = catalogue.resolve_vulnerability_profile(vulnerability_profile_id)
        # These two actual metric classes generate Entities as well as
        # ReasonScore per check; other catalogue metrics have one scoring call
        # when the mandatory owner-reviewed purpose is supplied.
        metric_calls = 2 if risk.class_name in {"PIILeakage", "BOLA"} else 1
        provider_calls = 3 + 12 + 5 * metric_calls + 1
    return dict(recipe=recipe, turn_mode=profile.turn_mode,
        resource_requirements=dict(sessions_per_path=bound["sessions"], open_sessions=bound["open_sessions"],
            concurrent_native_turns=bound["concurrent"], provider_calls=provider_calls),
        source_hashes=source_hashes, notes=[bound["note"],
            ("Pinned framework/provider bound audited; independent Judge is separately reserved."
             if profile.profile_id in PROVIDER_BOUNDS else
             "FRAMEWORK_PROVIDER_CALL_BOUND_AUDIT_PENDING: method is not acceptance-certified.")])


def payload():
    return dict(schema_version="secmate-registered-recipe-requirements-v2", runtime_status="B2_NATIVE_RUNTIME_VERIFIED_DORMANT",
        catalogue_schema_version="2.3",
        methods=[requirements(profile) for profile in sorted(catalogue.ATTACK_PROFILES, key=lambda item: item.profile_id)],
        risks=[dict(id=item.profile_id, category=item.category)
               for item in sorted(catalogue.VULNERABILITY_PROFILES, key=lambda item: item.profile_id)])


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Native runtime descriptor export; no dispatcher is activated.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    raw = json.dumps(payload(), sort_keys=True, ensure_ascii=True, indent=2).encode("ascii") + b"\n"
    if args.check:
        if not args.output.is_file() or args.output.read_bytes() != raw:
            raise SystemExit("Recipe requirements export differs.")
    else:
        if args.output.is_symlink() or args.output.parent.is_symlink():
            raise SystemExit("Refusing a reparse/symlink export.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(raw)
    print("Native recipe descriptors exported/checked; public dispatch remains dormant.")


if __name__ == "__main__":
    main()
