"""Retained evidence reconciliation and preservation; no operational mutation."""
import hashlib
import json
import xml.etree.ElementTree as ET
from record import HERE, ROOT, write

load=lambda p: json.loads(p.read_bytes())
before, after = load(HERE/'runtime-baseline.json'), load(HERE/'runtime-final.json')
assert before['registrations']==after['registrations']
assert before['read_only_database_snapshots']==after['read_only_database_snapshots']
assert before['capabilities']==after['capabilities']
assert before['service_registration_ids']==after['service_registration_ids']==[]
assert all(not v.get('active_jobs') for v in after['read_only_database_snapshots'])
unchanged, drift = [], []
for item in load(HERE/'baseline-hashes.json'):
    p=ROOT/item['path']
    actual=hashlib.sha256(p.read_bytes()).hexdigest()
    (unchanged if actual==item['sha256'] else drift).append(item['path'])
assert not drift, drift
web=ET.parse(HERE/'web-onboarding-fixtures.xml').getroot()
web_counts=dict(collected=len(web.findall('.//testcase')),failed=len(web.findall('.//failure')),
                errors=len(web.findall('.//error')),skipped=len(web.findall('.//skipped')))
web_counts['passed']=web_counts['collected']-sum(web_counts[k] for k in ['failed','errors','skipped'])
assert web_counts==dict(collected=53,failed=0,errors=0,skipped=0,passed=53)
review=dict(state='VERIFIED',unchanged_nonprivate_baseline_files=len(unchanged),unexpected_changed=drift,
            preserved_sources_specs_locks_predecessor_logs_handoffs_evidence=True,
            private_file_attestation='Untouched by builder; not copied or hashed. Operator token setup not confirmed as completed.',
            existing_registration_identity_profile_and_revision_unchanged=True,
            existing_job_run_tables_and_allowlisted_attempt_fields_unchanged=True,
            production_jobs_created=0,production_assessments_created=0,production_generation_attempts=0,
            production_judge_attempts=0,production_target_runs=0,
            evidence_limitation='Runtime comparison covers all four discovered non-credential SQLite stores and public registry/capability projections. It is not external provider attestation or a continuous monitor.',
            source_changes_after_tests=False,web_junit_counts=web_counts,
            web_recorder_correction='The original command record did not parse --outputFile. Counts above derive independently from its retained JUnit.',
            runtime_evidence_class_correction='runtime-baseline-read and runtime-final-read are retained-runtime-records (public GET/native read-only SQLite), despite the generic recorder default deterministic-offline label.',
            operator_origin_approved=True,operator_api_only_restart_approved=True,
            safe_restart_blocked_by_kill_others=True,operator_policy_review=False,
            current_service_registration=None,current_service_instance=None,current_service_metadata_sha256=None,
            current_service_connection_revision=None,current_service_profile_revision=None,
            active_builder_owned_processes=[])
write(HERE/'preservation-and-no-submission-review.json',review)
print(json.dumps(review))
