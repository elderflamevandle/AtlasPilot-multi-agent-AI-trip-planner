"use client";

import { Header } from "@/components/Header";
import { Hero } from "@/components/Hero";
import { Planner } from "@/components/Planner";
import { PlannerProvider, usePlanner } from "@/components/PlannerContext";

function PlannerWithReset() {
  const { resetKey, setStarted } = usePlanner();
  // Remount on reset to clear all Planner state; report when planning starts.
  return <Planner key={resetKey} onStartedChange={setStarted} />;
}

export default function Home() {
  return (
    <PlannerProvider>
      <main className="min-h-screen">
        <Header />
        <Hero />
        <PlannerWithReset />
        <footer className="mx-auto mt-4 max-w-6xl px-4 py-10 text-center">
          <span className="rounded-full bg-white/60 px-4 py-1.5 text-sm text-slate-600 shadow-sm ring-1 ring-black/5 backdrop-blur">
            AtlasPilot · an AI travel planning agent · Phase 0
          </span>
        </footer>
      </main>
    </PlannerProvider>
  );
}
