import { describe, it, expect } from "vitest";
import { splitIntoDays, extractPlaces } from "./itinerary";

describe("splitIntoDays", () => {
  it("splits on Day headings and keeps a preamble", () => {
    const md = [
      "## Overview",
      "A 2-day trip.",
      "## Day 1 — Arrival",
      "- Visit the **Louvre**",
      "## Day 2 — Departure",
      "- See **Notre Dame**",
    ].join("\n\n");

    const segs = splitIntoDays(md);
    // preamble + 2 days
    expect(segs.map((s) => s.day)).toEqual([null, 1, 2]);
    expect(segs[1].places).toContain("Louvre");
    expect(segs[2].places).toContain("Notre Dame");
  });

  it("handles itineraries with no day headings", () => {
    const segs = splitIntoDays("Just some text about **Rome**.");
    expect(segs).toHaveLength(1);
    expect(segs[0].day).toBeNull();
  });
});

describe("extractPlaces", () => {
  it("picks bolded proper-noun place names", () => {
    const md = "- **9:00 AM** — Visit the **Eiffel Tower** ($20)";
    const places = extractPlaces(md);
    expect(places).toContain("Eiffel Tower");
    // times/labels are filtered out
    expect(places).not.toContain("9:00 AM");
  });

  it("filters out stop-words and money", () => {
    const md = "**Lunch** at a cafe, **Budget** check, **$500** total";
    expect(extractPlaces(md)).toEqual([]);
  });

  it("de-duplicates and respects the limit", () => {
    const md =
      "**Louvre** then **Louvre** then **Orsay** then **Rodin** then **Pompidou**";
    const places = extractPlaces(md, 3);
    expect(places).toEqual(["Louvre", "Orsay", "Rodin"]);
  });
});
