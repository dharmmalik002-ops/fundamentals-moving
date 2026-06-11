"use client";

import Link from "next/link";
import { useState } from "react";
import { Catalyst, CATALYST_TYPE_LABELS, TIMEFRAME_LABELS } from "@/lib/api";
import { ImpactChips, MovePct, ScoreBadge, TypeBadge } from "./Badges";

export default function CatalystCard({
  catalyst,
  showCompany = true,
}: {
  catalyst: Catalyst;
  showCompany?: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const c = catalyst;

  return (
    <article className="card card-hover animate-fade-in p-4">
      <div className="flex items-start gap-4">
        <ScoreBadge score={c.score} />
        <div className="min-w-0 flex-1">
          <div className="mb-1.5 flex flex-wrap items-center gap-2">
            {showCompany && (
              <Link
                href={`/company/${c.symbol}`}
                className="font-mono text-sm font-semibold text-accent hover:underline"
              >
                {c.symbol}
              </Link>
            )}
            <TypeBadge label={CATALYST_TYPE_LABELS[c.catalyst_type] || c.catalyst_type} />
            <span className="text-[11px] text-ink-400">{c.event_date}</span>
            {c.price_move && (
              <span className="text-[11px] text-ink-400">
                since catalyst: <MovePct pct={c.price_move.move_pct} />
              </span>
            )}
            {c.sources?.[0]?.source === "demo" && (
              <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                Demo
              </span>
            )}
          </div>

          <h3 className="mb-1 text-[15px] font-semibold leading-snug text-ink-100">
            {c.title}
          </h3>
          <p className="mb-2 text-sm leading-relaxed text-ink-300">{c.what_happened}</p>

          <div className="mb-2 flex flex-wrap items-center gap-3">
            <ImpactChips
              sales={c.impact_sales}
              margin={c.impact_margin}
              profit={c.impact_profit}
            />
            <span className="text-[11px] text-ink-400">
              Hits P&L: {TIMEFRAME_LABELS[c.timeframe] || c.timeframe}
            </span>
          </div>

          <button
            onClick={() => setExpanded((e) => !e)}
            className="text-xs font-medium text-accent/90 hover:text-accent"
          >
            {expanded ? "Hide analysis ▲" : "Why it matters ▼"}
          </button>

          {expanded && (
            <div className="mt-3 space-y-3 rounded-lg border border-ink-800 bg-ink-950/60 p-3 text-sm">
              <p className="leading-relaxed text-ink-200">{c.why_it_matters}</p>
              {c.caveats?.length > 0 && (
                <div>
                  <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-amber-300/80">
                    Caveats
                  </div>
                  <ul className="space-y-1">
                    {c.caveats.map((cv, i) => (
                      <li key={i} className="flex gap-2 text-[13px] text-ink-300">
                        <span className="text-amber-400/70">!</span>
                        {cv}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-ink-800 pt-2 text-[11px] text-ink-400">
                <span>Materiality {c.materiality}</span>
                <span>Certainty {c.certainty}</span>
                <span>Freshness {c.freshness}</span>
                <span>Engine: {c.analysis_engine}</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {c.sources?.map((s, i) => (
                  <a
                    key={i}
                    href={s.url || "#"}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-md border border-ink-700 px-2 py-1 text-[11px] text-ink-200 transition-colors hover:border-accent/50 hover:text-accent"
                  >
                    {s.source === "bse_announcements"
                      ? "BSE filing ↗"
                      : s.source === "nse_announcements"
                        ? "NSE filing ↗"
                        : `${s.source} ↗`}
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
