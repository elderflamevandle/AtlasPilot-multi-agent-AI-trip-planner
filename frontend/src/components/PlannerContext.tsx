"use client";

import { createContext, useContext, useState, type ReactNode } from "react";

interface PlannerContextValue {
  /** Monotonic key: bumping it remounts the Planner, clearing all its state. */
  resetKey: number;
  /** True once the user has started a plan (controls the "New trip" button). */
  started: boolean;
  setStarted: (v: boolean) => void;
  reset: () => void;
}

const PlannerContext = createContext<PlannerContextValue | null>(null);

export function PlannerProvider({ children }: { children: ReactNode }) {
  const [resetKey, setResetKey] = useState(0);
  const [started, setStarted] = useState(false);

  const reset = () => {
    setResetKey((k) => k + 1);
    setStarted(false);
  };

  return (
    <PlannerContext.Provider value={{ resetKey, started, setStarted, reset }}>
      {children}
    </PlannerContext.Provider>
  );
}

export function usePlanner(): PlannerContextValue {
  const ctx = useContext(PlannerContext);
  if (!ctx) throw new Error("usePlanner must be used within PlannerProvider");
  return ctx;
}
