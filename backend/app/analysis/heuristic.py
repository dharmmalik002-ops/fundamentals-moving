"""Deterministic fallback analyzer used when ANTHROPIC_API_KEY is not set.

It classifies by keyword, extracts rupee amounts with a regex, and computes
order-value-as-%-of-TTM-revenue when both numbers exist. It never invents
numbers — when materiality can't be computed it says so, same contract as
the LLM path.
"""
from __future__ import annotations

import re
from functools import lru_cache

from ..config import get_config

_TYPE_RULES: list[tuple[str, list[str]]] = [
    ("order_win", ["order", "loa", "letter of acceptance", "letter of intent", "loi", "l1", "contract", "work order", "tender", "bags", "secures", "wins"]),
    ("capacity_expansion", ["capacity", "plant", "greenfield", "brownfield", "commission", "capex", "expansion", "facility"]),
    ("regulatory_approval", ["usfda", "fda", "eir", "approval", "clearance", "license", "licence", "certification", "bis "]),
    ("policy_tailwind", ["pli", "anti-dumping", "import duty", "budget allocation", "subsidy", "scheme"]),
    ("deleveraging_rating", ["rating", "upgrade", "debt free", "debt-free", "repay", "prepaid", "deleverag", "crisil", "icra", "care ratings"]),
    ("promoter_conviction", ["promoter", "buyback", "preferential allotment", "pledge release", "pledge revoked", "stake increase"]),
    ("marquee_investor", ["bulk deal", "block deal", "qip", "fii", "dii", "stake purchase"]),
    ("strategic_event", ["acquisition", "acquire", "joint venture", "jv", "tie-up", "demerger", "monetization", "merger"]),
    ("client_vendor_win", ["approved supplier", "supply agreement", "client addition", "marquee client", "long-term agreement", "oem"]),
    ("margin_tailwind", ["price hike", "raw material", "margin expansion", "operating leverage", "currency"]),
    ("earnings_guidance", ["beats estimates", "guidance", "record order book", "results", "net profit up", "revenue up"]),
    ("turnaround", ["turnaround", "back to profit", "loss to profit", "insolvency", "nclt", "resolution"]),
    ("new_product_market", ["launch", "new product", "new market", "export", "geography", "enters"]),
]

_NEGATIVE_HINTS = [
    "downgrade", "penalty", "fine", "fraud", "default", "resign", "fire at", "shutdown",
    "recall", "warning letter", "form 483", "loss widens", "profit falls", "degrowth",
    "pledge increase", "sell", "divestment by promoter",
]

_ROUTINE_HINTS = [
    "board meeting intimation", "trading window", "agm", "egm", "record date",
    "newspaper publication", "loss of share certificate", "investor meet",
    "analyst meet", "compliance certificate", "regulation 74", "regulation 39",
    "book closure", "postal ballot",
]

# "Rs 2,890 crore" / "₹600 cr" / "Rs. 35,000 Crores" / "USD 350 million"
_RUPEE_RE = re.compile(r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d+)?)\s*(crore|cr\b|lakh)", re.I)
_USD_RE = re.compile(r"(?:usd|\$)\s*([\d,]+(?:\.\d+)?)\s*(billion|million|mn|bn)", re.I)


def extract_value_cr(text: str) -> float | None:
    m = _RUPEE_RE.search(text)
    if m:
        val = float(m.group(1).replace(",", ""))
        return val / 100 if m.group(2).lower().startswith("lakh") else val
    m = _USD_RE.search(text)
    if m:
        val = float(m.group(1).replace(",", ""))
        usd_cr = val * 8.4 if m.group(2).lower().startswith(("b",)) else val * 0.0084 * 1000
        # 1 USD bn ~ Rs 8,400 cr; 1 USD mn ~ Rs 8.4 cr (approx 84 INR/USD)
        return round(usd_cr if m.group(2).lower().startswith("b") else val * 8.4, 1)
    return None


@lru_cache(maxsize=512)
def _kw_re(kw: str) -> re.Pattern:
    # Word-boundary match so short keywords ("pli", "l1") don't fire inside
    # longer words ("supplier", "L100"). Tolerate simple plural/past suffixes
    # ("upgrade" -> "upgrades"/"upgraded").
    return re.compile(r"\b" + re.escape(kw.strip()) + r"(?:s|d|es|ed)?\b", re.I)


