"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";
import { splitIntoDays } from "@/lib/itinerary";
import { PlaceGallery } from "@/components/PlaceGallery";

function normalize(md: string): string {
  return md
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

const markdownComponents = {
  h1: (p: any) => (
    <h1 className="mb-3 mt-1 font-display text-2xl font-extrabold text-sepia-900" {...p} />
  ),
  h2: (p: any) => (
    <h2
      className="mb-2 mt-2 flex items-center gap-2 border-b-2 border-brass-500/30 pb-1.5 font-display text-xl font-bold text-brass-700"
      {...p}
    />
  ),
  h3: (p: any) => (
    <h3 className="mb-1.5 mt-5 font-display text-lg font-semibold text-sepia-800" {...p} />
  ),
  p: (p: any) => <p className="my-2.5 leading-relaxed text-sepia-800" {...p} />,
  ul: (p: any) => <ul className="my-2.5 list-disc space-y-1.5 pl-5" {...p} />,
  ol: (p: any) => <ol className="my-2.5 list-decimal space-y-1.5 pl-5" {...p} />,
  li: (p: any) => <li className="pl-1 text-sepia-800 marker:text-brass-500" {...p} />,
  strong: (p: any) => <strong className="font-bold text-sepia-900" {...p} />,
  em: (p: any) => <em className="text-sepia-600" {...p} />,
  a: (p: any) => (
    <a
      className="font-medium text-brass-700 underline decoration-brass-400 underline-offset-2 hover:text-brass-500"
      target="_blank"
      rel="noreferrer"
      {...p}
    />
  ),
  hr: () => <hr className="my-6 border-brass-500/25" />,
  blockquote: (p: any) => (
    <blockquote
      className="my-3 border-l-4 border-brass-400 bg-parchment-200/50 px-4 py-2 italic text-sepia-700"
      {...p}
    />
  ),
  code: (p: any) => (
    <code className="rounded bg-parchment-200 px-1.5 py-0.5 text-[13px] text-brass-700" {...p} />
  ),
  table: (p: any) => (
    <div className="my-4 overflow-x-auto rounded-lg border-2 border-brass-500/30">
      <table className="w-full border-collapse text-sm" {...p} />
    </div>
  ),
  thead: (p: any) => <thead className="bg-brass-400/20" {...p} />,
  th: (p: any) => (
    <th
      className="border-b border-brass-500/30 px-3 py-2.5 text-left align-top font-bold text-sepia-900"
      {...p}
    />
  ),
  td: (p: any) => (
    <td className="border-b border-brass-500/15 px-3 py-2.5 align-top text-sepia-800 [&>p]:my-1" {...p} />
  ),
  tr: (p: any) => <tr className="even:bg-parchment-200/30" {...p} />,
};

function Markdown({ text }: { text: string }) {
  return (
    <div className="itinerary text-[15px] leading-relaxed">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw]}
        components={markdownComponents}
      >
        {normalize(text)}
      </ReactMarkdown>
    </div>
  );
}

/**
 * Renders the itinerary split by day, with a gallery of the specific places
 * mentioned in each day shown directly beneath that day's plan.
 */
export function Itinerary({
  text,
  destination,
}: {
  text: string;
  destination?: string;
}) {
  const segments = splitIntoDays(text);

  return (
    <div className="space-y-4">
      {segments.map((seg, i) => (
        <div key={i} className={seg.day !== null ? "animate-fade-up" : undefined}>
          <Markdown text={seg.markdown} />
          {seg.day !== null && seg.places.length > 0 && (
            <PlaceGallery places={seg.places} destination={destination} />
          )}
        </div>
      ))}
    </div>
  );
}
