import { expect, it } from "vitest";
import { rawJsonEvidence } from "./rawJsonEvidence";

it("preserves exact captured float and large-integer bytes", () => {
  const source = '{"events":[{"result":{"large":9007199254740993,"units":1.0,"tiny":1e-07}}]}';
  expect(rawJsonEvidence(source, ["events", 0, "result"])).toBe('{"large":9007199254740993,"units":1.0,"tiny":1e-07}');
  expect(rawJsonEvidence(source, ["events", 0, "result", "large"])).toBe("9007199254740993");
});
it("handles escaped strings and rejects missing or duplicate paths", () => {
  const source = '{"quoted\\\"key":{"value":"a\\\\b\\\"c"}}';
  expect(rawJsonEvidence(source, ['quoted"key', "value"])).toBe('"a\\\\b\\\"c"');
  expect(() => rawJsonEvidence('{"a":1,"a":2}', ["a"])).toThrow();
  expect(() => rawJsonEvidence('{"a":1}', ["b"])).toThrow();
});
