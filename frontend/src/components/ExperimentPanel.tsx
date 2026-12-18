import { AlertTriangle, ChevronDown, ChevronRight, FlaskConical, Play } from "lucide-react";
import { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ExperimentStatusResponse } from "../types";

interface ExperimentPanelProps {
  brandId: string;
  experiment: ExperimentStatusResponse | null;
  starting: boolean;
  error: string | null;
  onStart: (quickMode: boolean) => Promise<void>;
}

function formatModelCounts(counts?: Record<string, number>): string {
  if (!counts) return "—";
  const entries = Object.entries(counts);
  if (entries.length === 0) return "—";
  return entries.map(([model, count]) => `${model}: ${count}`).join(", ");
}

export function ExperimentPanel({
  brandId,
  experiment,
  starting,
  error,
  onStart,
}: ExperimentPanelProps) {
  const [open, setOpen] = useState(false);
  const [quickMode, setQuickMode] = useState(true);
  const isRunning =
    experiment?.status === "queued" || experiment?.status === "running";
  const progressTotal = experiment?.progress_total || 1;
  const progressPct = experiment
    ? Math.min(100, Math.round((experiment.progress_current / progressTotal) * 100))
    : 0;

  const rounds = experiment?.results?.rounds ?? [];
  const chartData = rounds.map((r) => ({
    round: `R${r.round}`,
    armA: Math.round(r.arm_a.approval_rate * 100),
    armB: Math.round(r.arm_b.approval_rate * 100),
  }));

  const heldOutA = experiment?.results?.held_out?.arm_a;
  const heldOutB = experiment?.results?.held_out?.arm_b;
  const caveats = experiment?.caveats ?? experiment?.results?.caveats ?? [];

  return (
    <section className="overflow-hidden rounded-[18px] border border-[#26334F] bg-[#131A2E] shadow-xl">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full flex-wrap items-center justify-between gap-2 px-5 py-3.5 text-left transition hover:bg-[#1A233D]"
      >
        <div className="flex flex-wrap items-center gap-2.5">
          {open ? (
            <ChevronDown className="h-4 w-4 text-[#A3AEC9]" />
          ) : (
            <ChevronRight className="h-4 w-4 text-[#A3AEC9]" />
          )}
          <FlaskConical className="h-4 w-4 text-[#7C83FF]" />
          <h2 className="font-display text-base font-semibold text-[#EEF1FB]">
            Learning Experiment
          </h2>
          <span className="rounded-full border border-[#FFC870]/45 bg-[#FFC870]/10 px-2.5 py-0.5 text-[13px] font-semibold text-[#FFC870]">
            Simulated reviewer, synthetic data
          </span>
        </div>
        <span className="text-[13px] uppercase tracking-wider text-[#A3AEC9]">
          {experiment
            ? `Run ${experiment.run_id} (${experiment.status})`
            : open
            ? "Collapse"
            : "Expand A/B runner"}
        </span>
      </button>

      {open && (
        <div className="border-t border-[#26334F] p-5">
          <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
            <p className="text-sm text-[#A3AEC9]">
              Two-arm A/B run on <code>{brandId || "—"}</code>: Arm A (no memory) vs Arm B
              (isolated Hindsight bank learning from outcomes only).
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-[#EEF1FB]">
                <input
                  type="checkbox"
                  checked={quickMode}
                  disabled={starting || isRunning}
                  onChange={(e) => setQuickMode(e.target.checked)}
                  className="h-4 w-4 rounded border-[#26334F] bg-[#0B1020] text-[#7C83FF] focus:ring-[#7C83FF]"
                />
                Quick mode (2×3)
              </label>

              <button
                type="button"
                disabled={starting || isRunning || !brandId}
                onClick={() => onStart(quickMode)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#7C83FF] px-4 py-2 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Play className="h-4 w-4" />
                {starting ? "Starting..." : isRunning ? "Running..." : "Start Experiment"}
              </button>
            </div>
          </div>

      {experiment?.results?.mixed_models && (
        <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-[#FFC870]/45 bg-[#FFC870]/10 p-3.5 text-sm text-[#FFC870]">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p className="font-semibold">
              {experiment.results.fairness_warning || "MIXED MODELS - not a fair comparison"}
            </p>
            <p className="mt-0.5 text-sm opacity-90">
              Primary: <code>{experiment.results.primary_model}</code> · Fallback used:{" "}
              <code>{(experiment.results.non_primary_models_used ?? []).join(", ")}</code>
            </p>
          </div>
        </div>
      )}

      {error && (
        <div className="mb-4 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3.5 text-sm text-[#FFB4BD]">
          {error}
        </div>
      )}

      {experiment?.error && (
        <div className="mb-4 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3.5 text-sm text-[#FFB4BD]">
          Experiment failed: {experiment.error}
        </div>
      )}

      {experiment && (
        <div className="space-y-4">
          <div className="space-y-2 rounded-xl border border-[#26334F] bg-[#0B1020]/65 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <span className="font-medium text-[#EEF1FB]">
                Run <code>{experiment.run_id}</code> · Status:{" "}
                <span className="font-semibold uppercase text-[#3DDBB5]">
                  {experiment.status}
                </span>
                {experiment.current_round > 0 &&
                  ` · Round ${experiment.current_round}/${experiment.rounds_configured}`}
              </span>
              <span className="text-[#A3AEC9]">
                {experiment.progress_current}/{experiment.progress_total} ({progressPct}%)
                {typeof experiment.results?.runtime_seconds === "number" &&
                  ` · ${experiment.results.runtime_seconds}s`}
                {typeof experiment.results?.rate_limit_hits === "number" &&
                  ` · 429 hits: ${experiment.results.rate_limit_hits}`}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#26334F]">
              <div
                className="h-full rounded-full bg-gradient-to-r from-[#7C83FF] to-[#3DDBB5] transition-all duration-300"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>

          {chartData.length > 0 && (
            <div className="grid gap-4 lg:grid-cols-3">
              <div className="rounded-xl border border-[#26334F] bg-[#0B1020]/60 p-4 lg:col-span-2">
                <h3 className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
                  Simulated Approval Rate per Round
                </h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#26334F" />
                      <XAxis dataKey="round" stroke="#A3AEC9" fontSize={12} />
                      <YAxis domain={[0, 100]} stroke="#A3AEC9" fontSize={12} unit="%" />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#131A2E",
                          borderColor: "#26334F",
                          fontSize: "13px",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Line
                        type="monotone"
                        dataKey="armA"
                        name="Arm A (No Memory)"
                        stroke="#A3AEC9"
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="armB"
                        name="Arm B (With Hindsight Memory)"
                        stroke="#3DDBB5"
                        strokeWidth={2.5}
                        dot={{ r: 3 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="space-y-3 rounded-xl border border-[#26334F] bg-[#0B1020]/60 p-4 text-sm">
                <h3 className="text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
                  Held-Out ({experiment.results?.held_out?.size ?? 10})
                </h3>

                <div className="rounded-xl border border-[#26334F] bg-[#131A2E] p-3">
                  <p className="font-semibold text-[#A3AEC9]">Arm A (No Memory)</p>
                  <p className="mt-1 text-[#A3AEC9]">
                    Before:{" "}
                    {heldOutA?.before
                      ? `${Math.round(heldOutA.before.approval_rate * 100)}% app · ${Math.round(heldOutA.before.edit_rate * 100)}% edit${typeof heldOutA.before.avg_edit_distance === "number" ? ` · d=${heldOutA.before.avg_edit_distance.toFixed(2)}` : ""}`
                      : "—"}
                  </p>
                  <p className="text-[#A3AEC9]">
                    After:{" "}
                    {heldOutA?.after
                      ? `${Math.round(heldOutA.after.approval_rate * 100)}% app · ${Math.round(heldOutA.after.edit_rate * 100)}% edit${typeof heldOutA.after.avg_edit_distance === "number" ? ` · d=${heldOutA.after.avg_edit_distance.toFixed(2)}` : ""}`
                      : "Pending..."}
                  </p>
                </div>

                <div className="rounded-xl border border-[#3DDBB5]/50 bg-[#131A2E] p-3">
                  <p className="font-semibold text-[#3DDBB5]">Arm B (With Memory)</p>
                  <p className="mt-1 text-[#EEF1FB]">
                    Before:{" "}
                    {heldOutB?.before
                      ? `${Math.round(heldOutB.before.approval_rate * 100)}% app · ${Math.round(heldOutB.before.edit_rate * 100)}% edit${typeof heldOutB.before.avg_edit_distance === "number" ? ` · d=${heldOutB.before.avg_edit_distance.toFixed(2)}` : ""}`
                      : "—"}
                  </p>
                  <p className="text-[#EEF1FB]">
                    After:{" "}
                    {heldOutB?.after
                      ? `${Math.round(heldOutB.after.approval_rate * 100)}% app · ${Math.round(heldOutB.after.edit_rate * 100)}% edit${typeof heldOutB.after.avg_edit_distance === "number" ? ` · d=${heldOutB.after.avg_edit_distance.toFixed(2)}` : ""}`
                      : "Pending..."}
                  </p>
                </div>
              </div>
            </div>
          )}

          {experiment.results?.model_usage && (
            <div className="grid gap-3 rounded-xl border border-[#26334F] bg-[#0B1020]/55 p-3.5 text-sm sm:grid-cols-2">
              <div>
                <p className="font-semibold text-[#EEF1FB]">Arm A Model Usage</p>
                <p className="mt-0.5 text-[#A3AEC9]">
                  Draft: {formatModelCounts(experiment.results.model_usage.arm_a?.draft_models)}
                </p>
                <p className="text-[#A3AEC9]">
                  Judge: {formatModelCounts(experiment.results.model_usage.arm_a?.judge_models)}
                </p>
              </div>
              <div>
                <p className="font-semibold text-[#3DDBB5]">Arm B Model Usage</p>
                <p className="mt-0.5 text-[#A3AEC9]">
                  Draft: {formatModelCounts(experiment.results.model_usage.arm_b?.draft_models)}
                </p>
                <p className="text-[#A3AEC9]">
                  Judge: {formatModelCounts(experiment.results.model_usage.arm_b?.judge_models)}
                </p>
              </div>
            </div>
          )}

          {caveats.length > 0 && (
            <div className="rounded-xl border border-[#26334F] bg-[#0B1020]/45 p-3.5 text-sm text-[#A3AEC9]">
              <p className="text-[13px] font-semibold uppercase tracking-wider text-[#EEF1FB]">
                Honest Caveats
              </p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                {caveats.map((c, idx) => (
                  <li key={idx}>{c}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
        </div>
      )}
    </section>
  );
}
