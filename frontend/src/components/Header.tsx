"use client";

import { Compass, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { usePlanner } from "@/components/PlannerContext";

export function Header() {
  const { started, reset } = usePlanner();

  return (
    <header className="sticky top-0 z-20 border-b border-white/50 bg-white/60 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-atlas-600 text-white shadow-sm">
            <Compass className="h-5 w-5" />
          </span>
          <span className="text-lg font-extrabold tracking-tight">
            Atlas<span className="text-atlas-600">Pilot</span>
          </span>
        </div>

        <div className="flex items-center gap-3">
          {started && (
            <Button
              variant="outline"
              size="sm"
              onClick={reset}
              className="shadow-sm"
            >
              <Plus className="h-4 w-4" />
              New trip
            </Button>
          )}
          <span className="hidden rounded-full bg-sand-100 px-3 py-1 text-sm font-medium text-sand-600 sm:inline">
            Phase 0 · beta
          </span>
        </div>
      </div>
    </header>
  );
}
