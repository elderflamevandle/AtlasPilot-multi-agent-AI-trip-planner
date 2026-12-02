/** Anonymous, browser-local session id used to scope saved trips. */

const KEY = "atlaspilot.session_id";

export function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = window.localStorage.getItem(KEY);
  if (!id) {
    id = `sess-${crypto.randomUUID()}`;
    window.localStorage.setItem(KEY, id);
  }
  return id;
}
