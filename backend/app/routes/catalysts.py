"""Catalyst feed, digest, brewing, and history/backtest endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query

from ..data.prices import price_move_since
from ..database import get_conn, row_to_dict

router = APIRouter()


def _attach_company(cat: dict) -> dict:
    row = get_conn().execute(
        "SELECT name, sector, sub_sector, mcap_bucket FROM companies WHERE symbol=?",
        (cat["symbol"],),
    ).fetchone()
    cat["company_name"] = row["name"] if row else cat["symbol"]
    cat["sector"] = row["sector"] if row else None
    cat["mcap_bucket"] = row["mcap_bucket"] if row else None
    return cat


@router.get("/catalysts")
def list_catalysts(
    catalyst_type: str | None = None,
    sector: str | None = None,
    bucket: str | None = None,
    min_score: int = 0,
    symbol: str | None = None,
    days: int = Query(default=30, le=3650),
    watchlist_only: bool = False,
    include_negative: bool = False,
    limit: int = Query(default=100, le=500),
):
    conn = get_conn()
    clauses = ["c.score >= ?"]
    params: list = [min_score]
    if not include_negative:
        clauses.append("c.sentiment = 'positive'")
    if catalyst_type:
        clauses.append("c.catalyst_type = ?")
        params.append(catalyst_type)
    if symbol:
        clauses.append("c.symbol = ?")
        params.append(symbol.upper())
    if days:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
        clauses.append("c.event_date >= ?")
        params.append(cutoff)
    if sector:
        clauses.append("c.symbol IN (SELECT symbol FROM companies WHERE sector = ?)")
        params.append(sector)
    if bucket:
        clauses.append("c.symbol IN (SELECT symbol FROM companies WHERE mcap_bucket = ?)")
        params.append(bucket)
    if watchlist_only:
        clauses.append("c.symbol IN (SELECT symbol FROM watchlist)")
    params.append(limit)
    rows = conn.execute(
        f"""SELECT c.* FROM catalysts c WHERE {' AND '.join(clauses)}
            ORDER BY c.score DESC, c.event_date DESC LIMIT ?""",
        params,
    ).fetchall()
    return [_attach_company(row_to_dict(r)) for r in rows]


@router.get("/digest")
def daily_digest():
    """Top 10 catalysts of the last 24 hours — the morning briefing."""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    rows = get_conn().execute(
        """SELECT * FROM catalysts
           WHERE sentiment='positive' AND created_at >= ?
           ORDER BY score DESC LIMIT 10""",
        (cutoff,),
    ).fetchall()
    if not rows:  # quiet day / first run: fall back to the freshest events
        rows = get_conn().execute(
            """SELECT * FROM catalysts WHERE sentiment='positive'
               ORDER BY event_date DESC, score DESC LIMIT 10""",
        ).fetchall()
    return [_attach_company(row_to_dict(r)) for r in rows]


@router.get("/brewing")
def big_moves_brewing(min_catalysts: int = 2, days: int = 30, min_score: int = 50):
    """Companies with 2+ significant catalysts in the window — clustering."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    rows = get_conn().execute(
        """SELECT symbol, COUNT(*) as n, MAX(score) as top_score, AVG(score) as avg_score
           FROM catalysts
           WHERE sentiment='positive' AND event_date >= ? AND score >= ? AND symbol != 'UNKNOWN'
           GROUP BY symbol HAVING n >= ?
           ORDER BY n DESC, top_score DESC""",
        (cutoff, min_score, min_catalysts),
    ).fetchall()
    out = []
    for r in rows:
        cats = get_conn().execute(
            """SELECT * FROM catalysts WHERE symbol=? AND sentiment='positive'
               AND event_date >= ? ORDER BY score DESC LIMIT 5""",
            (r["symbol"], cutoff),
        ).fetchall()
        entry = {
            "symbol": r["symbol"],
            "catalyst_count": r["n"],
            "top_score": r["top_score"],
            "avg_score": round(r["avg_score"]),
            "catalysts": [_attach_company(row_to_dict(c)) for c in cats],
        }
        _attach_company(entry)
        out.append(entry)
    return out


@router.get("/history")
def history(days: int = Query(default=365, le=3650), limit: int = Query(default=200, le=1000)):
    """Past catalysts with the stock's price move since the catalyst date."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    rows = get_conn().execute(
        """SELECT * FROM catalysts WHERE event_date >= ? AND symbol != 'UNKNOWN'
           ORDER BY event_date DESC LIMIT ?""",
        (cutoff, limit),
    ).fetchall()
    out = []
    for r in rows:
        cat = _attach_company(row_to_dict(r))
        cat["price_move"] = price_move_since(cat["symbol"], cat["event_date"])
        out.append(cat)
    return out


@router.get("/meta")
def meta():
    """Filter options + app status for the frontend."""
    conn = get_conn()
    sectors = [r["sector"] for r in conn.execute(
        "SELECT DISTINCT sector FROM companies WHERE sector IS NOT NULL ORDER BY sector"
    ).fetchall()]
    types = [r["catalyst_type"] for r in conn.execute(
        "SELECT DISTINCT catalyst_type FROM catalysts ORDER BY catalyst_type"
    ).fetchall()]
    from ..config import llm_enabled
    from ..database import get_meta as gm
    return {
        "sectors": sectors,
        "catalyst_types": types,
        "buckets": ["micro", "small", "mid", "large"],
        "llm_enabled": llm_enabled(),
        "last_pipeline_run": gm("last_pipeline_run"),
    }
