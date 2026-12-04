/**
 * Typed client for the AtlasPilot backend.
 *
 * The plan endpoint is a POST that streams Server-Sent Events, so we read the
 * response body as a stream and parse `data: {json}` frames ourselves (the
 * browser `EventSource` API only supports GET).
 */

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Perception {
  destination?: string | null;
  origin?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  budget?: string | null;
  travelers?: number | null;
  interests?: string[];
  travel_style?: string | null;
  pace?: string | null;
  [k: string]: unknown;
}

export type PlanEvent =
  | { type: "progress"; node: string; label: string }
  | {
      type: "result";
      text: string;
      perception: Perception | null;
      reflexion_score: number;
      thread_id: string;
    }
  | { type: "error"; message: string };

export interface PlanRequest {
  goal: string;
  thread_id?: string;
  session_id?: string;
  form_payload?: Record<string, unknown>;
}

export interface TravelImage {
  url: string;
  thumb: string;
  credit: string;
  source_link: string;
}

export interface Trip {
  id: string;
  session_id: string;
  thread_id: string;
  destination: string | null;
  form_payload: Record<string, unknown>;
  created_at: string | null;
}

/**
 * Parse an SSE byte stream into typed PlanEvents, invoking `onEvent` for each.
 * Returns when the stream ends.
 */
export async function streamPlan(
  req: PlanRequest,
  onEvent: (e: PlanEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const resp = await fetch(`${API_URL}/api/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
    signal,
  });

  if (!resp.ok || !resp.body) {
    const text = await resp.text().catch(() => "");
    throw new Error(`Plan request failed (${resp.status}): ${text}`);
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE frames are separated by a blank line.
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";
    for (const frame of frames) {
      const line = frame
        .split("\n")
        .find((l) => l.startsWith("data: "));
      if (!line) continue;
      try {
        onEvent(JSON.parse(line.slice("data: ".length)) as PlanEvent);
      } catch {
        // ignore malformed frame
      }
    }
  }
}

export async function fetchImages(
  destination: string,
  count = 6,
): Promise<TravelImage[]> {
  const url = new URL(`${API_URL}/api/images`);
  url.searchParams.set("destination", destination);
  url.searchParams.set("count", String(count));
  const resp = await fetch(url.toString());
  if (!resp.ok) return [];
  const data = await resp.json();
  return (data.images ?? []) as TravelImage[];
}

/**
 * Fetch a single best image for a specific place. We bias the query toward the
 * destination city so e.g. "Louvre" resolves within "Paris". Returns null if
 * nothing usable comes back.
 */
export async function fetchPlaceImage(
  place: string,
  destination?: string,
): Promise<TravelImage | null> {
  const query = destination ? `${place} ${destination}` : place;
  const images = await fetchImages(query, 1);
  return images[0] ?? null;
}

export async function saveTrip(
  trip: Omit<Trip, "id" | "created_at">,
): Promise<Trip | null> {
  const resp = await fetch(`${API_URL}/api/trips`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(trip),
  });
  if (!resp.ok) return null;
  return (await resp.json()) as Trip;
}

export async function listTrips(sessionId: string): Promise<Trip[]> {
  const url = new URL(`${API_URL}/api/trips`);
  url.searchParams.set("session_id", sessionId);
  const resp = await fetch(url.toString());
  if (!resp.ok) return [];
  const data = await resp.json();
  return (data.trips ?? []) as Trip[];
}
