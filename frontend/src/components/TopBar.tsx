import { BrainCircuit, RotateCcw, Sparkles } from "lucide-react";
import { useState } from "react";
import type { Brand } from "../types";

interface TopBarProps {
  brands: Brand[];
  selectedBrandId: string;
  onSelectBrand: (brandId: string) => void;
  onResetDemo: () => Promise<void>;
  resetting?: boolean;
  disabled?: boolean;
}

export function TopBar({
  brands,
  selectedBrandId,
  onSelectBrand,
  onResetDemo,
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
      <header className="sticky top-0 z-30 border-b border-[#26334F] bg-[#0B1020]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1520px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#7C83FF]/40 bg-[#131A2E] shadow-[0_0_20px_rgba(124,131,255,0.22)]">
              <BrainCircuit className="h-5 w-5 text-[#7C83FF]" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="font-display text-lg font-bold tracking-tight text-[#EEF1FB]">
                  PulseMind
                </h1>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-[#FFC870]/45 bg-[#FFC870]/10 px-2.5 py-0.5 text-[13px] font-semibold uppercase tracking-wide text-[#FFC870]">
                  <Sparkles className="h-3.5 w-3.5" />
                  SYNTHETIC DEMO DATA
                </span>
              </div>
              <p className="text-sm text-[#A3AEC9]">
                Persistent Hindsight Memory Engagement Studio
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {currentBrand && (
              <span className="rounded-xl border border-[#7C83FF]/40 bg-[#7C83FF]/10 px-3 py-1.5 text-[13px] font-semibold uppercase tracking-wider text-[#7C83FF]">
                {currentBrand.workspace_type}
              </span>
            )}

            <label className="flex items-center gap-2 text-[13px] font-semibold uppercase tracking-wider text-[#A3AEC9]">
              <span>Brand</span>
              <select
                aria-label="Brand switcher"
                value={selectedBrandId}
                disabled={disabled || resetting || brands.length === 0}
                onChange={(e) => onSelectBrand(e.target.value)}
                className="rounded-xl border-2 border-[#FF9F6B] bg-[#131A2E] px-3 py-1.5 text-sm font-semibold normal-case tracking-normal text-[#EEF1FB] outline-none transition focus:ring-2 focus:ring-[#FF9F6B]/40 disabled:opacity-50"
              >
                {brands.map((brand) => (
                  <option key={brand.id} value={brand.id}>
                    {brand.name}
                  </option>
                ))}
              </select>
            </label>

            <button
              type="button"
              disabled={disabled || resetting}
              onClick={() => setConfirmOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] px-3.5 py-2 text-sm font-medium text-[#FFB4BD] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RotateCcw className={`h-4 w-4 ${resetting ? "animate-spin" : ""}`} />
              {resetting ? "Resetting..." : "Demo Reset"}
            </button>
          </div>
        </div>
      </header>

      {confirmOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1020]/85 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-[18px] border border-[#26334F] bg-[#131A2E] p-6 shadow-2xl">
            <h2 className="font-display text-base font-semibold text-[#EEF1FB]">
              Reset Demo Data?
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[#A3AEC9]">
              This will delete and recreate the Hindsight demo banks (
              <code>brand-urbanthread</code> and <code>brand-brewbox</code>), reset demo rows
              in SQLite, reseed synthetic comments, and rerun the Hindsight backfill. Non-demo
              data is untouched.
            </p>
            <div className="mt-5 flex justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setConfirmOpen(false)}
                className="rounded-xl border border-[#26334F] px-4 py-2 text-sm font-medium text-[#A3AEC9] hover:bg-[#1B2440]"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmReset}
                className="rounded-xl bg-[#3A1620] px-4 py-2 text-sm font-semibold text-[#FFB4BD] border border-[#FFB4BD]/40 hover:brightness-110"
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
