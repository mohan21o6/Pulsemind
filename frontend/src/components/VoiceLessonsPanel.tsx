import { ChevronDown, ChevronRight, Sparkles } from "lucide-react";
import { useState } from "react";
import type { VoiceLessonsResponse } from "../types";

interface VoiceLessonsPanelProps {
  brandId: string;
  data: VoiceLessonsResponse | null;
  loading: boolean;
}

export function VoiceLessonsPanel({
  brandId,
  data,
  loading,
}: VoiceLessonsPanelProps) {
  const [open, setOpen] = useState(true);
  const lessons = data?.lessons ?? [];

  return (
    <section
      className={`flex flex-col overflow-hidden rounded-[18px] border border-[#26334F] bg-[#131A2E] shadow-xl ${
        open ? "min-[900px]:min-h-0 min-[900px]:flex-1" : ""
      }`}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full shrink-0 items-center justify-between gap-2 px-4 py-3.5 text-left transition hover:bg-[#1A233D]"
      >
        <div className="flex min-w-0 items-center gap-2">
          {open ? (
            <ChevronDown className="h-4 w-4 shrink-0 text-[#A3AEC9]" />
          ) : (
            <ChevronRight className="h-4 w-4 shrink-0 text-[#A3AEC9]" />
          )}
          <Sparkles className="h-4 w-4 shrink-0 text-[#7C83FF]" />
          <span className="truncate font-display text-sm font-semibold text-[#EEF1FB]">
            Voice Lessons ({loading ? "..." : lessons.length})
          </span>
        </div>
        <span className="shrink-0 text-[13px] uppercase text-[#A3AEC9]">
          {brandId || "—"}
        </span>
      </button>

      {open && (
        <div className="flex flex-col border-t border-[#26334F] p-4 min-[900px]:min-h-0 min-[900px]:flex-1">
          {loading ? (
            <div className="h-16 animate-pulse rounded-xl bg-[#0B1020]/60" />
          ) : data?.voice_unavailable ? (
            <p className="text-sm text-[#FFC870]">
              Hindsight is unavailable to load brand voice lessons.
            </p>
          ) : lessons.length === 0 ? (
            <p className="text-sm text-[#A3AEC9]">
              No voice lessons retained for this brand yet. Edit a draft in Reply Studio to teach it a rule.
            </p>
          ) : (
            <ul className="max-h-64 space-y-2.5 overflow-y-auto pr-1 min-[900px]:max-h-none min-[900px]:min-h-0 min-[900px]:flex-1">
              {lessons.map((item, idx) => (
                <li
                  key={item.id ?? `${idx}-${item.text.slice(0, 20)}`}
                  className="rounded-xl border border-[#26334F] bg-[#0B1020]/65 p-3 text-sm"
                >
                  <p className="text-[#EEF1FB]">{item.text}</p>
                  {(item.category || item.applies_to) && (
                    <p className="mt-1 text-[13px] uppercase tracking-wide text-[#A3AEC9]">
                      {item.category && `category: ${item.category}`}
                      {item.category && item.applies_to && " · "}
                      {item.applies_to && `applies: ${item.applies_to}`}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
