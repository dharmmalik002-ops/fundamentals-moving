"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import SearchBar from "./SearchBar";

const LINKS = [
  { href: "/", label: "Today's Catalysts", icon: "◆" },
  { href: "/digest", label: "Morning Digest", icon: "☀" },
  { href: "/brewing", label: "Big Moves Brewing", icon: "⚡" },
  { href: "/watchlist", label: "Watchlist", icon: "★" },
  { href: "/history", label: "History & Backtest", icon: "↺" },
  { href: "/admin", label: "Sources", icon: "⚙" },
];

export default function Nav() {
  const pathname = usePathname();
  return (
    <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-ink-800 bg-ink-900/60 px-4 py-6 md:flex">
      <Link href="/" className="mb-6 flex items-center gap-2.5 px-2">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/15 font-mono text-lg font-semibold text-accent">
          C
        </span>
        <div>
          <div className="text-sm font-semibold tracking-tight text-ink-100">
            CatalystDesk
          </div>
          <div className="text-[10px] uppercase tracking-widest text-ink-400">
            NSE / BSE Intelligence
          </div>
        </div>
      </Link>

      <div className="mb-6 px-1">
        <SearchBar />
      </div>

      <nav className="space-y-1">
        {LINKS.map((l) => {
          const active = pathname === l.href;
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-accent/10 font-medium text-accent"
                  : "text-ink-300 hover:bg-ink-850 hover:text-ink-100"
              }`}
            >
              <span className="w-4 text-center text-xs opacity-80">{l.icon}</span>
              {l.label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto px-3 text-[11px] leading-relaxed text-ink-400">
        Positive fundamental catalysts only.
        <br />
        Exchange filings are authoritative.
      </div>
    </aside>
  );
}
