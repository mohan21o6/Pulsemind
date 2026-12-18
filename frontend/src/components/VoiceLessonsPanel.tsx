import { ChevronDown, ChevronRight, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";
import type { VoiceLessonItem, VoiceLessonsResponse } from "../types";

interface VoiceLessonsPanelProps {
  brandId: string;
  data: VoiceLessonsResponse | null;
  loading: boolean;
}

function cleanLessonDisplay(raw: string): string {
  const withoutPipe = raw.split(/\s*\|\s*(?:When|Involving|Context|Entity):/i)[0]?.trim() ?? raw;
  const clauses = withoutPipe
    .split(/(?<=[.!?])\s+|\s*;\s*/)
    .map((c) => c.trim())
    .filter(Boolean);
  const seenClauses = new Set<string>();
  const uniqueClauses: string[] = [];
  for (const clause of clauses) {
    const norm = clause.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
    if (!norm || seenClauses.has(norm)) continue;
    seenClauses.add(norm);
    uniqueClauses.push(clause);
  }
  return uniqueClauses.join(" ").trim() || withoutPipe;
}

function dedupeDisplayLessons(items: VoiceLessonItem[]): Array<VoiceLessonItem & { displayText: string }> {
  const seen = new Set<string>();
  const out: Array<VoiceLessonItem & { displayText: string }> = [];
  for (const item of items) {
    const displayText = cleanLessonDisplay(item.text);
    const key = displayText.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
    if (!key || seen.has(key)) continue;
    seen.add(key);
    out.push({ ...item, displayText });
  }
  return out;
}

export function VoiceLessonsPanel({
  brandId,
  data,
  loading,
}: VoiceLessonsPanelProps) {
  const [open, setOpen] = useState(true);
  const lessons = useMemo(() => dedupeDisplayLessons(data?.lessons ?? []), [data?.lessons]);

  return (
    <section className="flex flex-1 flex-col overflow-hidden rounded-xl border border-[#E5E7EB] bg-[#FFFFFF]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-[44px] flex-none w-full items-center justify-between gap-2 px-4 py-3 text-left transition hover:bg-[#F8F9FC]"
      >
        <div className="flex min-w-0 items-center gap-2">
          {open ? (
            <ChevronDown className="h-4 w-4 shrink-0 text-[#64748B]" />
          ) : (
            <ChevronRight className="h-4 w-4 shrink-0 text-[#64748B]" />
          )}
          <Sparkles className="h-4 w-4 shrink-0 text-[#7C3AED]" />
          <span className="truncate font-display text-sm font-semibold text-[#111827]">
            Voice Lessons ({loading ? "..." : lessons.length})
          </span>
        </div>
        <span className="shrink-0 text-[13px] uppercase text-[#64748B]">
          {brandId || "—"}
        </span>
      </button>

      {open && (
        <div className="flex-1 border-t border-[#E5E7EB] p-4">
          {loading ? (
            <div className="h-16 animate-pulse rounded-xl bg-[#F8F9FC]" />
          ) : data?.voice_unavailable ? (
            <p className="text-sm text-[#B45309]">
              Hindsight is unavailable to load brand voice lessons.
            </p>
          ) : lessons.length === 0 ? (
            <p className="text-sm text-[#64748B]">
              No voice lessons retained for this brand yet. Edit a draft in Reply Studio to teach it a rule.
            </p>
          ) : (
            <ul className="space-y-3">
              {lessons.map((item, idx) => (
                <li
                  key={item.id ?? `${idx}-${item.displayText.slice(0, 20)}`}
                  className="rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-3 text-sm"
                >
                  <p className="leading-relaxed text-[#111827]">{item.displayText}</p>
                  {(item.category || item.applies_to) && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {item.category && (
                        <span className="rounded-full border border-[#7C3AED]/25 bg-[#EDE9FE] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#7C3AED]">
                          {item.category}
                        </span>
                      )}
                      {item.applies_to && (
                        <span className="rounded-full border border-[#16A34A]/30 bg-[#DCFCE7] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#16A34A]">
                          {item.applies_to}
                        </span>
                      )}
                    </div>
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
