import type { ClipboardEvent } from "react";

export const ENDPOINT_INPUT_ERROR = "Endpoint URL: enter an HTTP(S) adapter base URL without internal whitespace or control characters (maximum 2,048 characters).";

export function prepareEndpointInput(value: string): string {
  const trimmed = value.trim();
  if (!trimmed || trimmed.length > 2048 || /[^\x21-\x7e]/.test(trimmed) || !/^https?:\/\/[^/\\]/i.test(trimmed)) {
    throw new Error(ENDPOINT_INPUT_ERROR);
  }
  try {
    const parsed = new URL(trimmed);
    if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) throw new Error();
  } catch {
    throw new Error(ENDPOINT_INPUT_ERROR);
  }
  // Do not return URL.href: only boundary whitespace may change in the UI.
  // Server canonicalization, destination approval and strict validation remain authoritative.
  return trimmed;
}

export function pastedEndpointInput(event: ClipboardEvent<HTMLInputElement>): string {
  // Inspect clipboard text before type=url can silently remove internal CR/LF.
  event.preventDefault();
  const input = event.currentTarget;
  const start = input.selectionStart ?? 0;
  const end = input.selectionEnd ?? input.value.length;
  return prepareEndpointInput(input.value.slice(0, start) + event.clipboardData.getData("text") + input.value.slice(end));
}