def _matches(text: str, kw: str) -> bool:
    return bool(_kw_re(kw).search(text))


def _classify(text: str) -> str:
    """Best-match rule wins (most keyword hits), not first-match — a rating
    upgrade mentioning 'record order book' should stay a rating event."""
    best_type, best_hits = "other", 0
    for ctype, kws in _TYPE_RULES:
        hits = sum(1 for kw in kws if _matches(text, kw))
        if hits > best_hits:
            best_type, best_hits = ctype, hits
    return best_type


def analyze(headline: str, body: str, source: str, company: dict | None) -> dict:
    text = f"{headline} {body}".lower()
    cfg = get_config()["materiality"]

    if any(_matches(text, h) for h in _ROUTINE_HINTS):
        return {"is_catalyst": False}

    catalyst_type = _classify(text)
    if catalyst_type == "other":
        return {"is_catalyst": False}

    sentiment = "negative" if any(_matches(text, h) for h in _NEGATIVE_HINTS) else "positive"

    value_cr = extract_value_cr(f"{headline} {body}")
    ttm_rev = (company or {}).get("ttm_revenue_cr")

    materiality = 35
    why = ""
    if value_cr and ttm_rev:
        pct = 100.0 * value_cr / ttm_rev
        if pct >= cfg["game_changer_pct"]:
            materiality, label = 95, "game-changer (>50% of TTM revenue)"
        elif pct >= cfg["major_pct"]:
            materiality, label = 80, "major (>25% of TTM revenue)"
        elif pct >= cfg["significant_pct"]:
            materiality, label = 60, "significant (>10% of TTM revenue)"
        else:
            materiality, label = 40, "modest (<10% of TTM revenue)"
        why = (
            f"Announced value ~Rs {value_cr:,.0f} cr vs TTM revenue of Rs {ttm_rev:,.0f} cr "
            f"= {pct:.0f}% of yearly sales — {label}."
        )
        margin = (company or {}).get("op_margin_pct")
        if margin:
            op = value_cr * margin / 100
            why += (
                f" At the current ~{margin:.0f}% operating margin, full execution could add "
                f"roughly Rs {op:,.0f} cr to operating profit over the execution period."
            )
    elif value_cr:
        why = (
            f"Announced value ~Rs {value_cr:,.0f} cr. Materiality not computable, "
            "revenue data missing for this company."
        )
    else:
        why = "No deal value disclosed — materiality not computable, revenue data missing."

    certainty = 85 if source in ("bse_announcements", "nse_announcements", "demo") else 50
    if any(_matches(text, k) for k in ("loi", "letter of intent", "l1", "lowest bidder")):
        certainty = min(certainty, 65)

    if materiality >= 80:
        sales_impact = "game_changer" if materiality >= 95 else "high"
    elif materiality >= 60:
        sales_impact = "high"
    elif materiality >= 40:
        sales_impact = "medium"
    else:
        sales_impact = "low"

    impact_map = {
        "order_win": (sales_impact, "low", sales_impact),
        "capacity_expansion": (sales_impact, "medium", "medium"),
        "regulatory_approval": ("medium", "medium", "medium"),
        "policy_tailwind": ("medium", "medium", "medium"),
        "deleveraging_rating": ("none", "medium", "high"),
        "promoter_conviction": ("none", "none", "low"),
        "marquee_investor": ("none", "none", "low"),
        "strategic_event": ("medium", "low", "medium"),
        "client_vendor_win": (sales_impact, "low", "medium"),
        "margin_tailwind": ("low", "high", "high"),
        "earnings_guidance": ("medium", "medium", "high"),
        "turnaround": ("medium", "high", "high"),
        "new_product_market": ("medium", "low", "medium"),
    }
    s, m, p = impact_map.get(catalyst_type, ("low", "low", "low"))

    return {
        "is_catalyst": True,
        "sentiment": sentiment,
        "catalyst_type": catalyst_type,
        "title": headline[:90],
        "what_happened": headline,
        "why_it_matters": why,
        "impact_sales": s,
        "impact_margin": m,
        "impact_profit": p,
        "timeframe": "2_4_quarters",
        "materiality": materiality,
        "certainty": certainty,
        "caveats": [
            "Heuristic analysis (no LLM key configured) — verify against the filing.",
            "Execution timeline and one-time vs recurring nature not assessed.",
        ],
    }
