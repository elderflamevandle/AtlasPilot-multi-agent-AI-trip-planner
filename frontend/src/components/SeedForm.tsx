"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Plane } from "lucide-react";

export interface TripForm {
  destination: string;
  startDate: string;
  endDate: string;
  budget: string;
  travelers: string;
  pace: string;
  interests: string;
  notes: string;
}

const EMPTY: TripForm = {
  destination: "",
  startDate: "",
  endDate: "",
  budget: "",
  travelers: "1",
  pace: "balanced",
  interests: "",
  notes: "",
};

/** Compose the structured form into a natural-language goal for the agent. */
export function composeGoal(f: TripForm): string {
  const parts: string[] = [];
  parts.push(`Plan a trip to ${f.destination || "a destination of your choice"}`);
  if (f.startDate && f.endDate) parts.push(`from ${f.startDate} to ${f.endDate}`);
  else if (f.startDate) parts.push(`starting ${f.startDate}`);
  if (f.travelers) parts.push(`for ${f.travelers} traveler(s)`);
  if (f.budget) parts.push(`with a budget of ${f.budget}`);
  if (f.pace) parts.push(`at a ${f.pace} pace`);
  if (f.interests) parts.push(`focused on ${f.interests}`);
  let goal = parts.join(" ") + ".";
  if (f.notes.trim()) goal += ` Additional notes: ${f.notes.trim()}`;
  return goal;
}

export function SeedForm({
  onSubmit,
  disabled,
}: {
  onSubmit: (form: TripForm, goal: string) => void;
  disabled?: boolean;
}) {
  const [form, setForm] = useState<TripForm>(EMPTY);
  const set = (k: keyof TripForm) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const canSubmit = form.destination.trim().length > 0 && !disabled;

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (canSubmit) onSubmit(form, composeGoal(form));
      }}
      className="space-y-4"
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <Label htmlFor="destination">Destination *</Label>
          <Input
            id="destination"
            placeholder="Kyoto, Japan"
            value={form.destination}
            onChange={set("destination")}
            required
          />
        </div>
        <div>
          <Label htmlFor="startDate">Start date</Label>
          <Input id="startDate" type="date" value={form.startDate} onChange={set("startDate")} />
        </div>
        <div>
          <Label htmlFor="endDate">End date</Label>
          <Input id="endDate" type="date" value={form.endDate} onChange={set("endDate")} />
        </div>
        <div>
          <Label htmlFor="budget">Budget</Label>
          <Input id="budget" placeholder="$2500" value={form.budget} onChange={set("budget")} />
        </div>
        <div>
          <Label htmlFor="travelers">Travellers</Label>
          <Input id="travelers" type="number" min={1} value={form.travelers} onChange={set("travelers")} />
        </div>
        <div>
          <Label htmlFor="pace">Pace</Label>
          <select
            id="pace"
            value={form.pace}
            onChange={set("pace")}
            className="h-11 w-full rounded-xl border border-brass-500/40 bg-parchment-50/80 px-3.5 text-sm text-sepia-900 focus-visible:outline-none focus-visible:border-brass-500 focus-visible:ring-2 focus-visible:ring-brass-400/50"
          >
            <option value="relaxed">Relaxed</option>
            <option value="balanced">Balanced</option>
            <option value="packed">Packed</option>
          </select>
        </div>
        <div>
          <Label htmlFor="interests">Interests</Label>
          <Input
            id="interests"
            placeholder="museums, cafes, architecture"
            value={form.interests}
            onChange={set("interests")}
          />
        </div>
        <div className="sm:col-span-2">
          <Label htmlFor="notes">Anything else?</Label>
          <Textarea
            id="notes"
            rows={2}
            placeholder="Travelling with kids, prefer vegetarian food, want a day trip…"
            value={form.notes}
            onChange={set("notes")}
          />
        </div>
      </div>

      <Button type="submit" size="lg" className="w-full" disabled={!canSubmit}>
        <Plane className="h-5 w-5" />
        Plan my trip
      </Button>
    </form>
  );
}
