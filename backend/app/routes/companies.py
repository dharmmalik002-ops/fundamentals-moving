"""Company search and company detail pages."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from rapidfuzz import fuzz

from ..data.prices import price_move_since
from ..database import get_conn, row_to_dict

router = APIRouter()


@router.get("/companies/search")
def search(q: str, limit: int = 8):
    """Instant fuzzy search by name or NSE symbol."""
    q = q.strip()
    if not q:
        return []
    rows = get_conn().execute("SELECT symbol, name, sector, mcap_bucket FROM companies").fetchall()
    ql = q.lower()
    scored = []
    for r in rows:
        sym, name = r["symbol"].lower(), r["name"].lower()
        if sym.startswith(ql):
            score = 200 - len(sym)
        elif ql in sym or ql in name:
            score = 150 - name.find(ql)
        else:
            score = fuzz.partial_ratio(ql, name)
            if score < 70:
                continue
        scored.append((score, dict(r)))
    scored.sort(key=lambda t: -t[0])
    return [d for _, d in scored[:limit]]


@router.get("/companies/{symbol}")
def company_detail(symbol: str):
    symbol = symbol.upper()
    row = get_conn().execute("SELECT * FROM companies WHERE symbol=?", (symbol,)).fetchone()
    if not row:
        raise HTTPException(404, f"Company {symbol} not in master list")
    company = row_to_dict(row)

    peers = []
    for p in company.get("peers", []):
        pr = get_conn().execute(
            "SELECT symbol, name, sector, sub_sector, mcap_bucket FROM companies WHERE symbol=?", (p,)
        ).fetchone()
        if pr:
            peers.append(dict(pr))
    company["peers_detail"] = peers

    cats = get_conn().execute(
        "SELECT * FROM catalysts WHERE symbol=? ORDER BY event_date DESC, score DESC LIMIT 100",
        (symbol,),
    ).fetchall()
    timeline = []
    for c in cats:
        cat = row_to_dict(c)
        cat["price_move"] = price_move_since(symbol, cat["event_date"])
        timeline.append(cat)
    company["catalysts"] = timeline

    company["in_watchlist"] = bool(
        get_conn().execute("SELECT 1 FROM watchlist WHERE symbol=?", (symbol,)).fetchone()
    )
    return company
