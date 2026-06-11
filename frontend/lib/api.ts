export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}/api${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  return res.json();
}

export type ImpactLevel = "none" | "low" | "medium" | "high" | "game_changer";

export interface PriceMove {
  base_date: string;
  base_close: number;
  latest_date: string;
  latest_close: number;
  move_pct: number;
}

export interface Catalyst {
  id: number;
  symbol: string;
  company_name?: string;
  sector?: string | null;
  mcap_bucket?: string | null;
  catalyst_type: string;
  sentiment: string;
  title: string;
  what_happened: string;
  why_it_matters: string;
  impact_sales: ImpactLevel;
  impact_margin: ImpactLevel;
  impact_profit: ImpactLevel;
  timeframe: string;
  score: number;
  materiality: number;
  certainty: number;
  freshness: number;
  caveats: string[];
  sources: { source: string; url: string; headline: string }[];
  event_date: string;
  created_at: string;
  analysis_engine: string;
  price_move?: PriceMove | null;
}

export interface Company {
  symbol: string;
  name: string;
  sector?: string;
  sub_sector?: string;
  description?: string;
  mcap_bucket?: string;
  market_cap_cr?: number;
  ttm_revenue_cr?: number;
  ttm_profit_cr?: number;
  op_margin_pct?: number;
  debt_cr?: number;
  promoter_holding_pct?: number;
  data_as_of?: string;
  peers_detail?: { symbol: string; name: string; sub_sector?: string }[];
  catalysts?: Catalyst[];
  in_watchlist?: boolean;
}

export const CATALYST_TYPE_LABELS: Record<string, string> = {
  order_win: "Order Win",
  capacity_expansion: "Capacity Expansion",
  regulatory_approval: "Regulatory Approval",
  policy_tailwind: "Policy Tailwind",
  deleveraging_rating: "Deleveraging / Rating",
  promoter_conviction: "Promoter Conviction",
  marquee_investor: "Marquee Investor",
  strategic_event: "Strategic Event",
  client_vendor_win: "Client / Vendor Win",
  margin_tailwind: "Margin Tailwind",
  earnings_guidance: "Earnings & Guidance",
  turnaround: "Turnaround",
  new_product_market: "New Product / Market",
  other: "Other",
};

export const TIMEFRAME_LABELS: Record<string, string> = {
  next_quarter: "Next quarter",
  "2_4_quarters": "2–4 quarters",
  "1_2_years": "1–2 years",
  unclear: "Timing unclear",
};

export function fmtCr(v?: number | null): string {
  if (v === null || v === undefined) return "—";
  if (v >= 100000) return `₹${(v / 100000).toFixed(1)} L cr`;
  return `₹${v.toLocaleString("en-IN")} cr`;
}
