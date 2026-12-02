import { describe, it, expect, vi, afterEach } from "vitest";
import { streamPlan, type PlanEvent } from "./api";

/** Build a ReadableStream that emits the given SSE text in chunks. */
function sseStream(frames: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  let i = 0;
  return new ReadableStream({
    pull(controller) {
      if (i < frames.length) {
        controller.enqueue(encoder.encode(frames[i]));
        i++;
      } else {
        controller.close();
      }
    },
  });
}

afterEach(() => vi.restoreAllMocks());

describe("streamPlan", () => {
  it("parses progress and result frames", async () => {
    const frames = [
      'data: {"type":"progress","node":"startup","label":"Understanding…"}\n\n',
      'data: {"type":"progress","node":"draft","label":"Drafting…"}\n\n',
      'data: {"type":"result","text":"Day 1","perception":{"destination":"Paris"},"reflexion_score":5,"thread_id":"web-1"}\n\n',
    ];
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(sseStream(frames), { status: 200 })),
    );

    const events: PlanEvent[] = [];
    await streamPlan({ goal: "trip to Paris" }, (e) => events.push(e));

    expect(events).toHaveLength(3);
    expect(events[0]).toMatchObject({ type: "progress", node: "startup" });
    const last = events[2];
    expect(last.type).toBe("result");
    if (last.type === "result") {
      expect(last.text).toBe("Day 1");
      expect(last.perception?.destination).toBe("Paris");
      expect(last.thread_id).toBe("web-1");
    }
  });

  it("handles a frame split across chunks", async () => {
    const frames = [
      'data: {"type":"progress",',
      '"node":"planner","label":"Planning…"}\n\n',
    ];
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(sseStream(frames), { status: 200 })),
    );

    const events: PlanEvent[] = [];
    await streamPlan({ goal: "x" }, (e) => events.push(e));
    expect(events).toHaveLength(1);
    expect(events[0]).toMatchObject({ node: "planner" });
  });

  it("throws on non-ok response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("boom", { status: 500 })),
    );
    await expect(streamPlan({ goal: "x" }, () => {})).rejects.toThrow();
  });
});
