import * as React from "react";
import { cn } from "@/lib/utils";

export function Card({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        // Aged-parchment panel with a double brass frame and soft paper shadow.
        "relative rounded-2xl border border-brass-500/50 bg-parchment-50/90 shadow-[0_10px_30px_rgba(61,43,27,0.25)] ring-1 ring-brass-400/20 backdrop-blur-sm",
        "before:pointer-events-none before:absolute before:inset-[3px] before:rounded-[0.8rem] before:border before:border-brass-400/30 before:content-['']",
        className,
      )}
      {...props}
    />
  );
}

export function CardHeader({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-6 pb-2", className)} {...props} />;
}

export function CardTitle({
  className,
  ...props
}: React.HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3
      className={cn(
        "font-display text-lg font-bold tracking-wide text-sepia-800",
        className,
      )}
      {...props}
    />
  );
}

export function CardContent({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-6 pt-2", className)} {...props} />;
}
