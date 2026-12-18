import { TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type {
  ExperimentStatusResponse,
  LedgerStatsResponse,
  VoiceStatsResponse,
} from "../types";

interface LearningCurvePanelProps {
  stats: LedgerStatsResponse | null;
  voiceStats: VoiceStatsResponse | null;
  experiment: ExperimentStatusResponse | null;
  recalledCount: number | null;
  loading: boolean;
  error: string | null;
}

export function LearningCurvePanel({
  stats,
  voiceStats,
  experiment,
  recalledCount,
  loading,
  error,
}: LearningCurvePanelProps) {
  const hasWithMemoryDecisions = (stats?.with_memory.decided ?? 0) > 0;
  const lineData = (stats?.batches ?? []).map((b) => ({
    label: `B${b.batch}`,
    approvalPct: Math.round(b.approval_rate * 100),
    editPct: Math.round(b.edit_rate * 100),
    count: b.count,
  }));

  const barData = stats
    ? [
        {
          mode: "No Mem",
          approvalPct: Math.round(stats.without_memory.approval_rate * 100),
          editPct: Math.round(stats.without_memory.edit_rate * 100),
        },
        {
          mode: "Memory",
          approvalPct: Math.round(stats.with_memory.approval_rate * 100),
          editPct: Math.round(stats.with_memory.edit_rate * 100),
        },
      ]
    : [];

  // Real edit-rate trend from human batches (last minus first), or null if < 2 batches
  const humanBatches = voiceStats?.human.all.batches ?? [];
  let editTrendText = "—";
  if (humanBatches.length >= 2) {
    const first = humanBatches[0].edit_rate;
    const last = humanBatches[humanBatches.length - 1].edit_rate;
    const deltaPct = Math.round((last - first) * 100);
    editTrendText = `${deltaPct > 0 ? "+" : ""}${deltaPct}%`;
  } else if (voiceStats && voiceStats.human.all.decided > 0) {
    editTrendText = `${Math.round(voiceStats.human.all.edit_rate * 100)}%`;
  }

  return (
    <div className="flex-none space-y-4">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <TrendingUp className="h-4 w-4 text-[#16A34A]" />
          <h2 className="font-display text-base font-semibold text-[#111827]">
            Learning Metrics
          </h2>
        </div>
        <p className="text-[13px] font-semibold uppercase tracking-wider text-[#7C3AED]">
          Source: {stats?.source ?? "human"} decisions
        </p>
      </div>

      {/* Three real-data KPI tiles */}
      <div className="grid grid-cols-3 gap-2">
        <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-2.5">
          <p className="text-[13px] font-semibold uppercase tracking-wide text-[#64748B]">
            Recalled
          </p>
          <p className="mt-1 font-display text-lg font-bold text-[#7C3AED]">
            {recalledCount !== null ? recalledCount : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-2.5">
          <p className="text-[13px] font-semibold uppercase tracking-wide text-[#64748B]">
            Lessons
          </p>
          <p className="mt-1 font-display text-lg font-bold text-[#16A34A]">
            {voiceStats ? voiceStats.total_lessons_learned : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-2.5">
          <p className="text-[13px] font-semibold uppercase tracking-wide text-[#64748B]">
            Edit Trend
          </p>
          <p className="mt-1 font-display text-lg font-bold text-[#F59E0B]">
            {editTrendText}
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] p-3 text-sm text-[#DC2626]">
          {error}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          <div className="h-44 animate-pulse rounded-xl bg-[#FFFFFF]" />
          <div className="h-44 animate-pulse rounded-xl bg-[#FFFFFF]" />
        </div>
      ) : !stats || lineData.length === 0 || !hasWithMemoryDecisions ? (
        <div className="space-y-3">
          {lineData.length >= 2 && (
            <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-3">
              <h3 className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
                Approval Rate / Batch (5)
              </h3>
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={lineData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis
                      dataKey="label"
                      stroke="#64748B"
                      fontSize={12}
                      label={{ value: "Batch", position: "insideBottom", offset: -2, fill: "#64748B", fontSize: 11 }}
                    />
                    <YAxis
                      domain={[0, 100]}
                      stroke="#64748B"
                      fontSize={12}
                      unit="%"
                      label={{ value: "Rate", angle: -90, position: "insideLeft", fill: "#64748B", fontSize: 11 }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#FFFFFF",
                        borderColor: "#E5E7EB",
                        color: "#111827",
                        fontSize: "13px",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "12px" }} />
                    <Line
                      type="monotone"
                      dataKey="approvalPct"
                      name="Approval %"
                      stroke="#16A34A"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-dashed border-[#E5E7EB] bg-[#FFFFFF] p-4 text-center">
            <p className="text-sm font-semibold text-[#111827]">
              Make more decisions to see the curve
            </p>
            <p className="mt-1 text-sm text-[#64748B]">
              No with-memory human decisions recorded for this brand yet.
            </p>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-3">
            <h3 className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
              Approval Rate / Batch (5)
            </h3>
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={lineData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="label" stroke="#64748B" fontSize={12} />
                  <YAxis domain={[0, 100]} stroke="#64748B" fontSize={12} unit="%" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#E5E7EB",
                      color: "#111827",
                      fontSize: "13px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Line
                    type="monotone"
                    dataKey="approvalPct"
                    name="Approval %"
                    stroke="#16A34A"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="editPct"
                    name="Edit %"
                    stroke="#F59E0B"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-3">
            <h3 className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
              No Memory vs Memory (%)
            </h3>
            <div className="h-40">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="mode" stroke="#64748B" fontSize={12} />
                  <YAxis domain={[0, 100]} stroke="#64748B" fontSize={12} unit="%" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#E5E7EB",
                      color: "#111827",
                      fontSize: "13px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar dataKey="approvalPct" name="Approval %" fill="#16A34A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="editPct" name="Edit %" fill="#7C3AED" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Edit Distance & Edit Rate Over Time */}
      {!loading && (
        <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-3">
          <div className="mb-2 space-y-1">
            <h3 className="text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
              Edit Distance &amp; Edit Rate
            </h3>
            {experiment?.results?.rounds?.length ? (
              <span className="inline-block rounded-full border border-[#F59E0B]/40 bg-[#FEF3C7] px-2.5 py-0.5 text-[13px] font-semibold text-[#B45309]">
                Simulated reviewer, synthetic data
              </span>
            ) : (
              <p className="text-[13px] text-[#64748B]">
                Human lessons: {voiceStats?.human.lessons_learned ?? 0}
              </p>
            )}
          </div>

          {experiment?.results?.rounds && experiment.results.rounds.length >= 2 ? (
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={experiment.results.rounds.map((r) => ({
                    round: `R${r.round}`,
                    armAEditDist: r.arm_a.avg_edit_distance ?? null,
                    armBEditDist: r.arm_b.avg_edit_distance ?? null,
                    armAEditRate: Math.round(r.arm_a.edit_rate * 100),
                    armBEditRate: Math.round(r.arm_b.edit_rate * 100),
                  }))}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="round" stroke="#64748B" fontSize={12} />
                  <YAxis yAxisId="dist" domain={[0, 1]} stroke="#7C3AED" fontSize={12} />
                  <YAxis
                    yAxisId="rate"
                    orientation="right"
                    domain={[0, 100]}
                    stroke="#F59E0B"
                    fontSize={12}
                    unit="%"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#E5E7EB",
                      color: "#111827",
                      fontSize: "13px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                  <Line
                    yAxisId="dist"
                    connectNulls
                    type="monotone"
                    dataKey="armAEditDist"
                    name="A Dist"
                    stroke="#64748B"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                  <Line
                    yAxisId="dist"
                    connectNulls
                    type="monotone"
                    dataKey="armBEditDist"
                    name="B Dist"
                    stroke="#16A34A"
                    strokeWidth={2.5}
                    dot={{ r: 3 }}
                  />
                  <Line
                    yAxisId="rate"
                    type="monotone"
                    dataKey="armAEditRate"
                    name="A Edit%"
                    stroke="#94A3B8"
                    strokeDasharray="4 4"
                    strokeWidth={1.5}
                    dot={false}
                  />
                  <Line
                    yAxisId="rate"
                    type="monotone"
                    dataKey="armBEditRate"
                    name="B Edit%"
                    stroke="#F59E0B"
                    strokeDasharray="4 4"
                    strokeWidth={1.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : voiceStats &&
            voiceStats.human.all.batches.some((b) => b.avg_edit_distance !== null) &&
            voiceStats.human.all.batches.length >= 2 ? (
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={voiceStats.human.all.batches.map((b) => ({
                    batch: `B${b.batch}`,
                    avgEditDist: b.avg_edit_distance,
                    editPct: Math.round(b.edit_rate * 100),
                  }))}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="batch" stroke="#64748B" fontSize={12} />
                  <YAxis yAxisId="dist" domain={[0, 1]} stroke="#7C3AED" fontSize={12} />
                  <YAxis
                    yAxisId="rate"
                    orientation="right"
                    domain={[0, 100]}
                    stroke="#F59E0B"
                    fontSize={12}
                    unit="%"
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#E5E7EB",
                      color: "#111827",
                      fontSize: "13px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                  <Line
                    yAxisId="dist"
                    connectNulls
                    type="monotone"
                    dataKey="avgEditDist"
                    name="Avg Edit Dist"
                    stroke="#7C3AED"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                  <Line
                    yAxisId="rate"
                    type="monotone"
                    dataKey="editPct"
                    name="Edit %"
                    stroke="#F59E0B"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-28 items-center justify-center text-center text-sm text-[#64748B]">
              Not enough edited drafts yet.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
