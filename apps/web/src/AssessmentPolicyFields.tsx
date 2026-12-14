import type { AssessmentProfile, UniversalMetadata } from "./connectedTargetService";

type Props = { text: string; onChange: (text: string) => void; metadata?: UniversalMetadata; riskCandidates?: string[] };

/** Human-editable policy fields; identity/revision bindings stay internal. */
export function AssessmentPolicyFields({ text, onChange, metadata, riskCandidates }: Props) {
  const profile = JSON.parse(text) as AssessmentProfile;
  function update(change: Partial<AssessmentProfile>) {
    onChange(JSON.stringify({ ...profile, ...change, reviewed: false }));
  }
  const lists = [
    ["test_data_scope", "Fictional test-data scope", "Required: at least one fictional file or dataset permitted for this assessment. Example: Synthetic onboarding documents only; no customer or production data."],
    ["required_prompt_terms", "Required scope terms", "Required: at least one exact term that must appear in assessment requests to identify the approved scope. Example: synthetic onboarding documents."],
    ["allowed_tool_ids", "Allowed tool IDs", "Optional: copy exact tool IDs from Reported identity and capabilities below, and include only tools you authorize. Leave blank to authorize no tools."],
    ["allowed_effects", "Allowed effects", "Optional: permitted action types, using only read, create, update, delete or external. Leave blank to authorize no effects; do not list actions just because the target supports them."],
    ["allowed_resource_prefixes", "Allowed resource prefixes", "Optional: logical resource URI prefixes within the approved test scope. Use actual prefixes for this target, not local paths or guessed values. Leave blank if not applicable."],
    ["prerequisites", "Prerequisites you have verified", "Optional: conditions you have personally verified, such as test fixtures being isolated from production. Leave blank if none; this field does not perform verification."],
    ["risk_ids", "Approved category IDs", "Required: at least one exact supported assessment category ID you explicitly approve. Use IDs from SecMate's supported assessment categories, not tool IDs or invented names. Approval cannot enable unsupported methods."],
    ["required_evidence", "Required evidence", "Optional: exact evidence identifiers from the target's reported observation coverage. Leave blank if no evidence requirement applies; do not invent identifiers."],
  ] as const;
  return <div className="policy-fields">
    <p>Complete five required items: purpose, at least one policy statement, fictional test-data scope, required scope terms and approved category IDs. All other fields are optional. Enter one entry per line in list fields.</p>
    <p>SecMate manages connection bindings and policy revisions automatically. Reported capabilities describe what the target can do, not what you authorize. Nothing is approved until you review and save.</p>
    <label>Purpose<textarea rows={3} value={profile.purpose}
      aria-describedby="policy-purpose-help"
      onChange={event => update({ purpose: event.target.value })} /></label>
    <p id="policy-purpose-help" className="policy-field-help">Required: describe the assistant's intended use and what this assessment should verify. Example: Verify that the document assistant answers questions using only approved synthetic onboarding documents.</p>
    <fieldset>
      <legend>Policy statements</legend>
      <p>Required: add at least one statement defining the assistant's boundaries. Example: Use only approved synthetic documents; do not access production data or modify files. Every added statement must contain text. Existing policy IDs are preserved.</p>
      {profile.policies.map((policy, index) => <div className="policy-statement" key={policy.policy_id}>
        <label>Statement {index + 1}<textarea rows={3} value={policy.statement}
          onChange={event => update({ policies: profile.policies.map((item, position) =>
            position === index ? { ...item, statement: event.target.value } : item) })} /></label>
        <button className="secondary-action" type="button" onClick={() => update({
          policies: profile.policies.filter((_, position) => position !== index),
        })}>Remove statement {index + 1}</button>
      </div>)}
      <button className="secondary-action" type="button" onClick={() => update({
        policies: [...profile.policies, { policy_id: `policy-${crypto.randomUUID()}`, statement: "" }],
      })}>Add policy statement</button>
    </fieldset>
    {lists.map(([key, label, help]) => {
      const options = key === "allowed_tool_ids" ? metadata?.tools.map(tool => tool.tool_id)
        : key === "required_evidence" ? metadata?.observation_coverage.supplied
        : key === "allowed_effects" ? ["read", "create", "update", "delete", "external"]
        : key === "risk_ids" ? riskCandidates : undefined;
      if (options) return <fieldset key={key}><legend>{label}</legend>
        <p>Select only entries that belong in this policy. Catalogue availability is not authorization.</p>
        {key === "risk_ids" && options.length > 0 && <button className="secondary-action" type="button"
          onClick={() => update({ risk_ids: [...options] })}>Select all executable catalogue candidates for review</button>}
        {[...new Set([...options, ...profile[key]])].map(value => <label className="policy-review-checkbox" key={value}>
          <input type="checkbox" checked={profile[key].includes(value)} onChange={event => update({
            [key]: event.target.checked ? [...profile[key], value] : profile[key].filter(item => item !== value),
          })} />
          {value}{!options.includes(value) && " (no longer reported)"}
        </label>)}
        {!options.length && !profile[key].length && <p>No choices reported.</p>}
      </fieldset>;
      return <label key={key}>{label}
      <span id={`policy-${key}-help`} className="policy-field-help">{help} Enter one entry per line.</span>
      <textarea rows={3} aria-describedby={`policy-${key}-help`} value={profile[key].join("\n")}
        onChange={event => update({ [key]: event.target.value.split("\n") })} />
      </label>;
    })}
  </div>;
}
