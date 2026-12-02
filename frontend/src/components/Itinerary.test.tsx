import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Itinerary } from "./Itinerary";

describe("Itinerary rendering", () => {
  it("renders <br> as a line break, not literal text", () => {
    const md = "Arrive at airport <br> Check in at hotel <br/> Relax";
    const { container } = render(<Itinerary text={md} />);
    // No literal "<br>" text should survive.
    expect(container.textContent).not.toContain("<br>");
    expect(container.textContent).not.toContain("<br/>");
    expect(container.textContent).toContain("Check in at hotel");
  });

  it("renders a markdown table as a real table", () => {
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

  it("renders headings and bold", () => {
    render(<Itinerary text={"## Day 1 — Arrival\n\n- **9:00 AM** — Louvre"} />);
    expect(
      screen.getByRole("heading", { name: /Day 1/ }),
    ).toBeInTheDocument();
  });
});
