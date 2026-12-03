"use client";

import { useCallback, useRef, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { SeedForm, composeGoal, type TripForm } from "@/components/SeedForm";
import { ProgressTrail } from "@/components/ProgressTrail";
import { Itinerary } from "@/components/Itinerary";
import { ChatPanel, type ChatMessage } from "@/components/ChatPanel";
import { CompassLoader } from "@/components/CompassLoader";
import {
  streamPlan,
  saveTrip,
  type Perception,
  type PlanEvent,
} from "@/lib/api";
import { getSessionId } from "@/lib/session";
import { AlertTriangle } from "lucide-react";

type Phase = "form" | "running" | "result";

export function Planner({
  onStartedChange,
}: {
  onStartedChange?: (started: boolean) => void;
}) {
  const [phase, setPhase] = useState<Phase>("form");
  const [steps, setSteps] = useState<string[]>([]);
  const [itinerary, setItinerary] = useState("");
  const [perception, setPerception] = useState<Perception | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const threadId = useRef<string | undefined>(undefined);
  const savedTrip = useRef(false);
  const lastForm = useRef<TripForm | null>(null);

  const runGoal = useCallback(
    async (goal: string, userBubble?: string) => {
      setBusy(true);
      setError(null);
      setSteps([]);
      if (phase === "form") {
        setPhase("running");
        onStartedChange?.(true);
      }
      if (userBubble) {
        setMessages((m) => [...m, { role: "user", content: userBubble }]);
      }

      const sessionId = getSessionId();

      try {
        await streamPlan(
          {
            goal,
            thread_id: threadId.current,
            session_id: sessionId,
            form_payload: lastForm.current
              ? (lastForm.current as unknown as Record<string, unknown>)
              : {},
          },
          (e: PlanEvent) => {
            if (e.type === "progress") {
              setSteps((s) => [...s, e.label]);
            } else if (e.type === "result") {
              const isRefinement = phase !== "form";
              threadId.current = e.thread_id;
              setItinerary(e.text);
              setPerception(e.perception);
              setPhase("result");
              // Keep the chat log concise: the full plan lives in the itinerary
              // panel, so the assistant just confirms the update here.
              if (isRefinement) {
                setMessages((m) => [
                  ...m,
                  {
                    role: "assistant",
                    content: "Updated your itinerary — see the plan on the right.",
                  },
                ]);
              }
              // Save the trip once per session thread (best-effort).
              if (!savedTrip.current) {
                savedTrip.current = true;
                void saveTrip({
                  session_id: sessionId,
                  thread_id: e.thread_id,
                  destination: e.perception?.destination ?? null,
                  form_payload: lastForm.current
                    ? (lastForm.current as unknown as Record<string, unknown>)
                    : {},
                });
              }
            } else if (e.type === "error") {
              setError(e.message);
            }
          },
        );
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong.");
      } finally {
        setBusy(false);
      }
    },
    [phase, onStartedChange],
  );

  const onFormSubmit = (form: TripForm, goal: string) => {
    lastForm.current = form;
    void runGoal(goal);
  };

  const onChat = (text: string) => {
    void runGoal(text, text);
  };

  const destination = perception?.destination ?? lastForm.current?.destination ?? "";

  const errorBox = error && (
    <div className="mt-4 flex items-start gap-2 rounded-xl border border-red-800/30 bg-red-900/10 p-3 text-sm text-red-900">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <span>{error}</span>
    </div>
  );

  return (
    <section className="mx-auto max-w-6xl px-4 pb-6">
      <div className="grid items-start gap-6 lg:grid-cols-5">
        {/* Left column: request/progress, then chat stacked below it.
            Sticky so it stays in view next to a long itinerary. */}
        <div className="space-y-6 lg:col-span-2 lg:sticky lg:top-20">
          <Card>
            <CardHeader>
              <CardTitle>
                {phase === "form" ? "Plan a trip" : "Your request"}
              </CardTitle>
            </CardHeader>
            <CardContent>
              {phase === "form" ? (
                <SeedForm onSubmit={onFormSubmit} disabled={busy} />
              ) : (
                <ProgressTrail steps={steps} done={phase === "result" && !busy} />
              )}
              {errorBox}
            </CardContent>
          </Card>

          {phase === "result" && (
            <Card className="animate-fade-up">
              <CardHeader>
                <CardTitle>Refine with chat</CardTitle>
              </CardHeader>
              <CardContent>
                <ChatPanel messages={messages} onSend={onChat} busy={busy} />
              </CardContent>
            </Card>
          )}
        </div>

        {/* Right column: gallery + the itinerary itself */}
        <div className="lg:col-span-3">
          {phase === "result" ? (
            <Card className="animate-fade-up">
              <CardHeader>
                <CardTitle>
                  {destination ? `Your voyage to ${destination}` : "Your itinerary"}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <Itinerary text={itinerary} destination={destination} />
              </CardContent>
            </Card>
          ) : (
            <Card className="flex h-full min-h-72 items-center justify-center">
              <CardContent className="text-center text-sepia-600">
                {phase === "running" ? (
                  <CompassLoader size={140} caption="Charting your itinerary…" />
                ) : (
                  "Fill in the form to chart a day-by-day itinerary."
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </section>
  );
}
