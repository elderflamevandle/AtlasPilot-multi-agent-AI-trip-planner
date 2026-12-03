"use client";

import { useEffect, useState } from "react";
import { fetchPlaceImage, type TravelImage } from "@/lib/api";
import { MapPin } from "lucide-react";

interface PlaceShot {
  place: string;
  image: TravelImage | null;
}

/**
 * Shows a small gallery of photos for the specific places named in one day.
 * Each card is a 3D flip card: front = photo, back = place name + credit.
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

  if (shots === null) {
    // loading skeletons
    return (
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
        {places.slice(0, 4).map((_, i) => (
          <div
            key={i}
            className="aspect-[4/3] animate-pulse rounded-lg border border-brass-500/30 bg-parchment-200"
          />
        ))}
      </div>
    );
  }

  if (shots.length === 0) return null;

  return (
    <div className="mt-4">
      <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.15em] text-sepia-600">
        <MapPin className="h-3.5 w-3.5 text-brass-600" />
        Sights this day
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4">
        {shots.map(({ place, image }, i) => (
          <a
            key={`${place}-${i}`}
            href={image!.source_link}
            target="_blank"
            rel="noreferrer"
            className="flip-card block aspect-[4/3]"
            title={place}
          >
            <div className="flip-inner relative h-full w-full">
              {/* Front: photo */}
              <div className="flip-face absolute inset-0 overflow-hidden rounded-lg border-2 border-brass-500/50 shadow-[0_6px_14px_rgba(61,43,27,0.35)]">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={image!.thumb || image!.url}
                  alt={place}
                  loading="lazy"
                  className="h-full w-full object-cover sepia-[0.15]"
                />
                <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-sepia-900/80 to-transparent px-2 pb-1.5 pt-4 text-[11px] font-medium text-parchment-50">
                  {place}
                </span>
              </div>
              {/* Back: name + credit */}
              <div className="flip-face flip-back absolute inset-0 flex flex-col items-center justify-center rounded-lg border-2 border-brass-500/60 bg-parchment-100 p-2 text-center">
                <span className="font-display text-sm font-bold text-sepia-800">
                  {place}
                </span>
                <span className="mt-1 line-clamp-2 text-[10px] text-sepia-600">
                  {image!.credit}
                </span>
              </div>
            </div>
          </a>
        ))}
      </div>
    </div>
  );
}
