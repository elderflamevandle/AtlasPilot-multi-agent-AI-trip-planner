import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-semibold tracking-wide transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass-400 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default:
          "bg-gradient-to-b from-brass-400 to-brass-600 text-parchment-50 shadow-[0_3px_0_0_var(--color-brass-700),0_6px_14px_rgba(61,43,27,0.35)] hover:from-brass-300 hover:to-brass-500 active:translate-y-0.5 active:shadow-[0_1px_0_0_var(--color-brass-700)]",
        accent:
          "bg-patina-500 text-parchment-50 shadow-[0_3px_0_0_var(--color-patina-600),0_6px_14px_rgba(61,43,27,0.3)] hover:bg-patina-600 active:translate-y-0.5",
        outline:
          "border border-brass-500/60 bg-parchment-50/70 text-sepia-800 hover:bg-parchment-100 hover:border-brass-500",
        ghost: "text-sepia-800 hover:bg-parchment-200/60",
      },
      size: {
        default: "h-11 px-5",
        sm: "h-9 px-3",
        lg: "h-12 px-7 text-base",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size }), className)}
      {...props}
    />
  ),
);
Button.displayName = "Button";

export { buttonVariants };
