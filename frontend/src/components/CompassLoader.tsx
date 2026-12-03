"use client";

import { cn } from "@/lib/utils";

/**
 * A spinning brass compass used as the loading indicator.
 *
 * The source is a flat JPEG (white background), so we clip it to a circle to
 * hide the square corners and rotate the whole image. An optional caption sits
 * beneath it.
 */
export function CompassLoader({
  size = 120,
  caption,
  className,
}: {
  size?: number;
  caption?: string;
  className?: string;
}) {
  return (
    <div className={cn("flex flex-col items-center gap-3", className)}>
      <div
        className="relative"
        style={{ width: size, height: size }}
        role="status"
        aria-label={caption ?? "Loading"}
      >
        {/* soft brass glow */}
        <div className="absolute inset-0 rounded-full bg-brass-400/30 blur-xl" />
        {/* brass rim + circular clip */}
        <div className="absolute inset-0 overflow-hidden rounded-full border-2 border-brass-600/70 shadow-[0_6px_20px_rgba(61,43,27,0.4)]">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/compass_image.jpg"
            alt=""
            aria-hidden
            className="h-full w-full animate-spin-slow object-cover"
            style={{ animationDuration: "6s" }}
            draggable={false}
          />
        </div>
      </div>
      {caption && (
        <p className="animate-pulse font-display text-sm tracking-wide text-sepia-700">
          {caption}
        </p>
      )}
    </div>
  );
}
