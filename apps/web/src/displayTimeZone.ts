import { useSyncExternalStore } from "react";

export const TIME_ZONE_KEY = "secmate.profile.timezone";
export const TIME_ZONE_CHANGED = "secmate:display-time-zone";

export function validTimeZone(zone: string): boolean {
  try { new Intl.DateTimeFormat(undefined, { timeZone: zone }); return true; }
  catch { return false; }
}

export function readDisplayTimeZone(): { zone: string; warning: string } {
  const fallback = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  try {
    const stored = window.localStorage.getItem(TIME_ZONE_KEY);
    if (!stored) return { zone: fallback, warning: "" };
    return validTimeZone(stored) ? { zone: stored, warning: "" }
      : { zone: fallback, warning: "Saved time zone is invalid; using the browser time zone." };
  } catch {
    return { zone: fallback, warning: "Time-zone storage is unavailable; using the browser time zone." };
  }
}

export function saveDisplayTimeZone(zone: string): string {
  if (!validTimeZone(zone)) return "Choose a valid time zone.";
  try { window.localStorage.setItem(TIME_ZONE_KEY, zone); }
  catch { return "Time zone could not be saved because browser storage is unavailable."; }
  window.dispatchEvent(new Event(TIME_ZONE_CHANGED));
  return "";
}

function subscribe(listener: () => void) {
  const storage = (event: StorageEvent) => { if (event.key === TIME_ZONE_KEY || event.key === null) listener(); };
  window.addEventListener(TIME_ZONE_CHANGED, listener);
  window.addEventListener("storage", storage);
  return () => {
    window.removeEventListener(TIME_ZONE_CHANGED, listener);
    window.removeEventListener("storage", storage);
  };
}

export function useDisplayTimeZone() {
  return useSyncExternalStore(subscribe, () => readDisplayTimeZone().zone, () => "UTC");
}

// Display only: original evidence instants and export/bucket semantics are unchanged.
export function formatDisplayTimestamp(value: string | number | null | undefined, fallback = "Date not recorded") {
  if (value == null || value === "") return fallback;
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return fallback;
  return new Intl.DateTimeFormat(undefined, {
    timeZone: readDisplayTimeZone().zone, year: "numeric", month: "short", day: "numeric",
    hour: "numeric", minute: "2-digit", timeZoneName: "short",
  }).format(date);
}
