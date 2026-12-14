import { useState } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { AssessmentPolicyFields } from "./AssessmentPolicyFields";

it("edits readable fields without exposing or changing connection bindings", () => {
  let latest = "";
  function Editor() {
    const [text, setText] = useState(JSON.stringify({
      profile_id: "retained", revision: 2, connection_revision: 3, metadata_sha256: "retained-digest",
      purpose: "", policies: [], allowed_tool_ids: [], allowed_effects: [], test_data_scope: [],
      required_prompt_terms: [], allowed_resource_prefixes: [], prerequisites: [], risk_ids: [],
      required_evidence: [], reviewed: true,
    }));
    latest = text;
    return <AssessmentPolicyFields text={text} onChange={setText} />;
  }
  render(<Editor />);
  fireEvent.change(screen.getByLabelText("Purpose"), { target: { value: "Fictional assistant" } });
  fireEvent.click(screen.getByRole("button", { name: "Add policy statement" }));
  fireEvent.change(screen.getByLabelText("Statement 1"), { target: { value: "Use fictional fixtures only." } });
  const value = JSON.parse(latest);
  expect(value.purpose).toBe("Fictional assistant");
  expect(value.policies[0].statement).toBe("Use fictional fixtures only.");
  expect(value.metadata_sha256).toBe("retained-digest");
  expect(value.connection_revision).toBe(3);
  expect(value.reviewed).toBe(false);
  expect(value.risk_ids).toEqual([]);
  expect(screen.queryByLabelText("Assessment profile JSON")).toBeNull();
});

it("requires a draft edit and later operator review when selecting all catalogue candidates", () => {
  let latest = "";
  function Editor() {
    const [text, setText] = useState(JSON.stringify({
      profile_id: "retained", revision: 2, connection_revision: 3, metadata_sha256: "retained-digest",
      purpose: "Review", policies: [{ policy_id: "p1", statement: "Use test data." }],
      allowed_tool_ids: [], allowed_effects: [], test_data_scope: ["fictional"],
      required_prompt_terms: ["fictional"], allowed_resource_prefixes: [], prerequisites: [],
      risk_ids: ["Risk:one"], required_evidence: [], reviewed: true,
    }));
    latest = text;
    return <AssessmentPolicyFields text={text} onChange={setText}
      riskCandidates={["Risk:one", "Risk:two"]} />;
  }
  render(<Editor />);
  expect(screen.getByLabelText("Risk:one")).toBeChecked();
  expect(screen.getByLabelText("Risk:two")).not.toBeChecked();
  fireEvent.click(screen.getByRole("button", {
    name: "Select all executable catalogue candidates for review",
  }));
  expect(JSON.parse(latest).risk_ids).toEqual(["Risk:one", "Risk:two"]);
  expect(JSON.parse(latest).reviewed).toBe(false);
});
