"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

interface SourceHealth {
  source: string;
  last_run?: string;
  last_success?: string;
  last_error?: string;
  last_items: number;
  total_items: number;
  status: string;
}

interface Health {
  sources: SourceHealth[];
  totals: {
    raw_items: number;
    pending: number;
    catalysts: number;
    companies: number;
    price_days: number;
  };
  pipeline_running: boolean;
}

function timeAgo(iso?: string): string {
  if (!iso) return "never";
  const mins = Math.floor((Date.now() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  if (mins < 1440) return `${Math.floor(mins / 60)}h ago`;
  return `${Math.floor(mins / 1440)}d ago`;
}

export default function AdminPage() {
  const [health, setHealth] = useState<Health | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(() => {
    api<Health>("/admin/health").then(setHealth).catch(() => null);
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [load]);

  async function refresh() {
    setRefreshing(true);
    try {
      await api("/admin/refresh", { method: "POST" });
    } finally {
      setTimeout(() => setRefreshing(false), 3000);
      load();
    }
  }

  return (
    <div>
      <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Sources & Pipeline</h1>
          <p className="mt-1 text-sm text-ink-400">
            Per-source health. One broken source never blocks the run.
          </p>
        </div>
        <button
          onClick={refresh}
          disabled={refreshing || health?.pipeline_running}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-ink-950 transition-all hover:bg-accent-glow disabled:opacity-50"
        >
          {health?.pipeline_running ? "Pipeline running…" : refreshing ? "Starting…" : "↻ Refresh Now"}
        </button>
      </header>

      {health && (
        <>
          <section className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-5">
            {(
              [
                ["Raw items", health.totals.raw_items],
                ["Pending analysis", health.totals.pending],
                ["Catalysts", health.totals.catalysts],
                ["Companies", health.totals.companies],
                ["Price days", health.totals.price_days],
              ] as [string, number][]
            ).map(([label, value]) => (
              <div key={label} className="card px-4 py-3">
                <div className="text-[10px] uppercase tracking-wider text-ink-400">{label}</div>
                <div className="mt-0.5 font-mono text-xl font-semibold text-ink-100">
                  {value}
                </div>
              </div>
            ))}
          </section>

          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-ink-800 text-left text-[11px] uppercase tracking-wider text-ink-400">
                  <th className="px-4 py-3">Source</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Last Run</th>
                  <th className="px-4 py-3 text-right">Last Items</th>
                  <th className="px-4 py-3 text-right">Total</th>
                  <th className="px-4 py-3">Last Error</th>
                </tr>
              </thead>
              <tbody>
                {health.sources.length === 0 && (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-ink-400">
                      No runs recorded yet — hit Refresh Now.
                    </td>
                  </tr>
                )}
                {health.sources.map((s) => (
                  <tr key={s.source} className="border-b border-ink-850">
                    <td className="px-4 py-3 font-mono text-xs text-ink-200">{s.source}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          s.status === "ok"
                            ? "bg-accent/15 text-accent"
                            : "bg-rose-500/15 text-rose-400"
                        }`}
                      >
                        <span className="h-1.5 w-1.5 rounded-full bg-current" />
                        {s.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-ink-400">{timeAgo(s.last_run)}</td>
                    <td className="px-4 py-3 text-right font-mono text-xs">{s.last_items}</td>
                    <td className="px-4 py-3 text-right font-mono text-xs">{s.total_items}</td>
                    <td className="max-w-xs px-4 py-3 text-xs text-rose-400/80">
                      <span className="line-clamp-1">{s.last_error || "—"}</span>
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
