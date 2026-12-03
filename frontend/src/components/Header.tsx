"use client";

import { Compass, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { usePlanner } from "@/components/PlannerContext";

export function Header() {
  const { started, reset } = usePlanner();

  return (
    <header className="sticky top-0 z-20 border-b border-brass-500/40 bg-parchment-100/80 backdrop-blur-sm">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2.5">
          <span className="flex h-10 w-10 items-center justify-center rounded-full border-2 border-brass-600 bg-gradient-to-b from-brass-400 to-brass-600 text-parchment-50 shadow-[0_2px_8px_rgba(61,43,27,0.4)]">
            <Compass className="h-5 w-5 animate-spin-slow" />
          </span>
          <span className="font-display text-xl font-extrabold tracking-wide text-sepia-800">
            Atlas<span className="text-brass-600">Pilot</span>
          </span>
        </div>

        <div className="flex items-center gap-3">
          {started && (
            <Button variant="outline" size="sm" onClick={reset}>
              <Plus className="h-4 w-4" />
              New voyage
            </Button>
          )}
          <span className="hidden rounded-full border border-brass-500/40 bg-parchment-200/70 px-3 py-1 text-sm font-medium tracking-wide text-sepia-700 sm:inline">
            est. MMXXVI
          </span>
        </div>
      </div>
    </header>
  );
}
