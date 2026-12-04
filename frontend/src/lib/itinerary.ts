/**
 * Parse a day-by-day itinerary (LLM markdown) into day segments, and extract
 * the place names mentioned in each day so we can show photos of those places.
 *
 * The agent is prompted to write each day as a `## Day N — <title>` section,
 * so we split on those headings. Everything before the first day heading
 * (intro, overview) is kept as a "preamble" segment with no day number.
 */

export interface DaySegment {
  /** Day number if this segment is a day; null for the preamble/overview. */
  day: number | null;
  /** The segment's markdown (including its heading). */
  markdown: string;
  /** Place names extracted from this segment, de-duplicated, in order. */
  places: string[];
}

const DAY_HEADING = /^##\s*Day\s*(\d+)\b.*$/gim;

/** Split the itinerary markdown into ordered day segments. */
export function splitIntoDays(markdown: string): DaySegment[] {
  const md = (markdown ?? "").replace(/<br\s*\/?>/gi, "\n");
  const matches = [...md.matchAll(DAY_HEADING)];

  if (matches.length === 0) {
    // No day headings — treat the whole thing as one segment.
    return [{ day: null, markdown: md.trim(), places: extractPlaces(md) }];
  }

  const segments: DaySegment[] = [];

  // Preamble before the first day heading.
  const firstStart = matches[0].index ?? 0;
  const preamble = md.slice(0, firstStart).trim();
  if (preamble) {
    segments.push({ day: null, markdown: preamble, places: [] });
  }

  for (let i = 0; i < matches.length; i++) {
    const start = matches[i].index ?? 0;
    const end = i + 1 < matches.length ? (matches[i + 1].index ?? md.length) : md.length;
    const chunk = md.slice(start, end).trim();
    const dayNum = parseInt(matches[i][1], 10);
    segments.push({
      day: Number.isNaN(dayNum) ? null : dayNum,
      markdown: chunk,
      places: extractPlaces(chunk),
    });
  }

  return segments;
}

/**
 * Heuristically pull place names out of a chunk of itinerary markdown.
 *
 * The agent is told to bold place names (`**Louvre**`, `**Eiffel Tower**`), so
 * bolded multi-word Proper-Case phrases are our best signal. We filter out
 * times, money, and common non-place words.
 */
export function extractPlaces(markdown: string, limit = 4): string[] {
  const found: string[] = [];
  const seen = new Set<string>();

  // 1) Bolded phrases: **Something Proper Cased**
  const boldRe = /\*\*([^*]+)\*\*/g;
  let m: RegExpExecArray | null;
  while ((m = boldRe.exec(markdown)) !== null) {
    const candidate = cleanCandidate(m[1]);
    if (isLikelyPlace(candidate) && !seen.has(candidate.toLowerCase())) {
      seen.add(candidate.toLowerCase());
      found.push(candidate);
    }
  }

  return found.slice(0, limit);
}

function cleanCandidate(raw: string): string {
  return raw
    .replace(/\(.*?\)/g, "") // drop parentheticals
    .replace(/[–—-].*$/, "") // drop trailing "– description"
    .replace(/[*_`]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

// Words that signal the bold is a time/label/price, not a place.
const STOP = new Set([
  "am", "pm", "day", "morning", "afternoon", "evening", "night", "lunch",
  "dinner", "breakfast", "budget", "optional", "note", "tip", "tips", "cost",
  "total", "transport", "transportation", "accommodation", "hotel", "check-in",
  "check-out", "arrival", "departure", "overview", "schedule", "itinerary",
  "reservation", "reservations",
]);

function isLikelyPlace(s: string): boolean {
  if (!s || s.length < 3 || s.length > 48) return false;
  if (/\d/.test(s)) return false; // times, money, "Day 2"
  if (/[$€£₹:]/.test(s)) return false;
  const words = s.split(" ");
  const lower = s.toLowerCase();
  if (STOP.has(lower)) return false;
  // At least one word must start uppercase (a proper noun).
  if (!words.some((w) => /^[A-Z]/.test(w))) return false;
  // Avoid single tiny lowercase labels.
  if (words.length === 1 && s.length < 4) return false;
  return true;
}
