import { describe, it, expect } from "vitest";
import { composeGoal, type TripForm } from "./SeedForm";

const base: TripForm = {
  destination: "Paris",
  startDate: "2026-10-10",
  endDate: "2026-10-15",
  budget: "$2500",
  travelers: "1",
  pace: "relaxed",
  interests: "museums, cafes",
  notes: "",
};

describe("composeGoal", () => {
  it("builds a natural-language goal from the full form", () => {
    const goal = composeGoal(base);
    expect(goal).toContain("Plan a trip to Paris");
    expect(goal).toContain("from 2026-10-10 to 2026-10-15");
    expect(goal).toContain("1 traveler(s)");
    expect(goal).toContain("budget of $2500");
    expect(goal).toContain("relaxed pace");
    expect(goal).toContain("museums, cafes");
  });

  it("appends notes when present", () => {
    const goal = composeGoal({ ...base, notes: "travelling with kids" });
    expect(goal).toContain("Additional notes: travelling with kids");
  });

  it("handles a mostly-empty form", () => {
    const goal = composeGoal({
      destination: "Rome",
      startDate: "",
      endDate: "",
      budget: "",
      travelers: "",
      pace: "",
      interests: "",
      notes: "",
    });
    expect(goal).toContain("Plan a trip to Rome");
  });
});
