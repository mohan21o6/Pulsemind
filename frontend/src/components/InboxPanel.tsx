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
  new: "border-[#7C3AED]/30 bg-[#EDE9FE] text-[#7C3AED]",
  drafted: "border-[#F59E0B]/40 bg-[#FEF3C7] text-[#B45309]",
  decided: "border-[#16A34A]/35 bg-[#DCFCE7] text-[#16A34A]",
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
    <section className="flex h-full min-h-0 flex-col overflow-hidden rounded-[18px] border border-[#E5E7EB] bg-[#F8F9FC] shadow-sm">
      <div className="flex flex-none items-center justify-between gap-2 border-b border-[#E5E7EB] bg-[#F8F9FC] px-4 py-3">
        <div>
          <h2 className="font-display text-base font-semibold text-[#111827]">Inbox</h2>
          <p className="text-[13px] uppercase tracking-wider text-[#64748B]">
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
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-[#7C3AED] px-3 py-1.5 text-sm font-semibold text-[#FFFFFF] transition hover:bg-[#6D28D9] disabled:cursor-not-allowed disabled:opacity-50 md:min-h-0"
        >
          {formOpen ? <X className="h-4 w-4" /> : <MessageSquarePlus className="h-4 w-4" />}
          {formOpen ? "Cancel" : "+ New"}
        </button>
      </div>

      <div className="thin-scrollbar flex-1 min-h-0 overflow-y-auto">

      {formOpen && (
        <form onSubmit={handleSubmit} className="space-y-2.5 border-b border-[#E5E7EB] bg-[#FFFFFF] p-3.5">
          <div className="space-y-2">
            <select
              aria-label="Follower"
              value={activeHandle}
              disabled={creating}
              onChange={(e) => setFollowerHandle(e.target.value)}
              className="w-full rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm text-[#111827] outline-none focus:border-[#7C3AED]"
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
              className="w-full rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm text-[#111827] outline-none focus:border-[#7C3AED]"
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
            className="w-full rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] px-3 py-2 text-sm text-[#111827] placeholder-[#64748B]/70 outline-none focus:border-[#7C3AED]"
          />
          {formError && <p className="text-sm text-[#DC2626]">{formError}</p>}
          <button
            type="submit"
            disabled={creating}
            className="w-full rounded-xl bg-[#7C3AED] py-2 text-sm font-semibold text-[#FFFFFF] transition hover:bg-[#6D28D9] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {creating ? "Adding..." : "Add to Inbox"}
          </button>
        </form>
      )}

      {error && (
        <div className="m-3 rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] p-3 text-sm text-[#DC2626]">
          {error}
        </div>
      )}

      <div className="divide-y divide-[#E5E7EB]">
        {loading ? (
          <div className="space-y-3 p-3">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div key={idx} className="animate-pulse space-y-2 rounded-xl bg-[#FFFFFF] p-3">
                <div className="h-3.5 w-28 rounded bg-[#E5E7EB]" />
                <div className="h-3.5 w-full rounded bg-[#E5E7EB]/80" />
                <div className="h-3.5 w-2/3 rounded bg-[#E5E7EB]/60" />
              </div>
            ))}
          </div>
        ) : comments.length === 0 ? (
          <div className="p-6 text-center text-sm text-[#64748B]">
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
                className={`min-h-[44px] w-full p-4 text-left transition ${
                  selected
                    ? "bg-[#EDE9FE] ring-1 ring-inset ring-[#7C3AED]/40"
                    : "hover:bg-[#FFFFFF]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0 truncate text-sm font-semibold text-[#111827]">
                    {c.follower?.display_name ?? "Follower"}
                  </div>
                  <span
                    className={`shrink-0 rounded-full border px-2 py-0.5 text-[13px] font-semibold uppercase ${
                      STATUS_STYLES[c.status] ?? "border-[#E5E7EB] bg-[#FFFFFF] text-[#64748B]"
                    }`}
                  >
                    {c.status}
                  </span>
                </div>
                <p className="mt-2 line-clamp-2 break-words text-sm leading-relaxed text-[#64748B]">
                  {c.text}
                </p>
                <div className="mt-2 flex items-center justify-between text-[13px] uppercase tracking-wide text-[#64748B]">
                  <span>{c.platform}</span>
                  <span>{formatDate(c.created_at)}</span>
                </div>
              </button>
            );
          })
        )}
      </div>
      </div>
    </section>
  );
}
