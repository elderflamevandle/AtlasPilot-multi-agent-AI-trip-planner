import { Compass, MapPin, CloudSun, Wallet } from "lucide-react";

export function Hero() {
  return (
    <section className="mx-auto max-w-6xl px-4 pt-12 pb-8 text-center">
      <div className="mx-auto mb-5 inline-flex items-center gap-2 rounded-full border border-brass-500/50 bg-parchment-100/80 px-4 py-1.5 text-sm font-medium tracking-wide text-brass-700 shadow-sm backdrop-blur">
        <Compass className="h-4 w-4" />
        Chart your course
      </div>

      <h1 className="mx-auto max-w-3xl font-display text-4xl font-extrabold leading-tight tracking-wide text-sepia-900 drop-shadow-[0_1px_0_rgba(245,236,214,0.6)] sm:text-6xl">
        Your AI cartographer for{" "}
        <span className="bg-gradient-to-r from-brass-700 via-brass-500 to-brass-700 bg-clip-text text-transparent">
          realistic
        </span>{" "}
        trip planning
      </h1>

      <p className="mx-auto mt-4 max-w-2xl text-base text-sepia-700 sm:text-lg">
        Tell AtlasPilot where you wish to voyage. It researches options, reads the
        skies and your budget, and charts a day-by-day itinerary — then shows you
        what each place truly looks like.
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
    <span className="inline-flex items-center gap-1.5 rounded-full border border-brass-500/30 bg-parchment-100/70 px-3 py-1.5 font-medium tracking-wide text-sepia-700 shadow-sm backdrop-blur">
      <span className="text-brass-600">{icon}</span>
      {label}
    </span>
  );
}
