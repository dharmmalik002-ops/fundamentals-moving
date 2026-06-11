"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import CatalystCard from "@/components/CatalystCard";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Company, fmtCr } from "@/lib/api";

export default function CompanyPage() {
  const { symbol } = useParams<{ symbol: string }>();
  const [company, setCompany] = useState<Company | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<Company>(`/companies/${symbol}`)
      .then(setCompany)
      .catch((e) => setError(String(e)));
  }, [symbol]);

  useEffect(load, [load]);

  async function toggleWatch() {
    if (!company) return;
    const method = company.in_watchlist ? "DELETE" : "POST";
    await api(`/watchlist/${company.symbol}`, { method });
    load();
  }

  if (error)
    return (
      <div className="card p-10 text-center text-sm text-ink-400">
        Company not found in the master list. {error}
      </div>
    );
  if (!company)
    return (
      <div>
        <div className="skeleton mb-6 h-8 w-1/3" />
        <FeedSkeleton count={3} />
      </div>
    );

  const stats: [string, string][] = [
    ["TTM Revenue", fmtCr(company.ttm_revenue_cr)],
    ["TTM Net Profit", fmtCr(company.ttm_profit_cr)],
    [
      "Op. Margin",
      company.op_margin_pct != null ? `${company.op_margin_pct}%` : "—",
    ],
    ["Debt", fmtCr(company.debt_cr)],
    ["Market Cap", fmtCr(company.market_cap_cr)],
    [
      "Promoter Holding",
      company.promoter_holding_pct != null ? `${company.promoter_holding_pct}%` : "—",
    ],
  ];

  return (
    <div>
      <header className="mb-6">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="font-mono text-2xl font-semibold tracking-tight text-ink-100">
            {company.symbol}
          </h1>
          <span className="text-base text-ink-300">{company.name}</span>
          <button
            onClick={toggleWatch}
            className={`rounded-lg border px-3 py-1 text-xs font-medium transition-colors ${
              company.in_watchlist
                ? "border-accent/60 bg-accent/10 text-accent"
                : "border-ink-700 text-ink-300 hover:border-accent/50 hover:text-accent"
            }`}
          >
            {company.in_watchlist ? "★ Watching" : "☆ Watch"}
          </button>
        </div>
        <div className="mt-1.5 text-xs uppercase tracking-wide text-ink-400">
          {company.sector} · {company.sub_sector} · {company.mcap_bucket} cap
        </div>
      </header>

      <section className="card mb-4 p-5">
        <p className="text-sm leading-relaxed text-ink-200">{company.description}</p>
      </section>

      <section className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
        {stats.map(([label, value]) => (
          <div key={label} className="card px-3 py-2.5">
            <div className="text-[10px] uppercase tracking-wider text-ink-400">{label}</div>
            <div className="mt-0.5 font-mono text-sm font-semibold text-ink-100">{value}</div>
          </div>
        ))}
      </section>
      {company.data_as_of && (
        <p className="mb-6 text-[11px] text-ink-400">Financial data: {company.data_as_of}</p>
      )}

      {company.peers_detail && company.peers_detail.length > 0 && (
        <section className="mb-8">
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-ink-300">
            Close Peers
          </h2>
          <div className="flex flex-wrap gap-2">
            {company.peers_detail.map((p) => (
              <Link
                key={p.symbol}
                href={`/company/${p.symbol}`}
                className="card card-hover px-3 py-2 text-sm"
              >
                <span className="font-mono font-semibold text-accent">{p.symbol}</span>
                <span className="ml-2 text-xs text-ink-400">{p.sub_sector || p.name}</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-ink-300">
          Catalyst Timeline
        </h2>
        {company.catalysts && company.catalysts.length > 0 ? (
          <div className="space-y-3">
            {company.catalysts.map((c) => (
              <CatalystCard key={c.id} catalyst={c} showCompany={false} />
            ))}
          </div>
        ) : (
          <div className="card p-8 text-center text-sm text-ink-400">
            No catalysts recorded for {company.symbol} yet.
          </div>
        )}
      </section>
    </div>
  );
}
