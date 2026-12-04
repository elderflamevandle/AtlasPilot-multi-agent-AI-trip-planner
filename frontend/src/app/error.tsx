"use client";

import { Button } from "@/components/ui/button";
import { AlertTriangle } from "lucide-react";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 px-4 text-center">
      <AlertTriangle className="h-10 w-10 text-brass-600" />
      <h1 className="font-display text-2xl font-bold text-sepia-900">
        Something went off course
      </h1>
      <p className="max-w-md text-sepia-700">
        AtlasPilot hit an unexpected error. Your voyage wasn’t lost — try again.
      </p>
      <Button onClick={reset}>Try again</Button>
    </main>
  );
}
