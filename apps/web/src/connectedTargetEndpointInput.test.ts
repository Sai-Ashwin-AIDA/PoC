import { describe, expect, it } from "vitest";
import { ENDPOINT_INPUT_ERROR, prepareEndpointInput } from "./connectedTargetEndpointInput";

describe("UI-only endpoint clipboard normalization", () => {
  it.each([" ", "\r\n", "\u00a0", "\t", " \r\n\u00a0"])("trims only boundary whitespace %j", padding => {
    expect(prepareEndpointInput(`${padding}https://AGENT.example.invalid:443/Case/Path/${padding}`))
      .toBe("https://AGENT.example.invalid:443/Case/Path/");
  });
  it.each(["https://agent.ex ample.invalid", "https://agent.example.invalid/a\nb",
    "https://agent.example.invalid/a\rb", "https://agent.example.invalid/a\tb",
    "https://agent.example.invalid/a\u00a0b", "https://agent.example.invalid/\0",
    "https://agent.example.invalid/\u200b", "", "not-a-url", "ftp://agent.example.invalid",
    "http:agent.example.invalid", "https:///agent.example.invalid", `https://host/${"x".repeat(2048)}`])("rejects invalid input without reflecting it", value => {
    expect(() => prepareEndpointInput(value)).toThrow(ENDPOINT_INPUT_ERROR);
  });
});
