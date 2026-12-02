import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 px-4 text-center">
      <h1 className="text-4xl font-extrabold">404</h1>
      <p className="text-slate-600">This page drifted off the map.</p>
      <Link href="/">
        <Button>Back to planning</Button>
      </Link>
    </main>
  );
}
