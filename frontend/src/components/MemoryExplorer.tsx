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
  const [open, setOpen] = useState(true);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    await onSearch(query.trim());
  }

  return (
    <section className="overflow-hidden rounded-[18px] border border-[#E5E7EB] bg-[#FFFFFF]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex min-h-[44px] w-full items-center justify-between px-4 py-3 text-left transition hover:bg-[#F8F9FC]"
      >
        <div className="flex items-center gap-2.5">
          {open ? (
            <ChevronDown className="h-4 w-4 text-[#64748B]" />
          ) : (
            <ChevronRight className="h-4 w-4 text-[#64748B]" />
          )}
          <Database className="h-4 w-4 text-[#7C3AED]" />
          <span className="font-display text-base font-semibold text-[#111827]">
            Memory Explorer
          </span>
          <span className="rounded-lg border border-[#E5E7EB] bg-[#F8F9FC] px-2.5 py-0.5 font-mono text-[13px] text-[#64748B]">
            bank: brand-{brandId || "—"}
          </span>
        </div>
        <span className="text-[13px] uppercase tracking-wider text-[#64748B]">
          {open ? "Collapse" : "Search raw memories"}
        </span>
      </button>

      {open && (
        <div className="space-y-3 border-t border-[#E5E7EB] p-4">
          <form onSubmit={handleSubmit} className="flex gap-2.5">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-[#64748B]" />
              <input
                type="text"
                value={query}
                disabled={searching}
                onChange={(e) => onQueryChange(e.target.value)}
                placeholder={`Query brand-${brandId} memories (e.g., sizing, Ravi, roast date)...`}
                className="w-full rounded-xl border border-[#E5E7EB] bg-[#FFFFFF] py-2.5 pl-9 pr-3 text-sm text-[#111827] placeholder-[#64748B]/70 outline-none focus:border-[#7C3AED]"
              />
            </div>
            <button
              type="submit"
              disabled={searching || !query.trim()}
              className="rounded-xl bg-[#7C3AED] px-4 py-2.5 text-sm font-semibold text-[#FFFFFF] transition hover:bg-[#6D28D9] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {searching ? "Searching..." : "Search"}
            </button>
          </form>

          {error && (
            <div className="rounded-xl border border-[#DC2626]/30 bg-[#FEF2F2] p-3 text-sm text-[#DC2626]">
              {error}
            </div>
          )}

          {searching ? (
            <div className="space-y-2">
              {Array.from({ length: 3 }).map((_, idx) => (
                <div key={idx} className="h-12 animate-pulse rounded-xl bg-[#F8F9FC]" />
              ))}
            </div>
          ) : hasSearched && results.length === 0 ? (
            <p className="text-sm text-[#64748B]">No memories recalled for that query.</p>
          ) : results.length > 0 ? (
            <ul className="space-y-2.5">
              {results.map((item, idx) => (
                <li
                  key={item.id ?? `${idx}-${item.text.slice(0, 20)}`}
                  className="rounded-xl border border-[#E5E7EB] bg-[#F8F9FC] p-3.5 text-sm"
                >
                  <p className="text-[#111827]">{item.text}</p>
                  <div className="mt-1.5 flex flex-wrap gap-2 text-[13px] text-[#64748B]">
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
