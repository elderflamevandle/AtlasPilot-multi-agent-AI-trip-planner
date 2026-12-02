"use client";

import { cn } from "@/lib/utils";
import { Check, Loader2 } from "lucide-react";

/**
 * Shows the agent's node-level progress. `steps` is the ordered list of labels
 * seen so far; the last one is "active" until the result arrives.
 */
export function ProgressTrail({
  steps,
  done,
}: {
  steps: string[];
  done: boolean;
}) {
  if (steps.length === 0) return null;
  return (
    <ul className="space-y-2">
      {steps.map((label, i) => {
        const isLast = i === steps.length - 1;
        const active = isLast && !done;
        return (
          <li key={`${label}-${i}`} className="flex items-center gap-3 text-sm">
            <span
              className={cn(
                "flex h-6 w-6 items-center justify-center rounded-full",
                active
                  ? "bg-atlas-100 text-atlas-700"
                  : "bg-atlas-600 text-white",
              )}
            >
              {active ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
            </span>
            <span className={cn(active ? "text-ink" : "text-slate-500")}>
              {label}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
