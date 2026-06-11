"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { MovePct, ScoreBadge } from "@/components/Badges";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Catalyst, CATALYST_TYPE_LABELS } from "@/lib/api";

export default function HistoryPage() {
  const [catalysts, setCatalysts] = useState<Catalyst[] | null>(null);

  useEffect(() => {
    api<Catalyst[]>("/history?days=365").then(setCatalysts).catch(() => setCatalysts([]));
  }, []);

  // Which catalyst types have actually worked? Avg move by type, where price data exists.
  const typeStats = useMemo(() => {
    if (!catalysts) return [];
    const byType: Record<string, number[]> = {};
    for (const c of catalysts) {
      if (c.price_move) {
        (byType[c.catalyst_type] ||= []).push(c.price_move.move_pct);
      }
    }
    return Object.entries(byType)
      .map(([type, moves]) => ({
        type,
        n: moves.length,
        avg: moves.reduce((a, b) => a + b, 0) / moves.length,
        winRate: (100 * moves.filter((m) => m > 0).length) / moves.length,
      }))
      .sort((a, b) => b.avg - a.avg);
  }, [catalysts]);

  return (
    <div>
      <header className="mb-6">
        <h1 className="text-xl font-semibold tracking-tight">History & Backtest</h1>
        <p className="mt-1 text-sm text-ink-400">
          Every past catalyst with the stock&apos;s move since the catalyst date (NSE EOD
          closes). Learn which catalyst types actually work.
        </p>
      </header>

      {catalysts === null ? (
        <FeedSkeleton count={5} />
      ) : (
        <>
          {typeStats.length > 0 && (
            <section className="mb-6 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {typeStats.map((s) => (
                <div key={s.type} className="card px-4 py-3">
                  <div className="text-xs font-medium text-ink-300">
                    {CATALYST_TYPE_LABELS[s.type] || s.type}
                  </div>
                  <div className="mt-1 flex items-baseline gap-3">
                    <MovePct pct={s.avg} />
                    <span className="text-[11px] text-ink-400">
                      avg · {s.n} events · {s.winRate.toFixed(0)}% positive
                    </span>
                  </div>
                </div>
              ))}
            </section>
          )}

          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-ink-800 text-left text-[11px] uppercase tracking-wider text-ink-400">
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Company</th>
                  <th className="px-4 py-3">Catalyst</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3 text-center">Score</th>
                  <th className="px-4 py-3 text-right">Move Since</th>
                </tr>
              </thead>
              <tbody>
                {catalysts.length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-4 py-10 text-center text-ink-400">
                      No history yet — catalysts will accumulate here as the daily job runs.
                    </td>
                  </tr>
                )}
                {catalysts.map((c) => (
                  <tr
                    key={c.id}
                    className="border-b border-ink-850 transition-colors hover:bg-ink-850/50"
                  >
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-ink-400">
                      {c.event_date}
                    </td>
                    <td className="px-4 py-3">
                      <Link
                        href={`/company/${c.symbol}`}
                        className="font-mono font-semibold text-accent hover:underline"
                      >
                        {c.symbol}
                      </Link>
                    </td>
                    <td className="max-w-md px-4 py-3 text-ink-200">
                      <span className="line-clamp-1">{c.title}</span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-ink-300">
                      {CATALYST_TYPE_LABELS[c.catalyst_type] || c.catalyst_type}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-center">
                        <ScoreBadge score={c.score} />
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right">
                      {c.price_move ? (
                        <MovePct pct={c.price_move.move_pct} />
                      ) : (
                        <span className="text-xs text-ink-600">no price data</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
