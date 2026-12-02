"use client";

import { useEffect, useState } from "react";
import { fetchImages, type TravelImage } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ImageOff } from "lucide-react";

/** Fetches and renders a responsive gallery of destination photos. */
export function DestinationGallery({ destination }: { destination: string }) {
  const [images, setImages] = useState<TravelImage[] | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchImages(destination, 6)
      .then((imgs) => {
        if (!cancelled) setImages(imgs);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [destination]);

  if (!loading && (!images || images.length === 0)) {
    return (
      <Card>
        <CardContent className="flex items-center gap-2 py-6 text-sm text-slate-500">
          <ImageOff className="h-4 w-4" />
          No photos found for {destination}.
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{destination}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div
                key={i}
                className="aspect-[4/3] animate-pulse rounded-xl bg-slate-200"
              />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {images!.map((img, i) => (
              <a
                key={i}
                href={img.source_link}
                target="_blank"
                rel="noreferrer"
                className="group relative block overflow-hidden rounded-xl"
                title={img.credit}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={img.thumb || img.url}
                  alt={`${destination} — ${img.credit}`}
                  loading="lazy"
                  className="aspect-[4/3] w-full object-cover transition-transform duration-300 group-hover:scale-105"
                />
                <span className="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-black/70 to-transparent p-1.5 text-[10px] text-white opacity-0 transition-opacity group-hover:opacity-100">
                  {img.credit}
                </span>
              </a>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
