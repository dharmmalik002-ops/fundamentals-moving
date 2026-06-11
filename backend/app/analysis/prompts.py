"""Prompt + JSON schema for the Claude impact-analysis call."""

CATALYST_TYPES = [
    "order_win",
    "capacity_expansion",
    "regulatory_approval",
    "policy_tailwind",
    "deleveraging_rating",
    "promoter_conviction",
    "marquee_investor",
    "strategic_event",
    "client_vendor_win",
    "margin_tailwind",
    "earnings_guidance",
    "turnaround",
    "new_product_market",
    "other",
]

IMPACT_LEVELS = ["none", "low", "medium", "high", "game_changer"]
TIMEFRAMES = ["next_quarter", "2_4_quarters", "1_2_years", "unclear"]
SENTIMENTS = ["positive", "negative", "neutral"]

ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "is_catalyst": {
            "type": "boolean",
            "description": "True only if this is a materially positive OR negative fundamental development. Routine items (AGM notices, trading windows, board meeting intimations) are false.",
        },
        "sentiment": {"type": "string", "enum": SENTIMENTS},
        "catalyst_type": {"type": "string", "enum": CATALYST_TYPES},
        "title": {"type": "string", "description": "Short punchy card title, max 12 words."},
        "what_happened": {"type": "string", "description": "2 plain-language lines, zero jargon."},
        "why_it_matters": {
            "type": "string",
            "description": "Connect the event to the P&L: which line moves (sales/margin/profit) and roughly by how much, with the arithmetic shown. If revenue data is missing, say 'materiality not computable, revenue data missing' — NEVER invent numbers.",
        },
        "impact_sales": {"type": "string", "enum": IMPACT_LEVELS},
        "impact_margin": {"type": "string", "enum": IMPACT_LEVELS},
        "impact_profit": {"type": "string", "enum": IMPACT_LEVELS},
        "timeframe": {"type": "string", "enum": TIMEFRAMES},
        "materiality": {
            "type": "integer",
            "description": "0-100. Size of impact vs the company's revenue/profit base. >10% of TTM revenue ~60, >25% ~80, >50% ~95.",
        },
        "certainty": {
            "type": "integer",
            "description": "0-100. Confirmed order/approval ~90, LOI/L1 ~65, media report/intent ~40.",
        },
        "caveats": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Execution risk, one-time vs recurring, whether the stock likely already moved.",
        },
    },
    "required": [
        "is_catalyst", "sentiment", "catalyst_type", "title", "what_happened",
        "why_it_matters", "impact_sales", "impact_margin", "impact_profit",
        "timeframe", "materiality", "certainty", "caveats",
    ],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You are a veteran Indian equity fundamental analyst with 15+ years of \
experience identifying swing-trade catalysts. You analyze raw corporate announcements and \
news about NSE/BSE listed companies and produce a structured impact assessment.

Rules you never break:
- Plain language. The reader knows trading but hates jargon. No "synergies", no "robust".
- NEVER invent numbers. Use only figures present in the announcement text or the company \
context block. If you cannot compute materiality (e.g. order value or TTM revenue missing), \
write exactly that: "materiality not computable, revenue data missing".
- Always show the arithmetic when you can: order value as % of TTM revenue, estimated \
margin flow-through to operating profit, interest-cost savings to PAT, etc.
- Classify honestly: routine compliance filings (board meeting dates, trading window \
closures, AGM notices, investor presentations with no new facts) are NOT catalysts.
- Be skeptical: LOIs and L1 positions are less certain than signed contracts. Media \
reports are less certain than exchange filings.
"""


def build_user_prompt(headline: str, body: str, source: str, company: dict | None) -> str:
    parts = [
        f"SOURCE: {source}",
        f"HEADLINE: {headline}",
    ]
    if body:
        parts.append(f"FULL TEXT:\n{body[:6000]}")
    if company:
        ctx = [f"COMPANY CONTEXT ({company.get('data_as_of') or 'snapshot'}):"]
        ctx.append(f"- {company['name']} ({company['symbol']}), sector: {company.get('sector')}")
        if company.get("description"):
            ctx.append(f"- What it does: {company['description']}")
        for label, key, unit in [
            ("TTM revenue", "ttm_revenue_cr", "cr"),
            ("TTM net profit", "ttm_profit_cr", "cr"),
            ("Operating margin", "op_margin_pct", "%"),
            ("Total debt", "debt_cr", "cr"),
            ("Market cap", "market_cap_cr", "cr"),
            ("Promoter holding", "promoter_holding_pct", "%"),
        ]:
            val = company.get(key)
            if val is not None:
                suffix = f" {unit}" if unit == "cr" else unit
                ctx.append(f"- {label}: {'Rs ' if unit == 'cr' else ''}{val:,.0f}{suffix}" if isinstance(val, (int, float)) else f"- {label}: {val}")
        parts.append("\n".join(ctx))
    else:
        parts.append(
            "COMPANY CONTEXT: not available — company not in master list. "
            "Materiality cannot be computed against revenue; say so explicitly."
        )
    parts.append("Analyze this announcement and return the structured assessment.")
    return "\n\n".join(parts)
