"use client";

import { useEffect, useState } from "react";
import CatalystCard from "@/components/CatalystCard";
import { FeedSkeleton } from "@/components/Skeletons";
import { api, Catalyst } from "@/lib/api";

export default function DigestPage() {
  const [catalysts, setCatalysts] = useState<Catalyst[] | null>(null);

  useEffect(() => {
    api<Catalyst[]>("/digest").then(setCatalysts).catch(() => setCatalysts([]));
  }, []);

  const today = new Date().toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });

  return (
    <div>
      <header className="mb-6">
        <div className="text-xs font-medium uppercase tracking-widest text-accent">
          Morning Briefing · {today}
        </div>
        <h1 className="mt-1 text-xl font-semibold tracking-tight">
          Top 10 Catalysts, Last 24 Hours
        </h1>
        <p className="mt-1 text-sm text-ink-400">
          Read this before the open. Each card links to the original filing.
        </p>
      </header>

      {catalysts === null ? (
        <FeedSkeleton count={5} />
      ) : catalysts.length === 0 ? (
        <div className="card p-10 text-center text-sm text-ink-400">
          Quiet night — no new catalysts in the last 24 hours.
        </div>
      ) : (
        <div className="space-y-3">
          {catalysts.map((c, i) => (
            <div key={c.id} className="flex gap-3">
              <div className="mt-4 w-6 shrink-0 text-right font-mono text-sm font-semibold text-ink-600">
                {i + 1}
              </div>
              <div className="min-w-0 flex-1">
                <CatalystCard catalyst={c} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
