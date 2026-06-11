"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

interface Hit {
  symbol: string;
  name: string;
  sector?: string;
}

export default function SearchBar() {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Hit[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const router = useRouter();
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (q.trim().length < 2) {
      setHits([]);
      return;
    }
    const t = setTimeout(() => {
      api<Hit[]>(`/companies/search?q=${encodeURIComponent(q)}`)
        .then((h) => {
          setHits(h);
          setOpen(true);
          setActive(0);
        })
        .catch(() => setHits([]));
    }, 150);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (!boxRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  function go(symbol: string) {
    setOpen(false);
    setQ("");
    router.push(`/company/${symbol}`);
  }

  return (
    <div ref={boxRef} className="relative">
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onFocus={() => hits.length && setOpen(true)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") setActive((a) => Math.min(a + 1, hits.length - 1));
          else if (e.key === "ArrowUp") setActive((a) => Math.max(a - 1, 0));
          else if (e.key === "Enter" && hits[active]) go(hits[active].symbol);
          else if (e.key === "Escape") setOpen(false);
        }}
        placeholder="Search company / symbol…"
        className="w-full rounded-lg border border-ink-700 bg-ink-950 px-3 py-2 text-sm text-ink-100 placeholder-ink-400 outline-none transition-colors focus:border-accent/60"
      />
      {open && hits.length > 0 && (
        <div className="absolute z-50 mt-1.5 w-full overflow-hidden rounded-lg border border-ink-700 bg-ink-900 shadow-xl shadow-black/50">
          {hits.map((h, i) => (
            <button
              key={h.symbol}
              onMouseEnter={() => setActive(i)}
              onClick={() => go(h.symbol)}
              className={`block w-full px-3 py-2 text-left text-sm ${
                i === active ? "bg-ink-850 text-accent" : "text-ink-200"
              }`}
            >
              <span className="font-mono font-semibold">{h.symbol}</span>
              <span className="ml-2 text-xs text-ink-400">{h.name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
