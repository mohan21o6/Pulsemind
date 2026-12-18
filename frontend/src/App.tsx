import { BarChart3, CheckCircle2, Inbox, MessageSquare, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  compareCommentDrafts,
  createComment,
  fetchBrands,
  fetchExperimentStatus,
  fetchFollowers,
  fetchInbox,
  fetchLatestExperiment,
  fetchLedgerStats,
  fetchVoiceLessons,
  fetchVoiceStats,
  resetDemoData,
  searchBrandMemory,
  startExperiment,
  submitDraftDecision,
} from "./api";
import { ExperimentPanel } from "./components/ExperimentPanel";
import { InboxPanel } from "./components/InboxPanel";
import { LearningCurvePanel } from "./components/LearningCurvePanel";
import { MemoryExplorer } from "./components/MemoryExplorer";
import { ReplyStudio } from "./components/ReplyStudio";
import { TopBar } from "./components/TopBar";
import { VoiceLessonsPanel } from "./components/VoiceLessonsPanel";
import type {
  Brand,
  CompareResponse,
  DecisionResponse,
  ExperimentStatusResponse,
  Follower,
  FollowerReaction,
  InboxComment,
  LedgerStatsResponse,
  MemoryItem,
  VoiceLessonsResponse,
  VoiceStatsResponse,
} from "./types";

