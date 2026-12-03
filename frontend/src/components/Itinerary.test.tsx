import { describe, it, expect, vi, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { Itinerary } from "./Itinerary";
import * as api from "@/lib/api";

// PlaceGallery fetches per-place images; stub it so these stay unit tests.
afterEach(() => vi.restoreAllMocks());

describe("Itinerary rendering", () => {
  it("renders <br> as a line break, not literal text", () => {
    vi.spyOn(api, "fetchPlaceImage").mockResolvedValue(null);
    const md = "Arrive at airport <br> Check in at hotel <br/> Relax";
    const { container } = render(<Itinerary text={md} />);
    expect(container.textContent).not.toContain("<br>");
    expect(container.textContent).toContain("Check in at hotel");
  });

  it("renders a markdown table as a real table", () => {
    vi.spyOn(api, "fetchPlaceImage").mockResolvedValue(null);
    const md = [
      "| Day | Activity |",
      "|-----|----------|",
      "| 1 | Louvre |",
      "| 2 | Versailles |",
    ].join("\n");
    render(<Itinerary text={md} />);
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByText("Versailles")).toBeInTheDocument();
  });

  it("renders day headings", () => {
    vi.spyOn(api, "fetchPlaceImage").mockResolvedValue(null);
    render(
      <Itinerary text={"## Day 1 — Arrival\n\n- **9:00 AM** — Louvre"} />,
    );
    expect(screen.getByRole("heading", { name: /Day 1/ })).toBeInTheDocument();
  });
});
