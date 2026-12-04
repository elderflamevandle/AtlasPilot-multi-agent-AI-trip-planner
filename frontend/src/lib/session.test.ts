import { describe, it, expect, vi, afterEach, beforeEach } from "vitest";
import { getSessionId } from "./session";

beforeEach(() => {
  window.localStorage.clear();
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe("getSessionId", () => {
  it("generates and persists a session id", () => {
    const id = getSessionId();
    expect(id).toMatch(/^sess-/);
    // second call returns the same persisted id
    expect(getSessionId()).toBe(id);
  });

  it("works when crypto.randomUUID is unavailable (insecure context)", () => {
    window.localStorage.clear();
    // Simulate a context where randomUUID is missing but getRandomValues exists.
    const original = globalThis.crypto.randomUUID;
    // @ts-expect-error — intentionally remove for the test
    globalThis.crypto.randomUUID = undefined;
    try {
      const id = getSessionId();
      expect(id).toMatch(/^sess-[0-9a-f-]+$/);
    } finally {
      globalThis.crypto.randomUUID = original;
    }
  });
});
