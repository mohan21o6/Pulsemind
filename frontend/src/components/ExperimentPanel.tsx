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
  const [open, setOpen] = useState(true);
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
  const heldOutSize = experiment?.results?.held_out?.size;
  const roundsCfg = experiment?.rounds_configured;
  const perRoundCfg = experiment?.comments_per_round;
  const rawCaveats = (experiment?.caveats ?? experiment?.results?.caveats ?? []).filter(
    (c) => !/^small sample size:/i.test(c.trim())
  );
  const sampleParts: string[] = [];
  if (typeof roundsCfg === "number" && typeof perRoundCfg === "number" && roundsCfg > 0 && perRoundCfg > 0) {
    sampleParts.push(`${roundsCfg * perRoundCfg} training comments (${roundsCfg}×${perRoundCfg})`);
  }
  if (typeof heldOutSize === "number" && heldOutSize > 0) {
    sampleParts.push(`${heldOutSize} held-out comments`);
  }
  const caveats = [
    ...(sampleParts.length > 0 ? [`Small sample size: ${sampleParts.join(" and ")} per arm.`] : []),
    ...rawCaveats,
  ];

  return (
    <section className="overflow-hidden rounded-[18px] border border-[#E5E7EB] bg-[#FFFFFF]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-[44px] w-full flex-wrap items-center justify-between gap-2 px-4 py-3 text-left transition hover:bg-[#F8F9FC]"
      >
        <div className="flex flex-wrap items-center gap-2.5">
          {open ? (
            <ChevronDown className="h-4 w-4 text-[#64748B]" />
          ) : (
            <ChevronRight className="h-4 w-4 text-[#64748B]" />
          )}
          <FlaskConical className="h-4 w-4 text-[#7C3AED]" />
          <h2 className="font-display text-base font-semibold text-[#111827]">
            Learning Experiment
          </h2>
          <span className="rounded-full border border-[#F59E0B]/40 bg-[#FEF3C7] px-2.5 py-0.5 text-[13px] font-semibold text-[#B45309]">
            Simulated reviewer, synthetic data
          </span>
        </div>
        <span className="text-[13px] uppercase tracking-wider text-[#64748B]">
          {experiment
            ? `Run ${experiment.run_id} (${experiment.status})`
            : open
            ? "Collapse"
            : "Expand A/B runner"}
        </span>
      </button>

      {open && (
        <div className="border-t border-[#E5E7EB] p-4">
          <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
            <p className="text-sm text-[#64748B]">
              Two-arm A/B run on <code>{brandId || "—"}</code>: Arm A (no memory) vs Arm B
              (isolated Hindsight bank learning from outcomes only).
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-[#111827]">
                <input
                  type="checkbox"
                  checked={quickMode}
                  disabled={starting || isRunning}
                  onChange={(e) => setQuickMode(e.target.checked)}
                  className="h-4 w-4 rounded border-[#E5E7EB] bg-[#FFFFFF] text-[#7C3AED] focus:ring-[#7C3AED]"
                />
                Quick mode (2×3)
              </label>

              <button
                type="button"
                disabled={starting || isRunning || !brandId}
                onClick={() => onStart(quickMode)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#7C3AED] px-4 py-2 text-sm font-semibold text-[#FFFFFF] transition hover:bg-[#6D28D9] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Play className="h-4 w-4" />
                {starting ? "Starting..." : isRunning ? "Running..." : "Start Experiment"}
              </button>
            </div>
          </div>

      {experiment?.results?.mixed_models && (
        <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-[#F59E0B]/40 bg-[#FEF3C7] p-3.5 text-sm text-[#B45309]">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#F59E0B]" />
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
        <div className="mb-4 rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] p-3.5 text-sm text-[#DC2626]">
          {error}
        </div>
      )}

      {experiment?.error && (
        <div className="mb-4 rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] p-3.5 text-sm text-[#DC2626]">
          Experiment failed: {experiment.error}
        </div>
      )}

      {experiment && (
        <div className="space-y-4">
          <div className="space-y-2 rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <span className="font-medium text-[#111827]">
                Run <code>{experiment.run_id}</code> · Status:{" "}
                <span className="font-semibold uppercase text-[#16A34A]">
                  {experiment.status}
                </span>
                {experiment.current_round > 0 &&
                  ` · Round ${experiment.current_round}/${experiment.rounds_configured}`}
              </span>
              <span className="text-[#64748B]">
                {experiment.progress_current}/{experiment.progress_total} ({progressPct}%)
                {typeof experiment.results?.runtime_seconds === "number" &&
                  ` · ${experiment.results.runtime_seconds}s`}
                {typeof experiment.results?.rate_limit_hits === "number" &&
                  ` · 429 hits: ${experiment.results.rate_limit_hits}`}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#E5E7EB]">
              <div
                className="h-full rounded-full bg-[#7C3AED] transition-all duration-300"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>

          {chartData.length > 0 && (
            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <div className="rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-4">
                <h3 className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
                  Simulated Approval Rate per Round
                </h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                      <XAxis dataKey="round" stroke="#64748B" fontSize={12} />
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
                        dataKey="armA"
                        name="Arm A (No Memory)"
                        stroke="#64748B"
                        strokeWidth={2}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="armB"
                        name="Arm B (With Hindsight Memory)"
                        stroke="#7C3AED"
                        strokeWidth={2.5}
                        dot={{ r: 3 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="space-y-3 rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-4 text-sm">
                <h3 className="text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
                  Held-Out ({experiment.results?.held_out?.size ?? 10})
                </h3>

                <div className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] p-3">
                  <p className="font-semibold text-[#64748B]">Arm A (No Memory)</p>
                  <p className="mt-1 text-[#64748B]">
                    Before:{" "}
                    {heldOutA?.before
                      ? `${Math.round(heldOutA.before.approval_rate * 100)}% app · ${Math.round(heldOutA.before.edit_rate * 100)}% edit${typeof heldOutA.before.avg_edit_distance === "number" ? ` · d=${heldOutA.before.avg_edit_distance.toFixed(2)}` : ""}`
                      : "—"}
                  </p>
                  <p className="text-[#64748B]">
                    After:{" "}
                    {heldOutA?.after
                      ? `${Math.round(heldOutA.after.approval_rate * 100)}% app · ${Math.round(heldOutA.after.edit_rate * 100)}% edit${typeof heldOutA.after.avg_edit_distance === "number" ? ` · d=${heldOutA.after.avg_edit_distance.toFixed(2)}` : ""}`
                      : "Pending..."}
                  </p>
                </div>

                <div className="rounded-xl border border-[#7C3AED]/35 bg-[#EDE9FE]/55 p-3">
                  <p className="font-semibold text-[#7C3AED]">Arm B (With Memory)</p>
                  <p className="mt-1 text-[#111827]">
                    Before:{" "}
                    {heldOutB?.before
                      ? `${Math.round(heldOutB.before.approval_rate * 100)}% app · ${Math.round(heldOutB.before.edit_rate * 100)}% edit${typeof heldOutB.before.avg_edit_distance === "number" ? ` · d=${heldOutB.before.avg_edit_distance.toFixed(2)}` : ""}`
                      : "—"}
                  </p>
                  <p className="text-[#111827]">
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
            <div className="grid gap-3 rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-3.5 text-sm sm:grid-cols-2">
              <div>
                <p className="font-semibold text-[#111827]">Arm A Model Usage</p>
                <p className="mt-0.5 text-[#64748B]">
                  Draft: {formatModelCounts(experiment.results.model_usage.arm_a?.draft_models)}
                </p>
                <p className="text-[#64748B]">
                  Judge: {formatModelCounts(experiment.results.model_usage.arm_a?.judge_models)}
                </p>
              </div>
              <div>
                <p className="font-semibold text-[#7C3AED]">Arm B Model Usage</p>
                <p className="mt-0.5 text-[#64748B]">
                  Draft: {formatModelCounts(experiment.results.model_usage.arm_b?.draft_models)}
                </p>
                <p className="text-[#64748B]">
                  Judge: {formatModelCounts(experiment.results.model_usage.arm_b?.judge_models)}
                </p>
              </div>
            </div>
          )}

          {caveats.length > 0 && (
            <div className="rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-3.5 text-sm text-[#64748B]">
              <p className="text-[13px] font-semibold uppercase tracking-wider text-[#111827]">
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
