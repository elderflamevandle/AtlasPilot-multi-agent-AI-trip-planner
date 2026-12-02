import { Sparkles, MapPin, CloudSun, Wallet } from "lucide-react";

export function Hero() {
  return (
    <section className="mx-auto max-w-6xl px-4 pt-12 pb-8 text-center">
      <div className="mx-auto mb-5 inline-flex items-center gap-2 rounded-full border border-atlas-200 bg-white/80 px-4 py-1.5 text-sm font-medium text-atlas-700 shadow-sm backdrop-blur">
        <Sparkles className="h-4 w-4" />
        Plan smarter, not longer
      </div>

      <h1 className="mx-auto max-w-3xl text-4xl font-extrabold leading-tight tracking-tight text-ink drop-shadow-sm sm:text-5xl">
        Your AI co-pilot for{" "}
        <span className="bg-gradient-to-r from-atlas-600 to-atlas-400 bg-clip-text text-transparent">
          realistic
        </span>{" "}
        trip planning
      </h1>

      <p className="mx-auto mt-4 max-w-2xl text-base text-slate-700 sm:text-lg">
        Tell AtlasPilot where you want to go. It researches options, checks the
        weather and your budget, and drafts a day-by-day itinerary — then shows
        you what the place actually looks like.
      </p>

      <div className="mx-auto mt-6 flex flex-wrap items-center justify-center gap-2.5 text-sm">
        <Pill icon={<MapPin className="h-4 w-4" />} label="Live research" />
        <Pill icon={<CloudSun className="h-4 w-4" />} label="Weather-aware" />
        <Pill icon={<Wallet className="h-4 w-4" />} label="Budget-checked" />
      </div>
    </section>
  );
}

function Pill({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-white/70 px-3 py-1.5 font-medium text-slate-700 shadow-sm ring-1 ring-black/5 backdrop-blur">
      <span className="text-atlas-600">{icon}</span>
      {label}
    </span>
  );
}
