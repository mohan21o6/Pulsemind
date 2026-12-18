import { BarChart3, BrainCircuit, RotateCcw, Sparkles } from "lucide-react";
import { useState } from "react";
import type { Brand } from "../types";

interface TopBarProps {
  brands: Brand[];
  selectedBrandId: string;
  onSelectBrand: (brandId: string) => void;
  onResetDemo: () => Promise<void>;
  onOpenInsights?: () => void;
  resetting?: boolean;
  disabled?: boolean;
}

export function TopBar({
  brands,
  selectedBrandId,
  onSelectBrand,
  onResetDemo,
  onOpenInsights,
  resetting = false,
  disabled = false,
}: TopBarProps) {
  const [confirmOpen, setConfirmOpen] = useState(false);
  const currentBrand = brands.find((b) => b.id === selectedBrandId);

  async function handleConfirmReset() {
    setConfirmOpen(false);
    await onResetDemo();
  }

  return (
    <>
      <header className="z-30 h-16 flex-none border-b border-[#E5E7EB] bg-[#FFFFFF]/95 backdrop-blur-md">
        <div className="flex h-full items-center justify-between gap-3 px-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#7C3AED]/25 bg-[#EDE9FE] shadow-sm">
              <BrainCircuit className="h-5 w-5 text-[#7C3AED]" />
            </div>
            <div className="min-w-0 flex items-center gap-2.5">
              <h1 className="truncate font-display text-lg font-bold tracking-tight text-[#111827]">
                PulseMind
              </h1>
              <span className="hidden items-center gap-1.5 rounded-full border border-[#F59E0B]/40 bg-[#FEF3C7] px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#B45309] sm:inline-flex">
                <Sparkles className="h-3.5 w-3.5 text-[#F59E0B]" />
                SYNTHETIC DEMO DATA
              </span>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2 sm:gap-3">
            {currentBrand && (
              <span className="hidden rounded-xl border border-[#7C3AED]/25 bg-[#EDE9FE] px-2.5 py-1 text-[13px] font-semibold uppercase tracking-wider text-[#7C3AED] sm:inline-flex">
                {currentBrand.workspace_type}
              </span>
            )}

            <label className="flex items-center gap-2 text-[13px] font-semibold uppercase tracking-wider text-[#64748B]">
              <span className="hidden md:inline">Brand</span>
              <select
                aria-label="Brand switcher"
                value={selectedBrandId}
                disabled={disabled || resetting || brands.length === 0}
                onChange={(e) => onSelectBrand(e.target.value)}
                className="min-h-[40px] rounded-xl border-2 border-[#7C3AED] bg-[#FFFFFF] px-2.5 py-1 text-sm font-semibold normal-case tracking-normal text-[#111827] outline-none transition hover:bg-[#F8F9FC] focus:ring-2 focus:ring-[#7C3AED]/30 disabled:opacity-50"
              >
                {brands.map((brand) => (
                  <option key={brand.id} value={brand.id}>
                    {brand.name}
                  </option>
                ))}
              </select>
            </label>

            {onOpenInsights && (
              <button
                type="button"
                onClick={onOpenInsights}
                className="hidden min-h-[40px] items-center gap-1.5 rounded-xl border border-[#7C3AED]/30 bg-[#EDE9FE] px-3 py-1.5 text-sm font-semibold text-[#7C3AED] transition hover:bg-[#7C3AED]/15 md:inline-flex lg:hidden"
              >
                <BarChart3 className="h-4 w-4 text-[#7C3AED]" />
                Insights
              </button>
            )}

            <button
              type="button"
              disabled={disabled || resetting}
              onClick={() => setConfirmOpen(true)}
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] px-3 py-1.5 text-sm font-medium text-[#DC2626] transition hover:bg-[#FEE2E2] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RotateCcw className={`h-4 w-4 ${resetting ? "animate-spin" : ""}`} />
              <span className="hidden sm:inline">{resetting ? "Resetting..." : "Demo Reset"}</span>
            </button>
          </div>
        </div>
      </header>

      {confirmOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111827]/40 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-[18px] border border-[#E5E7EB] bg-[#FFFFFF] p-6 shadow-2xl">
            <h2 className="font-display text-base font-semibold text-[#111827]">
              Reset Demo Data?
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
              This will delete and recreate the Hindsight demo banks (
              <code>brand-urbanthread</code> and <code>brand-brewbox</code>), reset demo rows
              in SQLite, reseed synthetic comments, and rerun the Hindsight backfill. Non-demo
              data is untouched.
            </p>
            <div className="mt-5 flex justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setConfirmOpen(false)}
                className="rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] px-4 py-2 text-sm font-medium text-[#64748B] hover:bg-[#F8F9FC] hover:text-[#111827]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmReset}
                className="rounded-xl border border-[#DC2626] bg-[#DC2626] px-4 py-2 text-sm font-semibold text-[#FFFFFF] hover:bg-[#B91C1C]"
              >
                Confirm Demo Reset
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
