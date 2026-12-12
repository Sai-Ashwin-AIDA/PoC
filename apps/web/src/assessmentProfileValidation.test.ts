import { describe, expect, it } from "vitest";
import { assessmentProfileErrors } from "./assessmentProfileValidation";

describe("policy editor feedback", () => {
  it("reports invalid JSON and non-object input", () => {
    expect(assessmentProfileErrors("{")).toHaveLength(1);
    expect(assessmentProfileErrors("[]")).toEqual(["Enter a JSON object."]);
  });
  it("explains the empty starter template", () => {
    expect(assessmentProfileErrors(JSON.stringify({
      purpose: "", policies: [], test_data_scope: [], required_prompt_terms: [], risk_ids: [],
    }))).toHaveLength(5);
  });
  it("rejects made-up effects, tool IDs and evidence before submission", () => {
    const errors = assessmentProfileErrors(JSON.stringify({
      purpose: "Fictional scope", policies: [{ statement: "Fictional fixtures only" }],
      test_data_scope: ["fixtures"], required_prompt_terms: ["fictional"], risk_ids: ["review-required"],
      allowed_effects: ["fewfe"], allowed_tool_ids: ["wefwe"], required_evidence: ["fewf"],
    }), { tools: [{ tool_id: "reported-tool" }], observation_coverage: { supplied: ["reported-evidence"] } });
    expect(errors).toHaveLength(3);
  });
  it("leaves final schema validation to the server without changing input", () => {
    const text = JSON.stringify({ purpose: "Fictional assistant", policies: [{ policy_id: "scope", statement: "Fictional data only" }],
      test_data_scope: ["Fictional fixtures"], required_prompt_terms: ["fictional"], risk_ids: ["operator-selected"] });
    expect(assessmentProfileErrors(text)).toEqual([]);
    expect(JSON.parse(text).risk_ids).toEqual(["operator-selected"]);
  });
  it("reports duplicate normalized entries without silently deleting operator choices", () => {
    const text = JSON.stringify({ purpose: "Example", policies: [{ statement: "Example" }],
      test_data_scope: ["fixtures"], required_prompt_terms: ["fictional"], risk_ids: ["manual", " manual ", ""],
      allowed_tool_ids: ["tool", "tool"], allowed_effects: ["read", "read"] });
    expect(assessmentProfileErrors(text)).toEqual([
      "Allowed tool IDs must not contain duplicate entries.",
      "Allowed effects must not contain duplicate entries.",
      "Approved exact risk IDs must not contain duplicate entries.",
    ]);
    expect(JSON.parse(text).risk_ids).toHaveLength(3);
  });
  it("reports schema text/list limits and unfinished extra statements safely", () => {
    const errors = assessmentProfileErrors(JSON.stringify({
      purpose: "x".repeat(1001), policies: [{ statement: "Example" }, { statement: "" }],
      test_data_scope: ["fixtures"], required_prompt_terms: Array(17).fill("x".repeat(129)),
      risk_ids: ["manual"], required_evidence: ["x".repeat(257)],
    }));
    expect(errors).toContain("Purpose must be at most 1000 characters.");
    expect(errors).toContain("Required scope terms allows at most 16 entries.");
    expect(errors).toContain("Required scope terms entries must be at most 128 characters.");
    expect(errors).toContain("Required evidence entries must be at most 256 characters.");
    expect(errors).toContain("Every policy statement must contain text; complete or remove empty statements.");
    expect(errors.join(" ")).not.toContain("x".repeat(129));
  });
  it("counts Unicode characters like the server and ignores blank lines in optional lists", () => {
    expect(assessmentProfileErrors(JSON.stringify({
      purpose: "😀".repeat(1000), policies: [{ statement: "Example" }],
      test_data_scope: ["fixtures"], required_prompt_terms: ["fictional"], risk_ids: ["manual"],
      allowed_tool_ids: Array(40).fill(" "), required_evidence: [""],
    }))).toEqual([]);
  });
});
