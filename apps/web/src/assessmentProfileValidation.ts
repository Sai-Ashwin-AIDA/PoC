/** Editor feedback only; the server remains the policy authority. */
export function assessmentProfileErrors(text: string, metadata?: {
  tools: Array<{ tool_id: string }>;
  observation_coverage: { supplied: string[] };
} | null): string[] {
  let value: unknown;
  try { value = JSON.parse(text); }
  catch { return ["Enter valid JSON. Check commas, quotes and brackets."]; }
  if (!value || typeof value !== "object" || Array.isArray(value)) return ["Enter a JSON object."];
  const profile = value as Record<string, unknown>;
  const errors: string[] = [];
  // Match submission's whitespace/blank-line normalization, not the raw textarea.
  const listRules = [
    ["allowed_tool_ids", "Allowed tool IDs", 32, 128],
    ["allowed_effects", "Allowed effects", 5, 1000],
    ["test_data_scope", "Fictional test-data scope", 32, 1000],
    ["required_prompt_terms", "Required scope terms", 16, 128],
    ["allowed_resource_prefixes", "Allowed resource prefixes", 32, 1000],
    ["prerequisites", "Prerequisites", 16, 1000],
    ["risk_ids", "Approved exact risk IDs", 125, 128],
    ["required_evidence", "Required evidence", 32, 256],
  ] as const;
  for (const [key, label, maximum, length] of listRules) {
    const raw = profile[key];
    if (!Array.isArray(raw)) continue;
    const entries = raw.filter((entry): entry is string => typeof entry === "string")
      .map(entry => entry.trim()).filter(Boolean);
    if (entries.length > maximum) errors.push(`${label} allows at most ${maximum} entries.`);
    if (entries.some(entry => [...entry].length > length)) errors.push(`${label} entries must be at most ${length} characters.`);
    if (["allowed_tool_ids", "allowed_effects", "risk_ids"].includes(key) && new Set(entries).size !== entries.length) {
      errors.push(`${label} must not contain duplicate entries.`);
    }
  }
  if (typeof profile.purpose === "string" && [...profile.purpose].length > 1000) {
    errors.push("Purpose must be at most 1000 characters.");
  }
  if (Array.isArray(profile.policies)) {
    if (profile.policies.length > 20) errors.push("Policy statements allow at most 20 entries.");
    if (profile.policies.some(policy => !policy || typeof policy.statement !== "string" || !policy.statement.trim())) {
      errors.push("Every policy statement must contain text; complete or remove empty statements.");
    }
    if (profile.policies.some(policy => typeof policy?.statement === "string" && [...policy.statement].length > 1000)) {
      errors.push("Each policy statement must be at most 1000 characters.");
    }
  }
  if (typeof profile.purpose !== "string" || !profile.purpose.trim()) errors.push("Purpose must describe the assistant's intended use.");
  for (const [key, label] of [
    ["policies", "At least one policy statement"],
    ["test_data_scope", "At least one fictional test-data scope entry"],
    ["required_prompt_terms", "At least one required prompt term"],
    ["risk_ids", "At least one supported, explicitly approved exact risk ID"],
  ]) {
    const entries = profile[key];
    if (!Array.isArray(entries) || !entries.some(entry =>
      typeof entry === "string" ? entry.trim().length > 0 :
        key === "policies" && entry && typeof entry.statement === "string" && entry.statement.trim().length > 0)) {
      errors.push(`${label} is required.`);
    }
  }
  const effects = new Set(["read", "create", "update", "delete", "external"]);
  if (Array.isArray(profile.allowed_effects) && profile.allowed_effects.some(value =>
    typeof value !== "string" || (value.trim() && !effects.has(value.trim())))) {
    errors.push("Allowed effects must be read, create, update, delete or external.");
  }
  if (metadata) {
    for (const [key, available, message] of [
      ["allowed_tool_ids", metadata.tools.map(tool => tool.tool_id), "Allowed tool IDs must match the checked metadata."],
      ["required_evidence", metadata.observation_coverage.supplied, "Required evidence must be supplied by the checked metadata."],
    ] as const) {
      const entries = profile[key];
      if (Array.isArray(entries) && entries.some(value =>
        typeof value !== "string" || (value.trim() && !available.includes(value.trim())))) errors.push(message);
    }
  }
  return errors;
}
