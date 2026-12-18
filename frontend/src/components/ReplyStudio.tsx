import { motion } from "framer-motion";
import {
  AlertTriangle,
  Brain,
  Check,
  Edit3,
  GitCompare,
  Instagram,
  Mail,
  MessageCircle,
  Sparkles,
  Twitter,
  Video,
  XCircle,
  Youtube,
} from "lucide-react";
import { useEffect, useState } from "react";
import type {
  CompareResponse,
  DecisionResponse,
  FollowerReaction,
  InboxComment,
  MemoryItem,
} from "../types";

interface ReplyStudioProps {
  comment: InboxComment | null;
  compareData: CompareResponse | null;
  lastDecision: DecisionResponse | null;
  comparing: boolean;
  compareError: string | null;
  submittingDecision: boolean;
  decisionError: string | null;
  onCompare: (commentId: string) => Promise<void>;
  onSubmitDecision: (
    draftId: number,
    payload: {
      decision: "approved" | "edited" | "rejected";
      final_text?: string;
      follower_reaction: FollowerReaction;
    }
  ) => Promise<void>;
}

function getInitials(name?: string | null): string {
  if (!name) return "FL";
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

function PlatformIcon({ platform }: { platform: string }) {
  const p = platform.toLowerCase();
  if (p === "instagram") return <Instagram className="h-4 w-4 text-[#FF9F6B]" />;
  if (p === "instagram_dm") return <Mail className="h-4 w-4 text-[#7C83FF]" />;
  if (p === "x" || p === "twitter") return <Twitter className="h-4 w-4 text-[#EEF1FB]" />;
  if (p === "youtube") return <Youtube className="h-4 w-4 text-[#FFB4BD]" />;
  if (p === "tiktok") return <Video className="h-4 w-4 text-[#3DDBB5]" />;
  return <MessageCircle className="h-4 w-4 text-[#A3AEC9]" />;
}

function formatMemoryMeta(mem: MemoryItem): string[] {
  const parts: string[] = [];
  if (mem.occurred_start) parts.push(`Date: ${mem.occurred_start.slice(0, 10)}`);
  else if (mem.mentioned_at) parts.push(`Mentioned: ${mem.mentioned_at.slice(0, 10)}`);
  if (mem.type) parts.push(`Type: ${mem.type}`);
  if (mem.context) parts.push(`Context: ${mem.context}`);
  if (Array.isArray(mem.entities) && mem.entities.length > 0) {
    const names = mem.entities
      .map(
        (e) =>
          (typeof e === "string"
            ? e
            : (e as { name?: string; text?: string })?.name ||
              (e as { text?: string })?.text)
      )
      .filter(Boolean);
    if (names.length > 0) parts.push(`Entities: ${names.join(", ")}`);
  }
  return parts;
}

export function ReplyStudio({
  comment,
  compareData,
  lastDecision,
  comparing,
  compareError,
  submittingDecision,
  decisionError,
  onCompare,
  onSubmitDecision,
}: ReplyStudioProps) {
  const [editing, setEditing] = useState(false);
  const [editedText, setEditedText] = useState("");
  const [reaction, setReaction] = useState<FollowerReaction>("positive");

  const activeDraft =
    compareData?.with_memory ??
    (comment?.latest_draft
      ? {
          draft_id: comment.latest_draft.draft_id,
          draft_text: comment.latest_draft.draft_text,
          used_memory: comment.latest_draft.used_memory,
          memories_used: comment.latest_draft.memories_used,
          model: comment.latest_draft.model,
        }
      : null);

  useEffect(() => {
    setEditing(false);
    setEditedText(activeDraft?.draft_text ?? "");
    setReaction("positive");
  }, [comment?.comment_id, compareData?.with_memory.draft_id]);

  if (!comment) {
    return (
      <section className="flex min-h-[360px] items-center justify-center rounded-[18px] border border-[#26334F] bg-[#131A2E] p-8 text-center">
        <p className="text-sm text-[#A3AEC9]">
          Select a comment from the inbox to open Reply Studio.
        </p>
      </section>
    );
  }

  const memoriesToShow: MemoryItem[] =
    compareData?.memories_used ?? comment.latest_draft?.memories_used ?? [];
  const referencedIndices = new Set<number>(
    compareData?.with_memory.memory_refs ?? comment.latest_draft?.memory_refs ?? []
  );
  const whyText = compareData?.with_memory.why || comment.latest_draft?.why || "";
  const voiceLessons = compareData?.with_memory.voice_lessons_used ?? [];
  const voiceUnavailable = compareData?.with_memory.voice_unavailable ?? false;
  const memoryUnavailable = compareData?.memory_unavailable ?? false;

  return (
    <section className="space-y-5 rounded-[18px] border border-[#26334F] bg-[#131A2E] p-5 shadow-xl">
      {/* Comment card with avatar initials + platform icon */}
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-2xl border border-[#26334F] bg-[#0B1020]/65 p-4">
        <div className="flex min-w-0 flex-1 items-start gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full border border-[#7C83FF]/45 bg-[#7C83FF]/15 font-display text-sm font-bold text-[#EEF1FB]">
            {getInitials(comment.follower?.display_name)}
          </div>
          <div className="min-w-0 flex-1 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-display text-base font-semibold text-[#EEF1FB]">
                {comment.follower?.display_name ?? "Follower"}
              </span>
              <span className="text-sm text-[#A3AEC9]">
                {comment.follower?.handle ?? ""}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-lg border border-[#26334F] bg-[#131A2E] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#A3AEC9]">
                <PlatformIcon platform={comment.platform} />
                {comment.platform}
              </span>
              <span className="rounded-full border border-[#26334F] bg-[#131A2E] px-2.5 py-0.5 text-[13px] font-semibold uppercase text-[#EEF1FB]">
                {comment.status}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-[#EEF1FB]">{comment.text}</p>
          </div>
        </div>

        <button
          type="button"
          disabled={comparing || submittingDecision}
          onClick={() => onCompare(comment.comment_id)}
          className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-gradient-to-r from-[#7C83FF] to-[#3DDBB5] px-4 py-2.5 text-sm font-semibold text-[#0B1020] shadow-lg shadow-[#7C83FF]/20 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <GitCompare className="h-4 w-4" />
          {comparing ? "Comparing..." : "Compare: Without Memory vs With Memory"}
        </button>
      </div>

      {compareError && (
        <div className="rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3.5 text-sm text-[#FFB4BD]">
          {compareError}
        </div>
      )}

      {memoryUnavailable && (
        <div className="flex items-center gap-2.5 rounded-xl border border-[#FFC870]/45 bg-[#FFC870]/10 p-3.5 text-sm text-[#FFC870]">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            Hindsight memory is currently unreachable (<code>memory_unavailable=true</code>).
            Showing fallback generic draft without recalled memory.
          </span>
        </div>
      )}

      {/* Side-by-side drafts */}
      {comparing ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[0, 1].map((idx) => (
            <div
              key={idx}
              className="animate-pulse space-y-3 rounded-[18px] border border-[#26334F] bg-[#0B1020]/60 p-4"
            >
              <div className="h-4 w-40 rounded bg-[#26334F]" />
              <div className="h-3.5 w-full rounded bg-[#26334F]/80" />
              <div className="h-3.5 w-5/6 rounded bg-[#26334F]/70" />
            </div>
          ))}
        </div>
      ) : compareData ? (
        <div className="grid gap-4 md:grid-cols-2">
          {/* Left: Without memory (dashed and dimmed) */}
          <div className="rounded-[18px] border border-dashed border-[#26334F] bg-[#0B1020]/45 p-4 opacity-75">
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <span className="text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
                Without memory (generic)
              </span>
              <span className="text-[13px] uppercase text-[#A3AEC9]">
                {compareData.without_memory.model}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-[#A3AEC9]">
              {compareData.without_memory.draft_text}
            </p>
          </div>

          {/* Right: With Hindsight memory (2px #3DDBB5 border + soft green glow) */}
          <motion.div
            key={compareData.with_memory.draft_id}
            initial={{ opacity: 0, y: 10, scale: 0.985 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.28, ease: "easeOut" }}
            className="rounded-[18px] border-2 border-[#3DDBB5] bg-[#131A2E] p-4 shadow-[0_0_28px_rgba(61,219,181,0.18)]"
          >
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-[13px] font-semibold uppercase tracking-wider text-[#3DDBB5]">
                <Sparkles className="h-4 w-4" />
                With Hindsight memory
              </span>
              <span className="text-[13px] uppercase text-[#3DDBB5]/80">
                {compareData.with_memory.model}
              </span>
            </div>
            <p className="text-sm leading-relaxed text-[#EEF1FB]">
              {compareData.with_memory.draft_text}
            </p>
          </motion.div>
        </div>
      ) : comment.latest_draft ? (
        <div
          className={`rounded-[18px] p-4 ${
            comment.latest_draft.used_memory
              ? "border-2 border-[#3DDBB5] bg-[#131A2E] shadow-[0_0_24px_rgba(61,219,181,0.14)]"
              : "border border-dashed border-[#26334F] bg-[#0B1020]/45 opacity-85"
          }`}
        >
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="text-[13px] font-semibold uppercase tracking-wider text-[#3DDBB5]">
              Latest stored draft (
              {comment.latest_draft.used_memory ? "with memory" : "without memory"})
            </span>
            <span className="text-[13px] uppercase text-[#A3AEC9]">
              Decision: {comment.latest_draft.decision}
            </span>
          </div>
          <p className="text-sm leading-relaxed text-[#EEF1FB]">
            {comment.latest_draft.final_text || comment.latest_draft.draft_text}
          </p>
        </div>
      ) : (
        <div className="rounded-[18px] border border-dashed border-[#26334F] bg-[#0B1020]/40 p-6 text-center text-sm text-[#A3AEC9]">
          Click <strong>Compare: Without Memory vs With Memory</strong> to generate side-by-side drafts.
        </div>
      )}

      {/* Memory trail (vertical line with glowing #7C83FF dots) */}
      {(compareData || comment.latest_draft) && (
        <div className="rounded-[18px] border border-[#26334F] bg-[#0B1020]/55 p-4">
          <div className="mb-3 flex items-center gap-2">
            <Brain className="h-4 w-4 text-[#7C83FF]" />
            <h3 className="text-[13px] font-semibold uppercase tracking-wider text-[#EEF1FB]">
              Memory trail ({memoriesToShow.length})
            </h3>
          </div>
          {memoriesToShow.length === 0 ? (
            <p className="text-sm text-[#A3AEC9]">No memories recalled</p>
          ) : (
            <ul className="relative max-h-56 space-y-3 overflow-y-auto pl-6 pr-1 before:absolute before:bottom-2 before:left-2 before:top-2 before:w-px before:bg-[#26334F]">
              {memoriesToShow.map((mem, idx) => {
                const meta = formatMemoryMeta(mem);
                const isReferenced = referencedIndices.has(idx);
                return (
                  <li
                    key={mem.id ?? `${idx}-${mem.text.slice(0, 24)}`}
                    className={`relative rounded-xl border p-3 text-sm transition ${
                      isReferenced
                        ? "border-[#7C83FF] bg-[#7C83FF]/10"
                        : "border-[#26334F] bg-[#131A2E]"
                    }`}
                  >
                    <span
                      className={`absolute -left-[21px] top-4 h-2.5 w-2.5 rounded-full bg-[#7C83FF] ${
                        isReferenced
                          ? "shadow-[0_0_12px_#7C83FF] ring-2 ring-[#7C83FF]/40"
                          : "shadow-[0_0_8px_rgba(124,131,255,0.75)]"
                      }`}
                    />
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-[#EEF1FB]">
                        <span className="mr-1.5 font-mono text-[13px] text-[#7C83FF]">
                          [{idx}]
                        </span>
                        {mem.text}
                      </p>
                      {isReferenced && (
                        <span className="shrink-0 rounded-full border border-[#3DDBB5]/50 bg-[#3DDBB5]/15 px-2.5 py-0.5 text-[13px] font-semibold uppercase text-[#3DDBB5]">
                          Referenced
                        </span>
                      )}
                    </div>
                    {meta.length > 0 && (
                      <p className="mt-1 text-[13px] text-[#A3AEC9]">{meta.join(" · ")}</p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}

      {/* Why this reply box */}
      {whyText && (
        <div className="rounded-xl border border-[#7C83FF]/40 bg-[#7C83FF]/10 px-4 py-3 text-sm text-[#EEF1FB]">
          <span className="text-[13px] font-semibold uppercase tracking-wider text-[#7C83FF]">
            Why this reply:{" "}
          </span>
          <span>{whyText}</span>
        </div>
      )}

      {/* Voice lesson chips */}
      {compareData && (
        <div className="space-y-2">
          <p className="text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
            Voice lessons applied
          </p>
          {voiceUnavailable ? (
            <p className="text-sm text-[#FFC870]">
              Voice recall unavailable; drafted with brand tone.
            </p>
          ) : voiceLessons.length === 0 ? (
            <p className="text-sm text-[#A3AEC9]">No voice lessons recalled yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {voiceLessons.map((lesson, idx) => (
                <span
                  key={idx}
                  className="rounded-xl border border-[#7C83FF]/45 bg-[#7C83FF]/15 px-3 py-1 text-sm text-[#EEF1FB]"
                >
                  {lesson}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Lesson learned from user edit */}
      {lastDecision &&
        lastDecision.comment_id === comment.comment_id &&
        lastDecision.decision === "edited" && (
          <div className="rounded-[18px] border border-[#7C83FF]/45 bg-[#7C83FF]/10 p-4 text-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[13px] font-semibold uppercase tracking-wider text-[#7C83FF]">
                Lesson learned from your edit
              </span>
              {lastDecision.voice_lesson_category && (
                <span className="rounded-full border border-[#7C83FF]/45 bg-[#131A2E] px-2.5 py-0.5 text-[13px] font-semibold uppercase text-[#7C83FF]">
                  {lastDecision.voice_lesson_category}
                </span>
              )}
            </div>
            {lastDecision.voice_lesson ? (
              <p className="mt-1.5 text-[#EEF1FB]">{lastDecision.voice_lesson}</p>
            ) : (
              <p className="mt-1.5 text-[#A3AEC9]">No clear lesson found</p>
            )}
            {typeof lastDecision.edit_distance === "number" && (
              <p className="mt-1 text-sm text-[#A3AEC9]">
                Normalized edit distance: {lastDecision.edit_distance.toFixed(3)}
              </p>
            )}
          </div>
        )}

      {/* Decision controls */}
      {activeDraft && (
        <div className="space-y-3 border-t border-[#26334F] pt-4">
          {editing && (
            <div className="space-y-2">
              <label className="block text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
                Edited final reply
              </label>
              <textarea
                rows={3}
                maxLength={2000}
                value={editedText}
                disabled={submittingDecision}
                onChange={(e) => setEditedText(e.target.value)}
                className="w-full rounded-xl border border-[#7C83FF]/50 bg-[#0B1020] p-3 text-sm text-[#EEF1FB] outline-none focus:border-[#7C83FF]"
              />
            </div>
          )}

          {decisionError && (
            <div className="rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3 text-sm text-[#FFB4BD]">
              {decisionError}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
              <span>Reaction:</span>
              <select
                aria-label="Follower reaction"
                value={reaction}
                disabled={submittingDecision}
                onChange={(e) => setReaction(e.target.value as FollowerReaction)}
                className="rounded-xl border border-[#26334F] bg-[#0B1020] px-3 py-1.5 text-sm font-medium normal-case tracking-normal text-[#EEF1FB] outline-none focus:border-[#7C83FF]"
              >
                <option value="positive">positive</option>
                <option value="neutral">neutral</option>
                <option value="negative">negative</option>
                <option value="none">none</option>
              </select>
            </label>

            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                disabled={submittingDecision}
                onClick={() =>
                  onSubmitDecision(activeDraft.draft_id, {
                    decision: "approved",
                    follower_reaction: reaction,
                  })
                }
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#3DDBB5] px-4 py-2 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Check className="h-4 w-4" />
                Approve
              </button>

              {!editing ? (
                <button
                  type="button"
                  disabled={submittingDecision}
                  onClick={() => {
                    setEditedText(activeDraft.draft_text);
                    setEditing(true);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#FFC870]/45 bg-[#FFC870]/15 px-4 py-2 text-sm font-semibold text-[#FFC870] transition hover:bg-[#FFC870]/25 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Edit3 className="h-4 w-4" />
                  Edit
                </button>
              ) : (
                <button
                  type="button"
                  disabled={submittingDecision || !editedText.trim()}
                  onClick={() =>
                    onSubmitDecision(activeDraft.draft_id, {
                      decision: "edited",
                      final_text: editedText.trim(),
                      follower_reaction: reaction,
                    })
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#FFC870] px-4 py-2 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Check className="h-4 w-4" />
                  Save Edit
                </button>
              )}

              <button
                type="button"
                disabled={submittingDecision}
                onClick={() =>
                  onSubmitDecision(activeDraft.draft_id, {
                    decision: "rejected",
                    final_text: editing && editedText.trim() ? editedText.trim() : undefined,
                    follower_reaction: reaction,
                  })
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] px-4 py-2 text-sm font-semibold text-[#FFB4BD] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <XCircle className="h-4 w-4" />
                Reject
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
