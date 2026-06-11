"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import CatalystCard from "@/components/CatalystCard";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Catalyst } from "@/lib/api";

interface BrewingEntry {
  symbol: string;
  company_name?: string;
  sector?: string | null;
  catalyst_count: number;
  top_score: number;
  avg_score: number;
  catalysts: Catalyst[];
}

export default function BrewingPage() {
  const [entries, setEntries] = useState<BrewingEntry[] | null>(null);

  useEffect(() => {
    api<BrewingEntry[]>("/brewing").then(setEntries).catch(() => setEntries([]));
  }, []);

  return (
    <div>
      <header className="mb-6">
        <h1 className="text-xl font-semibold tracking-tight">⚡ Big Moves Brewing</h1>
        <p className="mt-1 text-sm text-ink-400">
          Companies with 2+ significant catalysts (score ≥ 50) in the last 30 days.
          Catalyst clustering often precedes big moves.
        </p>
      </header>

      {entries === null ? (
        <FeedSkeleton count={3} />
      ) : entries.length === 0 ? (
        <div className="card p-10 text-center text-sm text-ink-400">
          No clusters yet — needs at least two significant catalysts on one company within
          30 days.
        </div>
      ) : (
        <div className="space-y-6">
          {entries.map((e) => (
            <section key={e.symbol} className="card border-accent/30 p-4">
              <div className="mb-3 flex flex-wrap items-center gap-3">
                <Link
                  href={`/company/${e.symbol}`}
                  className="font-mono text-lg font-semibold text-accent hover:underline"
                >
                  {e.symbol}
                </Link>
                <span className="text-sm text-ink-300">{e.company_name}</span>
                <span className="rounded-full bg-accent/15 px-2.5 py-0.5 text-xs font-semibold text-accent">
                  {e.catalyst_count} catalysts in 30d
                </span>
                <span className="text-xs text-ink-400">
                  top score {e.top_score} · avg {e.avg_score}
                </span>
              </div>
              <div className="space-y-2">
                {e.catalysts.map((c) => (
                  <CatalystCard key={c.id} catalyst={c} showCompany={false} />
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
