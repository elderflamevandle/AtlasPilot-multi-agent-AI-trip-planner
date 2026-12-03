/** Anonymous, browser-local session id used to scope saved trips. */

const KEY = "atlaspilot.session_id";

/**
 * Generate a UUID-ish string with graceful fallbacks.
 *
 * `crypto.randomUUID()` only exists in a secure context (HTTPS or localhost),
 * so it can be undefined when the app is served over plain http:// or an IP
 * address. We fall back to `crypto.getRandomValues` (broadly available), then
 * to `Math.random` as a last resort. The id only scopes anonymous sessions, so
 * it does not need cryptographic strength.
 */
function safeUUID(): string {
  const c = typeof crypto !== "undefined" ? crypto : undefined;

  if (c && typeof c.randomUUID === "function") {
    return c.randomUUID();
  }

  if (c && typeof c.getRandomValues === "function") {
    const bytes = new Uint8Array(16);
    c.getRandomValues(bytes);
    // RFC-4122 version/variant bits.
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    const hex = [...bytes].map((b) => b.toString(16).padStart(2, "0"));
    return (
      hex.slice(0, 4).join("") +
      "-" +
      hex.slice(4, 6).join("") +
      "-" +
      hex.slice(6, 8).join("") +
      "-" +
      hex.slice(8, 10).join("") +
      "-" +
      hex.slice(10, 16).join("")
    );
  }

  // Last-resort fallback (non-crypto).
  return `${Date.now().toString(16)}-${Math.random().toString(16).slice(2, 10)}`;
}

export function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = window.localStorage.getItem(KEY);
  if (!id) {
    id = `sess-${safeUUID()}`;
    window.localStorage.setItem(KEY, id);
  }
  return id;
}
