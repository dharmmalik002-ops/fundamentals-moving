import { ImpactLevel } from "@/lib/api";

export function ScoreBadge({ score, size = "md" }: { score: number; size?: "md" | "lg" }) {
  const color =
    score >= 80
      ? "text-accent border-accent/50 bg-accent/10"
      : score >= 60
        ? "text-emerald-300 border-emerald-500/30 bg-emerald-500/5"
        : score >= 40
          ? "text-amber-300 border-amber-500/30 bg-amber-500/5"
          : "text-ink-300 border-ink-700 bg-ink-850";
  const cls =
    size === "lg"
      ? "h-14 w-14 text-xl rounded-xl"
      : "h-10 w-10 text-sm rounded-lg";
  return (
    <div
      className={`flex shrink-0 items-center justify-center border font-mono font-semibold ${color} ${cls}`}
      title={`Catalyst Score: ${score}/100`}
    >
      {score}
    </div>
  );
}

const IMPACT_STYLE: Record<ImpactLevel, string> = {
  none: "text-ink-400 border-ink-700",
  low: "text-ink-200 border-ink-600",
  medium: "text-amber-300 border-amber-500/40",
  high: "text-accent border-accent/50",
  game_changer: "text-accent-glow border-accent bg-accent/10",
};

const IMPACT_LABEL: Record<ImpactLevel, string> = {
  none: "—",
  low: "Low",
  medium: "Med",
  high: "High",
  game_changer: "GC",
};

export function ImpactChips({
  sales,
  margin,
  profit,
}: {
  sales: ImpactLevel;
  margin: ImpactLevel;
  profit: ImpactLevel;
}) {
  const chips: [string, ImpactLevel][] = [
    ["Sales", sales],
    ["Margin", margin],
    ["Profit", profit],
  ];
  return (
    <div className="flex flex-wrap gap-1.5">
      {chips.map(([label, level]) => (
        <span
          key={label}
          className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${IMPACT_STYLE[level] || IMPACT_STYLE.none}`}
        >
          {label} {level !== "none" && "↑"} {IMPACT_LABEL[level] || level}
        </span>
      ))}
    </div>
  );
}

export function TypeBadge({ label }: { label: string }) {
  return (
    <span className="inline-flex rounded-md bg-ink-800 px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide text-ink-200">
      {label}
    </span>
  );
}

export function MovePct({ pct }: { pct: number }) {
  const positive = pct >= 0;
  return (
    <span
      className={`font-mono text-sm font-semibold ${positive ? "text-accent" : "text-rose-400"}`}
    >
      {positive ? "+" : ""}
      {pct.toFixed(1)}%
    </span>
  );
}
