"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeRaw from "rehype-raw";

/**
 * Normalize LLM markdown before rendering:
 * - convert literal <br> / <br/> to real newlines so they don't show as text
 *   (and so bullet-stuffed table cells become readable);
 * - collapse 3+ blank lines to a single blank line.
 */
function normalize(md: string): string {
  return md
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

export function Itinerary({ text }: { text: string }) {
  return (
    <div className="itinerary text-[15px] leading-relaxed text-slate-800">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeRaw]}
        components={{
          h1: (p) => (
            <h1 className="mb-3 mt-1 text-2xl font-extrabold text-ink" {...p} />
          ),
          h2: (p) => (
            <h2
              className="mb-2 mt-7 flex items-center gap-2 border-b border-atlas-100 pb-1.5 text-xl font-bold text-atlas-800"
              {...p}
            />
          ),
          h3: (p) => (
            <h3 className="mb-1.5 mt-5 text-lg font-semibold text-ink" {...p} />
          ),
          p: (p) => <p className="my-2.5 leading-relaxed" {...p} />,
          ul: (p) => <ul className="my-2.5 list-disc space-y-1.5 pl-5" {...p} />,
          ol: (p) => (
            <ol className="my-2.5 list-decimal space-y-1.5 pl-5" {...p} />
          ),
          li: (p) => <li className="pl-1 marker:text-atlas-500" {...p} />,
          strong: (p) => <strong className="font-semibold text-ink" {...p} />,
          em: (p) => <em className="text-slate-600" {...p} />,
          a: (p) => (
            <a
              className="font-medium text-atlas-600 underline decoration-atlas-300 underline-offset-2 hover:text-atlas-800"
              target="_blank"
              rel="noreferrer"
              {...p}
            />
          ),
          hr: () => <hr className="my-6 border-slate-200" />,
          blockquote: (p) => (
            <blockquote
              className="my-3 border-l-4 border-sand-300 bg-sand-100/50 px-4 py-2 text-slate-700"
              {...p}
            />
          ),
          code: (p) => (
            <code
              className="rounded bg-slate-100 px-1.5 py-0.5 text-[13px] text-atlas-800"
              {...p}
            />
          ),
          // Tables: wrap for horizontal scroll on small screens + zebra striping.
          table: (p) => (
            <div className="my-4 overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full border-collapse text-sm" {...p} />
            </div>
          ),
          thead: (p) => <thead className="bg-atlas-50" {...p} />,
          th: (p) => (
            <th
              className="border-b border-slate-200 px-3 py-2.5 text-left align-top font-semibold text-atlas-900"
              {...p}
            />
          ),
          td: (p) => (
            <td
              className="border-b border-slate-100 px-3 py-2.5 align-top [&>p]:my-1"
              {...p}
            />
          ),
          tr: (p) => <tr className="even:bg-slate-50/60" {...p} />,
        }}
      >
        {normalize(text)}
      </ReactMarkdown>
    </div>
  );
}
