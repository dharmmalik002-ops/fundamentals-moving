"use client";

import { useCallback, useEffect, useState } from "react";
import CatalystCard from "@/components/CatalystCard";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Catalyst, CATALYST_TYPE_LABELS } from "@/lib/api";

interface Meta {
  sectors: string[];
  catalyst_types: string[];
  buckets: string[];
  llm_enabled: boolean;
  last_pipeline_run: string | null;
}

const BUCKET_LABELS: Record<string, string> = {
  micro: "Micro cap",
  small: "Small cap",
  mid: "Mid cap",
  large: "Large cap",
};

export default function HomePage() {
  const [catalysts, setCatalysts] = useState<Catalyst[] | null>(null);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [type, setType] = useState("");
  const [sector, setSector] = useState("");
  const [bucket, setBucket] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [days, setDays] = useState(7);

  const load = useCallback(() => {
    const params = new URLSearchParams();
    if (type) params.set("catalyst_type", type);
    if (sector) params.set("sector", sector);
    if (bucket) params.set("bucket", bucket);
    if (minScore) params.set("min_score", String(minScore));
    params.set("days", String(days));
    api<Catalyst[]>(`/catalysts?${params}`).then(setCatalysts).catch(() => setCatalysts([]));
  }, [type, sector, bucket, minScore, days]);

  useEffect(() => {
    api<Meta>("/meta").then(setMeta).catch(() => null);
  }, []);
  useEffect(() => {
    setCatalysts(null);
    load();
  }, [load]);

  const selectCls =
    "rounded-lg border border-ink-700 bg-ink-900 px-2.5 py-1.5 text-xs text-ink-200 outline-none focus:border-accent/60";

  return (
    <div>
      <header className="mb-6">
        <h1 className="text-xl font-semibold tracking-tight">Today&apos;s Catalysts</h1>
        <p className="mt-1 text-sm text-ink-400">
          Materially positive fundamental developments across NSE/BSE, ranked by Catalyst
          Score.
          {meta && !meta.llm_enabled && (
            <span className="ml-2 rounded bg-amber-500/15 px-1.5 py-0.5 text-[11px] font-medium text-amber-300">
              Heuristic mode — set ANTHROPIC_API_KEY for full Claude analysis
            </span>
          )}
        </p>
      </header>

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <select value={type} onChange={(e) => setType(e.target.value)} className={selectCls}>
          <option value="">All catalyst types</option>
          {Object.entries(CATALYST_TYPE_LABELS).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        <select value={sector} onChange={(e) => setSector(e.target.value)} className={selectCls}>
          <option value="">All sectors</option>
          {meta?.sectors.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select value={bucket} onChange={(e) => setBucket(e.target.value)} className={selectCls}>
          <option value="">All market caps</option>
          {meta?.buckets.map((b) => (
            <option key={b} value={b}>
              {BUCKET_LABELS[b] || b}
            </option>
          ))}
        </select>
        <select
          value={minScore}
          onChange={(e) => setMinScore(Number(e.target.value))}
          className={selectCls}
        >
          <option value={0}>Any score</option>
          <option value={40}>Score ≥ 40</option>
          <option value={60}>Score ≥ 60</option>
          <option value={80}>Score ≥ 80</option>
        </select>
        <select value={days} onChange={(e) => setDays(Number(e.target.value))} className={selectCls}>
          <option value={1}>Last 24h</option>
          <option value={3}>Last 3 days</option>
          <option value={7}>Last 7 days</option>
          <option value={30}>Last 30 days</option>
        </select>
      </div>

      {catalysts === null ? (
        <FeedSkeleton count={6} />
      ) : catalysts.length === 0 ? (
        <div className="card p-10 text-center text-sm text-ink-400">
          No catalysts match these filters yet. Try widening the window, or hit
          &ldquo;Refresh Now&rdquo; on the Sources page.
        </div>
      ) : (
        <div className="space-y-3">
          {catalysts.map((c) => (
            <CatalystCard key={c.id} catalyst={c} />
          ))}
        </div>
      )}
    </div>
  );
}
