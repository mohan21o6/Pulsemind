import { MessageSquarePlus, X } from "lucide-react";
import { useState, type FormEvent } from "react";
import type { Follower, InboxComment } from "../types";

interface InboxPanelProps {
  comments: InboxComment[];
  followers: Follower[];
  selectedCommentId: string | null;
  onSelectComment: (commentId: string) => void;
  onCreateComment: (payload: {
    follower_handle: string;
    text: string;
    platform: string;
  }) => Promise<void>;
  loading: boolean;
  creating: boolean;
  error: string | null;
}

const STATUS_STYLES: Record<string, string> = {
  new: "border-[#7C83FF]/45 bg-[#7C83FF]/15 text-[#EEF1FB]",
  drafted: "border-[#FFC870]/45 bg-[#FFC870]/15 text-[#FFC870]",
  decided: "border-[#3DDBB5]/45 bg-[#3DDBB5]/15 text-[#3DDBB5]",
};

function formatDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function InboxPanel({
  comments,
  followers,
  selectedCommentId,
  onSelectComment,
  onCreateComment,
  loading,
  creating,
  error,
}: InboxPanelProps) {
  const [formOpen, setFormOpen] = useState(false);
  const [followerHandle, setFollowerHandle] = useState("");
  const [platform, setPlatform] = useState("instagram");
  const [text, setText] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const activeHandle = followerHandle || followers[0]?.handle || "";

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (!activeHandle) {
      setFormError("Select a follower.");
      return;
    }
    if (!text.trim()) {
      setFormError("Comment text cannot be empty.");
      return;
    }
    try {
      await onCreateComment({
        follower_handle: activeHandle,
        platform,
        text: text.trim(),
      });
      setText("");
      setFormOpen(false);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to create comment.");
    }
  }

  return (
    <section className="flex flex-col overflow-hidden rounded-[18px] border border-[#26334F] bg-[#131A2E] shadow-xl min-[900px]:h-full min-[900px]:min-h-0">
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-[#26334F] px-4 py-3.5">
        <div>
          <h2 className="font-display text-base font-semibold text-[#EEF1FB]">Inbox</h2>
          <p className="text-[13px] uppercase tracking-wider text-[#A3AEC9]">
            {loading ? "Loading..." : `${comments.length} items`}
          </p>
        </div>
        <button
          type="button"
          disabled={loading || creating || followers.length === 0}
          onClick={() => {
            setFormError(null);
            setFormOpen((v) => !v);
          }}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#7C83FF] px-3 py-1.5 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {formOpen ? <X className="h-4 w-4" /> : <MessageSquarePlus className="h-4 w-4" />}
          {formOpen ? "Cancel" : "New"}
        </button>
      </div>

      {formOpen && (
        <form onSubmit={handleSubmit} className="space-y-2.5 border-b border-[#26334F] bg-[#0B1020]/70 p-3.5">
          <div className="space-y-2">
            <select
              aria-label="Follower"
              value={activeHandle}
              disabled={creating}
              onChange={(e) => setFollowerHandle(e.target.value)}
              className="w-full rounded-xl border border-[#26334F] bg-[#131A2E] px-3 py-2 text-sm text-[#EEF1FB] outline-none focus:border-[#7C83FF]"
            >
              {followers.map((f) => (
                <option key={f.id} value={f.handle}>
                  {f.display_name} ({f.handle})
                </option>
              ))}
            </select>
            <select
              aria-label="Platform"
              value={platform}
              disabled={creating}
              onChange={(e) => setPlatform(e.target.value)}
              className="w-full rounded-xl border border-[#26334F] bg-[#131A2E] px-3 py-2 text-sm text-[#EEF1FB] outline-none focus:border-[#7C83FF]"
            >
              <option value="instagram">Instagram</option>
              <option value="instagram_dm">Instagram DM</option>
              <option value="x">X</option>
              <option value="tiktok">TikTok</option>
              <option value="youtube">YouTube</option>
            </select>
          </div>
          <textarea
            rows={3}
            maxLength={2000}
            value={text}
            disabled={creating}
            onChange={(e) => setText(e.target.value)}
            placeholder="Type a new follower comment or DM..."
            className="w-full rounded-xl border border-[#26334F] bg-[#131A2E] px-3 py-2 text-sm text-[#EEF1FB] placeholder-[#A3AEC9]/60 outline-none focus:border-[#7C83FF]"
          />
          {formError && <p className="text-sm text-[#FFB4BD]">{formError}</p>}
          <button
            type="submit"
            disabled={creating}
            className="w-full rounded-xl bg-[#7C83FF] py-2 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {creating ? "Adding..." : "Add to Inbox"}
          </button>
        </form>
      )}

      {error && (
        <div className="m-3 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3 text-sm text-[#FFB4BD]">
          {error}
        </div>
      )}

      <div className="max-h-[480px] divide-y divide-[#26334F]/70 overflow-y-auto min-[900px]:max-h-none min-[900px]:min-h-0 min-[900px]:flex-1">
        {loading ? (
          <div className="space-y-3 p-3">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div key={idx} className="animate-pulse space-y-2 rounded-xl bg-[#0B1020]/50 p-3">
                <div className="h-3.5 w-28 rounded bg-[#26334F]" />
                <div className="h-3.5 w-full rounded bg-[#26334F]/80" />
                <div className="h-3.5 w-2/3 rounded bg-[#26334F]/60" />
              </div>
            ))}
          </div>
        ) : comments.length === 0 ? (
          <div className="p-6 text-center text-sm text-[#A3AEC9]">
            No comments in this brand inbox yet.
          </div>
        ) : (
          comments.map((c) => {
            const selected = c.comment_id === selectedCommentId;
            return (
              <button
                key={c.comment_id}
                type="button"
                onClick={() => onSelectComment(c.comment_id)}
                className={`w-full px-4 py-4 text-left transition ${
                  selected
                    ? "bg-[#7C83FF]/15 ring-1 ring-inset ring-[#7C83FF]/50"
                    : "hover:bg-[#1A233D]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0 truncate text-sm font-semibold text-[#EEF1FB]">
                    {c.follower?.display_name ?? "Follower"}
                  </div>
                  <span
                    className={`shrink-0 rounded-full border px-2 py-0.5 text-[13px] font-semibold uppercase ${
                      STATUS_STYLES[c.status] ?? "border-[#26334F] bg-[#0B1020] text-[#A3AEC9]"
                    }`}
                  >
                    {c.status}
                  </span>
                </div>
                <p className="mt-2 break-words text-sm leading-relaxed text-[#A3AEC9]">
                  {c.text}
                </p>
                <div className="mt-2 flex items-center justify-between text-[13px] uppercase tracking-wide text-[#A3AEC9]">
                  <span>{c.platform}</span>
                  <span>{formatDate(c.created_at)}</span>
                </div>
              </button>
            );
          })
        )}
      </div>
    </section>
  );
}