export default function App() {
  const [brands, setBrands] = useState<Brand[]>([]);
  const [selectedBrandId, setSelectedBrandId] = useState<string>("");
  const activeBrandRef = useRef<string>("");

  // Brand-scoped state (cleared on every brand switch)
  const [followers, setFollowers] = useState<Follower[]>([]);
  const [comments, setComments] = useState<InboxComment[]>([]);
  const [selectedCommentId, setSelectedCommentId] = useState<string | null>(null);
  const [inboxLoading, setInboxLoading] = useState(false);
  const [inboxError, setInboxError] = useState<string | null>(null);
  const [creatingComment, setCreatingComment] = useState(false);

  const [compareData, setCompareData] = useState<CompareResponse | null>(null);
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState<string | null>(null);

  const [submittingDecision, setSubmittingDecision] = useState(false);
  const [decisionError, setDecisionError] = useState<string | null>(null);
  const [lastDecision, setLastDecision] = useState<DecisionResponse | null>(null);

  const [stats, setStats] = useState<LedgerStatsResponse | null>(null);
  const [voiceStats, setVoiceStats] = useState<VoiceStatsResponse | null>(null);
  const [voiceLessons, setVoiceLessons] = useState<VoiceLessonsResponse | null>(null);
  const [voiceLessonsLoading, setVoiceLessonsLoading] = useState(false);
  const [statsLoading, setStatsLoading] = useState(false);
  const [statsError, setStatsError] = useState<string | null>(null);

  const [memoryQuery, setMemoryQuery] = useState("");
  const [memoryResults, setMemoryResults] = useState<MemoryItem[]>([]);
  const [memorySearched, setMemorySearched] = useState(false);
  const [memorySearching, setMemorySearching] = useState(false);
  const [memoryError, setMemoryError] = useState<string | null>(null);

  const [experiment, setExperiment] = useState<ExperimentStatusResponse | null>(null);
  const [experimentStarting, setExperimentStarting] = useState(false);
  const [experimentError, setExperimentError] = useState<string | null>(null);
  const [resettingDemo, setResettingDemo] = useState(false);

  const [toast, setToast] = useState<string | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);
  const [insightsOpen, setInsightsOpen] = useState(false);
  const [mobileTab, setMobileTab] = useState<"inbox" | "studio" | "insights">("studio");

  useEffect(() => {
    if (!insightsOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setInsightsOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [insightsOpen]);

  const showToast = useCallback((message: string) => {
    setToast(message);
    window.setTimeout(() => {
      setToast((prev) => (prev === message ? null : prev));
    }, 3500);
  }, []);

  const loadBrandData = useCallback(async (brandId: string, preserveSelection = false) => {
    activeBrandRef.current = brandId;
    setInboxLoading(true);
    setStatsLoading(true);
    setVoiceLessonsLoading(true);
    setInboxError(null);
    setStatsError(null);

    try {
      const [inboxRes, followersRes, statsRes, latestExp, vStats, vLessons] = await Promise.all([
        fetchInbox(brandId),
        fetchFollowers(brandId),
        fetchLedgerStats(brandId),
        fetchLatestExperiment(brandId).catch(() => null),
        fetchVoiceStats(brandId).catch(() => null),
        fetchVoiceLessons(brandId).catch(() => null),
      ]);
      if (activeBrandRef.current !== brandId) return;

      setComments(inboxRes.comments);
      setFollowers(followersRes);
      setStats(statsRes);
      setVoiceStats(vStats);
      setVoiceLessons(vLessons);
      setExperiment((prev) => prev ?? latestExp);
      setSelectedCommentId((prev) => {
        if (preserveSelection && prev && inboxRes.comments.some((c) => c.comment_id === prev)) {
          return prev;
        }
        return inboxRes.comments[0]?.comment_id ?? null;
      });
    } catch (err) {
      if (activeBrandRef.current !== brandId) return;
      const msg = err instanceof Error ? err.message : "Failed to load brand workspace.";
      setInboxError(msg);
      setStatsError(msg);
    } finally {
      if (activeBrandRef.current === brandId) {
        setInboxLoading(false);
        setStatsLoading(false);
        setVoiceLessonsLoading(false);
      }
    }
  }, []);

  const handleSelectBrand = useCallback(
    (brandId: string) => {
      // Strictly clear all brand-scoped state before loading the next tenant
      activeBrandRef.current = brandId;
      setSelectedBrandId(brandId);
      setFollowers([]);
      setComments([]);
      setSelectedCommentId(null);
      setInboxError(null);
      setCompareData(null);
      setCompareError(null);
      setDecisionError(null);
      setLastDecision(null);
      setStats(null);
      setVoiceStats(null);
      setVoiceLessons(null);
      setStatsError(null);
      setMemoryQuery("");
      setMemoryResults([]);
      setMemorySearched(false);
      setMemoryError(null);
      setExperiment(null);
      setExperimentError(null);
      setToast(null);
      void loadBrandData(brandId, false);
    },
    [loadBrandData]
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const list = await fetchBrands();
        if (cancelled) return;
        setBrands(list);
        const preferred = list.find((b) => b.id === "urbanthread")?.id ?? list[0]?.id ?? "";
        if (preferred) {
          handleSelectBrand(preferred);
        }
      } catch (err) {
        if (!cancelled) {
          setBootError(err instanceof Error ? err.message : "Cannot connect to backend.");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [handleSelectBrand]);

  const selectedComment =
    comments.find((c) => c.comment_id === selectedCommentId) ?? null;

  const handleSelectComment = (commentId: string) => {
    setSelectedCommentId(commentId);
    setCompareData(null);
    setCompareError(null);
    setDecisionError(null);
    setLastDecision(null);
    setMobileTab("studio");
  };

  const handleCreateComment = async (payload: {
    follower_handle: string;
    text: string;
    platform: string;
  }) => {
    const brandId = selectedBrandId;
    setCreatingComment(true);
    try {
      const created = await createComment(brandId, payload);
      if (activeBrandRef.current !== brandId) return;
      setComments((prev) => [created, ...prev]);
      setSelectedCommentId(created.comment_id);
      setCompareData(null);
      setCompareError(null);
      setDecisionError(null);
      setLastDecision(null);
    } finally {
      if (activeBrandRef.current === brandId) {
        setCreatingComment(false);
      }
    }
  };

  const handleCompare = async (commentId: string) => {
    const brandId = selectedBrandId;
    setComparing(true);
    setCompareError(null);
    setDecisionError(null);
    setLastDecision(null);
    try {
      const res = await compareCommentDrafts(commentId);
      if (activeBrandRef.current !== brandId) return;
      setCompareData(res);
      await loadBrandData(brandId, true);
    } catch (err) {
      if (activeBrandRef.current === brandId) {
        setCompareError(err instanceof Error ? err.message : "Compare failed.");
      }
    } finally {
      if (activeBrandRef.current === brandId) {
        setComparing(false);
      }
    }
  };

  const handleSubmitDecision = async (
    draftId: number,
    payload: {
      decision: "approved" | "edited" | "rejected";
      final_text?: string;
      follower_reaction: FollowerReaction;
    }
  ) => {
    const brandId = selectedBrandId;
    setSubmittingDecision(true);
    setDecisionError(null);
    try {
      const res = await submitDraftDecision(draftId, payload);
      if (activeBrandRef.current !== brandId) return;
      setLastDecision(res);
      showToast(
        res.memory_unavailable
          ? "Decision saved (Hindsight unavailable to retain)"
          : "Outcome saved to Hindsight memory"
      );
      await loadBrandData(brandId, true);
    } catch (err) {
      if (activeBrandRef.current === brandId) {
        setDecisionError(err instanceof Error ? err.message : "Decision failed.");
      }
    } finally {
      if (activeBrandRef.current === brandId) {
        setSubmittingDecision(false);
      }
    }
  };

  const handleMemorySearch = async (query: string) => {
    const brandId = selectedBrandId;
    setMemorySearching(true);
    setMemoryError(null);
    try {
      const res = await searchBrandMemory(brandId, query);
      if (activeBrandRef.current !== brandId) return;
      setMemoryResults(res.results);
      setMemorySearched(true);
    } catch (err) {
      if (activeBrandRef.current === brandId) {
        setMemoryError(err instanceof Error ? err.message : "Memory search failed.");
      }
    } finally {
      if (activeBrandRef.current === brandId) {
        setMemorySearching(false);
      }
    }
  };

  const handleStartExperiment = async (quickMode: boolean) => {
    const brandId = selectedBrandId;
    setExperimentStarting(true);
    setExperimentError(null);
    try {
      const started = await startExperiment(brandId, { quick_mode: quickMode });
      if (activeBrandRef.current !== brandId) return;
      const initial = await fetchExperimentStatus(started.run_id);
      if (activeBrandRef.current !== brandId) return;
      setExperiment(initial);
    } catch (err) {
      if (activeBrandRef.current === brandId) {
        setExperimentError(err instanceof Error ? err.message : "Failed to start experiment.");
      }
    } finally {
      if (activeBrandRef.current === brandId) {
        setExperimentStarting(false);
      }
    }
  };

  useEffect(() => {
    if (!experiment) return;
    if (experiment.status !== "queued" && experiment.status !== "running") return;

    const runId = experiment.run_id;
    const brandId = experiment.brand_id;
    const timer = window.setInterval(async () => {
      try {
        const latest = await fetchExperimentStatus(runId);
        if (activeBrandRef.current !== brandId) return;
        setExperiment(latest);
      } catch (err) {
        if (activeBrandRef.current === brandId) {
          setExperimentError(err instanceof Error ? err.message : "Failed to poll experiment.");
        }
      }
    }, 2500);

    return () => window.clearInterval(timer);
  }, [experiment?.run_id, experiment?.status, experiment?.brand_id]);

  const handleResetDemo = async () => {
    setResettingDemo(true);
    setBootError(null);
    try {
      await resetDemoData();
      const list = await fetchBrands();
      setBrands(list);
      const nextBrand =
        list.find((b) => b.id === selectedBrandId)?.id ??
        list.find((b) => b.id === "urbanthread")?.id ??
        list[0]?.id ??
        "";
      if (nextBrand) {
        handleSelectBrand(nextBrand);
      }
      showToast("Demo banks & SQLite reset and backfilled");
    } catch (err) {
      setBootError(err instanceof Error ? err.message : "Demo reset failed.");
    } finally {
      setResettingDemo(false);
    }
  };

  const currentBrand = brands.find((b) => b.id === selectedBrandId) ?? null;

  const recalledCount =
    compareData?.memories_used.length ??
    selectedComment?.latest_draft?.memories_used.length ??
    null;

  const renderInsightsCard = (onClose?: () => void) => (
    <section className="flex h-full min-h-0 flex-col overflow-hidden rounded-[18px] border border-[#E5E7EB] bg-[#F8F9FC] shadow-sm">
      <div className="flex flex-none items-center justify-between gap-2 border-b border-[#E5E7EB] bg-[#F8F9FC] px-4 py-3">
        <div>
          <h2 className="font-display text-base font-semibold text-[#111827]">Insights</h2>
          <p className="text-[13px] uppercase tracking-wider text-[#64748B]">
            {currentBrand?.name ?? (selectedBrandId || "Workspace")}
          </p>
        </div>
        {onClose && (
          <button
            type="button"
            aria-label="Close insights drawer"
            onClick={onClose}
            className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] text-[#64748B] transition hover:text-[#111827]"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <div className="thin-scrollbar flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4">
        <LearningCurvePanel
          stats={stats}
          voiceStats={voiceStats}
          experiment={experiment}
          recalledCount={recalledCount}
          loading={statsLoading}
          error={statsError}
        />

        <VoiceLessonsPanel
          brandId={selectedBrandId}
          data={voiceLessons}
          loading={voiceLessonsLoading}
        />
      </div>
    </section>
  );

  return (
    <div className="app-bg-glow flex h-[100dvh] flex-col overflow-hidden text-[#111827]">
      <TopBar
        brands={brands}
        selectedBrandId={selectedBrandId}
        onSelectBrand={handleSelectBrand}
        onResetDemo={handleResetDemo}
        onOpenInsights={() => setInsightsOpen(true)}
        resetting={resettingDemo}
        disabled={comparing || submittingDecision}
      />

      {toast && (
        <div className="fixed bottom-20 right-4 z-50 flex items-center gap-2 rounded-xl border border-[#16A34A]/35 bg-[#FFFFFF] px-4 py-2.5 text-sm font-medium text-[#16A34A] shadow-lg md:bottom-5 md:right-5">
          <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
          <span>{toast}</span>
        </div>
      )}

      {bootError && (
        <div className="mx-4 mt-3 flex-none rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] px-4 py-2.5 text-sm text-[#DC2626]">
          {bootError}
        </div>
      )}

      <main className="min-h-0 flex-1 p-4">
        <div className="grid h-full min-h-0 grid-cols-1 items-stretch gap-4 md:grid-cols-[minmax(240px,280px)_minmax(0,1fr)] lg:grid-cols-[minmax(220px,260px)_minmax(0,1fr)_minmax(280px,320px)] xl:grid-cols-[minmax(260px,300px)_minmax(0,1fr)_minmax(300px,360px)]">
          {/* Left column: Inbox */}
          <div
            className={`h-full min-h-0 ${mobileTab === "inbox" ? "block" : "hidden"} md:block`}
          >
            <InboxPanel
              comments={comments}
              followers={followers}
              selectedCommentId={selectedCommentId}
              onSelectComment={handleSelectComment}
              onCreateComment={handleCreateComment}
              loading={inboxLoading}
              creating={creatingComment}
              error={inboxError}
            />
          </div>

          {/* Center column: Studio */}
          <div
            className={`h-full min-h-0 ${mobileTab === "studio" ? "block" : "hidden"} md:block`}
          >
            <section className="flex h-full min-h-0 flex-col overflow-hidden rounded-[18px] border border-[#E5E7EB] bg-[#FFFFFF] shadow-sm">
              <div className="flex flex-none flex-wrap items-center justify-between gap-2 border-b border-[#E5E7EB] bg-[#FFFFFF] px-4 py-3">
                <div className="flex min-w-0 flex-wrap items-center gap-2">
                  <h2 className="truncate font-display text-base font-semibold text-[#111827]">
                    {selectedComment?.follower?.display_name ?? "Reply Studio"}
                  </h2>
                  {selectedComment?.follower?.handle && (
                    <span className="truncate text-sm text-[#64748B]">
                      {selectedComment.follower.handle}
                    </span>
                  )}
                  {selectedComment && (
                    <span className="rounded-lg border border-[#E5E7EB] bg-[#F8F9FC] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#64748B]">
                      {selectedComment.platform}
                    </span>
                  )}
                </div>

                {currentBrand && (
                  <span className="shrink-0 rounded-full border border-[#7C3AED]/25 bg-[#EDE9FE] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#7C3AED]">
                    {currentBrand.name}
                  </span>
                )}
              </div>

              <div className="thin-scrollbar min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
                <ReplyStudio
                  comment={selectedComment}
                  compareData={compareData}
                  lastDecision={lastDecision}
                  comparing={comparing}
                  compareError={compareError}
                  submittingDecision={submittingDecision}
                  decisionError={decisionError}
                  onCompare={handleCompare}
                  onSubmitDecision={handleSubmitDecision}
                />

                <ExperimentPanel
                  brandId={selectedBrandId}
                  experiment={experiment}
                  starting={experimentStarting}
                  error={experimentError}
                  onStart={handleStartExperiment}
                />

                <MemoryExplorer
                  brandId={selectedBrandId}
                  query={memoryQuery}
                  onQueryChange={setMemoryQuery}
                  results={memoryResults}
                  hasSearched={memorySearched}
                  searching={memorySearching}
                  error={memoryError}
                  onSearch={handleMemorySearch}
                />
              </div>
            </section>
          </div>

          {/* Right column: Insights (Desktop >=1024px & Mobile <768px Insights tab) */}
          <div
            className={`h-full min-h-0 ${mobileTab === "insights" ? "block" : "hidden"} md:hidden lg:block`}
          >
            {renderInsightsCard()}
          </div>
        </div>
      </main>

      {/* Tablet (768-1023px) slide-over drawer for Insights */}
      {insightsOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Insights drawer"
          onClick={() => setInsightsOpen(false)}
          className="fixed inset-0 z-40 hidden justify-end bg-[#111827]/35 backdrop-blur-sm md:flex lg:hidden"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="h-full w-[360px] max-w-[90vw] p-4"
          >
            {renderInsightsCard(() => setInsightsOpen(false))}
          </div>
        </div>
      )}

      {/* Mobile (<768px) bottom tab bar */}
      <nav
        aria-label="Mobile sections"
        className="grid flex-none grid-cols-3 gap-2 border-t border-[#E5E7EB] bg-[#FFFFFF]/95 px-4 pt-2 pb-[max(8px,env(safe-area-inset-bottom))] md:hidden"
      >
        <button
          type="button"
          aria-pressed={mobileTab === "inbox"}
          onClick={() => setMobileTab("inbox")}
          className={`flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl text-sm font-semibold transition ${
            mobileTab === "inbox"
              ? "bg-[#7C3AED] text-[#FFFFFF]"
              : "border border-[#E5E7EB] bg-[#F8F9FC] text-[#64748B]"
          }`}
        >
          <Inbox className="h-4 w-4" />
          Inbox
        </button>
        <button
          type="button"
          aria-pressed={mobileTab === "studio"}
          onClick={() => setMobileTab("studio")}
          className={`flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl text-sm font-semibold transition ${
            mobileTab === "studio"
              ? "bg-[#7C3AED] text-[#FFFFFF]"
              : "border border-[#E5E7EB] bg-[#F8F9FC] text-[#64748B]"
          }`}
        >
          <MessageSquare className="h-4 w-4" />
          Studio
        </button>
        <button
          type="button"
          aria-pressed={mobileTab === "insights"}
          onClick={() => setMobileTab("insights")}
          className={`flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl text-sm font-semibold transition ${
            mobileTab === "insights"
              ? "bg-[#7C3AED] text-[#FFFFFF]"
              : "border border-[#E5E7EB] bg-[#F8F9FC] text-[#64748B]"
          }`}
        >
          <BarChart3 className="h-4 w-4" />
          Insights
        </button>
      </nav>
    </div>
  );
}
