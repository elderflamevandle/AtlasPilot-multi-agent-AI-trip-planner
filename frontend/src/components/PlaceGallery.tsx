"use client";

import { useEffect, useState } from "react";
import { fetchPlaceImage, type TravelImage } from "@/lib/api";
import { MapPin } from "lucide-react";

interface PlaceShot {
  place: string;
  image: TravelImage | null;
}

/**
 * Shows a gallery of photos for the specific places named in one day.
 * Each card is a 3D flip card: front = photo, back = place name + credit.
 * Larger cards (2-up on desktop) so the photos have real presence.
 */
export function PlaceGallery({
  places,
  destination,
}: {
  places: string[];
  destination?: string;
}) {
  const [shots, setShots] = useState<PlaceShot[] | null>(null);

  useEffect(() => {
    let cancelled = false;
    if (places.length === 0) {
      setShots([]);
      return;
    }
    Promise.all(
      places.map(async (place) => ({
        place,
        image: await fetchPlaceImage(place, destination),
      })),
    ).then((results) => {
      if (!cancelled) setShots(results.filter((r) => r.image));
    });
    return () => {
      cancelled = true;
    };
  }, [places, destination]);

  const gridClass = "grid grid-cols-1 gap-4 sm:grid-cols-2";

  if (shots === null) {
    return (
      <div className={`mt-5 ${gridClass}`}>
        {places.slice(0, 4).map((_, i) => (
          <div
            key={i}
            className="aspect-[16/10] animate-pulse rounded-xl border border-brass-500/30 bg-parchment-200"
          />
        ))}
      </div>
    );
  }

  if (shots.length === 0) return null;

  return (
    <div className="mt-5">
      <div className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.18em] text-sepia-600">
        <MapPin className="h-4 w-4 text-brass-600" />
        Sights this day
      </div>
      <div className={gridClass}>
        {shots.map(({ place, image }, i) => (
          <a
            key={`${place}-${i}`}
            href={image!.source_link}
            target="_blank"
            rel="noreferrer"
            className="flip-card block aspect-[16/10]"
            title={place}
          >
            <div className="flip-inner relative h-full w-full">
              {/* Front: photo (full-size url for a crisp, larger image) */}
              <div className="flip-face absolute inset-0 overflow-hidden rounded-xl border-2 border-brass-500/50 shadow-[0_8px_20px_rgba(61,43,27,0.4)]">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={image!.url || image!.thumb}
                  alt={place}
                  loading="lazy"
                  className="h-full w-full object-cover object-center sepia-[0.12]"
                />
                <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-sepia-900/85 to-transparent px-3 pb-2 pt-6 text-sm font-semibold text-parchment-50">
                  {place}
                </span>
              </div>
              {/* Back: name + credit */}
              <div className="flip-face flip-back absolute inset-0 flex flex-col items-center justify-center rounded-xl border-2 border-brass-500/60 bg-parchment-100 p-3 text-center">
                <span className="font-display text-base font-bold text-sepia-800">
                  {place}
                </span>
                <span className="mt-1.5 line-clamp-2 text-xs text-sepia-600">
                  {image!.credit}
                </span>
                <span className="mt-2 text-[10px] uppercase tracking-wider text-brass-600">
                  View source →
                </span>
              </div>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}
