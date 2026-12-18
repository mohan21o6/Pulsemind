import { ChevronDown, ChevronRight, Database, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import type { MemoryItem } from "../types";

interface MemoryExplorerProps {
  brandId: string;
  query: string;
  onQueryChange: (q: string) => void;
  results: MemoryItem[];
  hasSearched: boolean;
  searching: boolean;
  error: string | null;
  onSearch: (q: string) => Promise<void>;
}

export function MemoryExplorer({
  brandId,
  query,
  onQueryChange,
  results,
  hasSearched,
  searching,
  error,
  onSearch,
}: MemoryExplorerProps) {
  const [open, setOpen] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    await onSearch(query.trim());
  }

  return (
    <section className="rounded-[18px] border border-[#26334F] bg-[#131A2E] shadow-xl">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-5 py-3.5 text-left transition hover:bg-[#1A233D]"
      >
        <div className="flex items-center gap-2.5">
          {open ? (
            <ChevronDown className="h-4 w-4 text-[#A3AEC9]" />
          ) : (
            <ChevronRight className="h-4 w-4 text-[#A3AEC9]" />
          )}
          <Database className="h-4 w-4 text-[#7C83FF]" />
          <span className="font-display text-base font-semibold text-[#EEF1FB]">
            Memory Explorer
          </span>
          <span className="rounded-lg border border-[#26334F] bg-[#0B1020] px-2.5 py-0.5 font-mono text-[13px] text-[#A3AEC9]">
            bank: brand-{brandId || "—"}
          </span>
        </div>
        <span className="text-[13px] uppercase tracking-wider text-[#A3AEC9]">
          {open ? "Collapse" : "Search raw memories"}
        </span>
      </button>

      {open && (
        <div className="space-y-4 border-t border-[#26334F] p-5">
          <form onSubmit={handleSubmit} className="flex gap-2.5">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-[#A3AEC9]" />
              <input
                type="text"
                value={query}
                disabled={searching}
                onChange={(e) => onQueryChange(e.target.value)}
                placeholder={`Query brand-${brandId} memories (e.g., sizing, Ravi, roast date)...`}
                className="w-full rounded-xl border border-[#26334F] bg-[#0B1020] py-2.5 pl-9 pr-3 text-sm text-[#EEF1FB] placeholder-[#A3AEC9]/60 outline-none focus:border-[#7C83FF]"
              />
            </div>
            <button
              type="submit"
              disabled={searching || !query.trim()}
              className="rounded-xl bg-[#7C83FF] px-4 py-2.5 text-sm font-semibold text-[#0B1020] transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {searching ? "Searching..." : "Search"}
            </button>
          </form>

          {error && (
            <div className="rounded-xl border border-[#FFB4BD]/40 bg-[#3A1620] p-3 text-sm text-[#FFB4BD]">
              {error}
            </div>
          )}

          {searching ? (
            <div className="space-y-2">
              {Array.from({ length: 3 }).map((_, idx) => (
                <div key={idx} className="h-12 animate-pulse rounded-xl bg-[#0B1020]/60" />
              ))}
            </div>
          ) : hasSearched && results.length === 0 ? (
            <p className="text-sm text-[#A3AEC9]">No memories recalled for that query.</p>
          ) : results.length > 0 ? (
            <ul className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
              {results.map((item, idx) => (
                <li
                  key={item.id ?? `${idx}-${item.text.slice(0, 20)}`}
                  className="rounded-xl border border-[#26334F] bg-[#0B1020]/65 p-3.5 text-sm"
                >
                  <p className="text-[#EEF1FB]">{item.text}</p>
                  <div className="mt-1.5 flex flex-wrap gap-2 text-[13px] text-[#A3AEC9]">
                    {item.type && <span>type: {item.type}</span>}
                    {item.occurred_start && <span>occurred: {item.occurred_start.slice(0, 10)}</span>}
                    {item.context && <span>context: {item.context}</span>}
                  </div>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      )}
    </section>
  );
}
