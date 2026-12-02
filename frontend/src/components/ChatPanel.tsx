"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Send } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export function ChatPanel({
  messages,
  onSend,
  busy,
}: {
  messages: ChatMessage[];
  onSend: (text: string) => void;
  busy: boolean;
}) {
  const [text, setText] = useState("");

  return (
    <div className="flex flex-col gap-3">
      <div className="scroll-slim max-h-80 space-y-3 overflow-y-auto pr-1">
        {messages.map((m, i) => (
          <div
            key={i}
            className={cn(
              "flex",
              m.role === "user" ? "justify-end" : "justify-start",
            )}
          >
            <div
              className={cn(
                "max-w-[90%] whitespace-pre-wrap rounded-2xl px-4 py-2 text-sm leading-relaxed",
                m.role === "user"
                  ? "bg-atlas-600 text-white"
                  : "bg-slate-100 text-ink",
              )}
            >
              {m.content}
            </div>
          </div>
        ))}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const t = text.trim();
          if (t && !busy) {
            onSend(t);
            setText("");
          }
        }}
        className="flex items-center gap-2"
      >
        <Input
          placeholder="Refine it — e.g. 'Day 2 is too busy, add more cafe time'"
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={busy}
        />
        <Button type="submit" size="icon" disabled={busy || !text.trim()}>
          <Send className="h-4 w-4" />
        </Button>
      </form>
    </div>
  );
}
