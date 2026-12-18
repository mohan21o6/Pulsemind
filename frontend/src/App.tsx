import { CheckCircle2 } from "lucide-react";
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

  const recalledCount =
    compareData?.memories_used.length ??
    selectedComment?.latest_draft?.memories_used.length ??
    null;

  return (
    <div className="app-bg-glow min-h-screen overflow-x-hidden text-[#EEF1FB] min-[900px]:flex min-[900px]:h-screen min-[900px]:flex-col min-[900px]:overflow-hidden">
      <div className="shrink-0">
        <TopBar
          brands={brands}
          selectedBrandId={selectedBrandId}
          onSelectBrand={handleSelectBrand}
          onResetDemo={handleResetDemo}
          resetting={resettingDemo}
          disabled={comparing || submittingDecision}
        />
      </div>

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-xl border border-[#3DDBB5]/50 bg-[#131A2E] px-4 py-2.5 text-sm font-medium text-[#3DDBB5] shadow-2xl">
          <CheckCircle2 className="h-4 w-4 text-[#3DDBB5]" />
          <span>{toast}</span>
        </div>
      )}

      <main className="mx-auto flex w-full max-w-[1520px] flex-col gap-5 px-4 py-5 sm:px-6 min-[900px]:min-h-0 min-[900px]:flex-1">
        {bootError && (
          <div className="shrink-0 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-4 text-sm text-[#FFB4BD]">
            {bootError}
          </div>
        )}

        <div className="grid grid-cols-1 gap-5 min-[900px]:min-h-0 min-[900px]:flex-1 min-[900px]:grid-cols-[280px_minmax(0,1fr)_320px]">
          {/* Left column: Inbox (280px on >=900px, full height, internal scroll) */}
          <div className="min-w-0 min-[900px]:h-full min-[900px]:min-h-0">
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

          {/* Middle column: Reply Studio + Experiment + Memory Explorer (independent scroll on >=900px) */}
          <div className="min-w-0 space-y-5 min-[900px]:h-full min-[900px]:min-h-0 min-[900px]:overflow-y-auto min-[900px]:pr-1">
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

          {/* Right column: KPI tiles + learning curve + growing Voice Lessons (320px on >=900px) */}
          <div className="flex min-w-0 flex-col gap-5 min-[900px]:h-full min-[900px]:min-h-0">
            <div className="shrink-0">
              <LearningCurvePanel
                stats={stats}
                voiceStats={voiceStats}
                experiment={experiment}
                recalledCount={recalledCount}
                loading={statsLoading}
                error={statsError}
              />
            </div>

            <div className="min-w-0 min-[900px]:flex min-[900px]:min-h-0 min-[900px]:flex-1 min-[900px]:flex-col">
              <VoiceLessonsPanel
                brandId={selectedBrandId}
                data={voiceLessons}
                loading={voiceLessonsLoading}
              />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
