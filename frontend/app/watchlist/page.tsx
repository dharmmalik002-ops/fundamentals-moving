"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import CatalystCard from "@/components/CatalystCard";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Catalyst } from "@/lib/api";

interface WatchEntry {
  symbol: string;
  name?: string;
  sector?: string;
  hot_catalysts_7d: number;
  latest_catalyst?: Catalyst | null;
}

export default function WatchlistPage() {
  const [entries, setEntries] = useState<WatchEntry[] | null>(null);
  const [catalysts, setCatalysts] = useState<Catalyst[] | null>(null);

  const load = useCallback(() => {
    api<WatchEntry[]>("/watchlist").then(setEntries).catch(() => setEntries([]));
    api<Catalyst[]>("/catalysts?watchlist_only=true&days=90")
      .then(setCatalysts)
      .catch(() => setCatalysts([]));
  }, []);
  useEffect(load, [load]);

  async function remove(symbol: string) {
    await api(`/watchlist/${symbol}`, { method: "DELETE" });
    load();
  }

  return (
    <div>
      <header className="mb-6">
        <h1 className="text-xl font-semibold tracking-tight">Watchlist</h1>
        <p className="mt-1 text-sm text-ink-400">
          Starred companies. Highlighted when a new High or Game-Changer catalyst lands.
        </p>
      </header>

      {entries === null ? (
        <FeedSkeleton count={2} />
      ) : entries.length === 0 ? (
        <div className="card p-10 text-center text-sm text-ink-400">
          Nothing here yet — open a company page and hit ☆ Watch.
        </div>
      ) : (
        <>
          <div className="mb-8 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {entries.map((e) => (
              <div
                key={e.symbol}
                className={`card card-hover p-3 ${
                  e.hot_catalysts_7d > 0 ? "border-accent/50 shadow-md shadow-accent/5" : ""
                }`}
              >
                <div className="flex items-center justify-between">
                  <Link
                    href={`/company/${e.symbol}`}
                    className="font-mono text-sm font-semibold text-accent hover:underline"
                  >
                    {e.symbol}
                  </Link>
                  <button
                    onClick={() => remove(e.symbol)}
                    className="text-xs text-ink-400 hover:text-rose-400"
                    title="Remove"
                  >
                    ✕
                  </button>
                </div>
                <div className="mt-0.5 truncate text-xs text-ink-400">{e.name}</div>
                {e.hot_catalysts_7d > 0 && (
                  <div className="mt-2 inline-flex rounded-full bg-accent/15 px-2 py-0.5 text-[11px] font-semibold text-accent">
                    ⚡ {e.hot_catalysts_7d} high-impact catalyst
                    {e.hot_catalysts_7d > 1 ? "s" : ""} this week
                  </div>
                )}
              </div>
            ))}
          </div>

          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-300">
            Watchlist Catalysts (90 days)
          </h2>
          {catalysts === null ? (
            <FeedSkeleton count={3} />
          ) : catalysts.length === 0 ? (
            <div className="card p-8 text-center text-sm text-ink-400">
              No catalysts for watchlist companies yet.
            </div>
          ) : (
            <div className="space-y-3">
              {catalysts.map((c) => (
                <CatalystCard key={c.id} catalyst={c} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
