import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "h-11 w-full rounded-xl border border-brass-500/40 bg-parchment-50/80 px-3.5 text-sm text-sepia-900 placeholder:text-sepia-500/60 focus-visible:outline-none focus-visible:border-brass-500 focus-visible:ring-2 focus-visible:ring-brass-400/50",
      className,
    )}
    {...props}
  />
));
Input.displayName = "Input";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full rounded-xl border border-brass-500/40 bg-parchment-50/80 px-3.5 py-2.5 text-sm text-sepia-900 placeholder:text-sepia-500/60 focus-visible:outline-none focus-visible:border-brass-500 focus-visible:ring-2 focus-visible:ring-brass-400/50",
      className,
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export function Label({
  className,
  ...props
}: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return (
    <label
      className={cn(
        "mb-1.5 block text-sm font-semibold tracking-wide text-sepia-700",
        className,
      )}
      {...props}
    />
  );
}
