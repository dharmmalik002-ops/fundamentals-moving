"""Watchlist CRUD + watchlist alerts (new High/Game-Changer catalysts)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from ..database import get_conn, row_to_dict, tx

router = APIRouter()


@router.get("/watchlist")
def get_watchlist():
    rows = get_conn().execute(
        """SELECT w.symbol, w.added_at, c.name, c.sector, c.mcap_bucket
           FROM watchlist w LEFT JOIN companies c ON c.symbol = w.symbol
           ORDER BY w.added_at DESC"""
    ).fetchall()
    out = []
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).date().isoformat()
    for r in rows:
        d = dict(r)
        hot = get_conn().execute(
            """SELECT COUNT(*) AS n FROM catalysts
               WHERE symbol=? AND sentiment='positive' AND event_date >= ?
               AND (impact_profit IN ('high','game_changer') OR impact_sales IN ('high','game_changer'))""",
            (r["symbol"], cutoff),
        ).fetchone()
        d["hot_catalysts_7d"] = hot["n"]
        latest = get_conn().execute(
            "SELECT * FROM catalysts WHERE symbol=? AND sentiment='positive' ORDER BY event_date DESC LIMIT 1",
            (r["symbol"],),
        ).fetchone()
        d["latest_catalyst"] = row_to_dict(latest) if latest else None
        out.append(d)
    return out


@router.post("/watchlist/{symbol}")
def add(symbol: str):
    symbol = symbol.upper()
    exists = get_conn().execute("SELECT 1 FROM companies WHERE symbol=?", (symbol,)).fetchone()
    if not exists:
        raise HTTPException(404, f"Unknown symbol {symbol}")
    with tx() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO watchlist(symbol, added_at) VALUES(?,?)",
            (symbol, datetime.now(timezone.utc).isoformat()),
        )
    return {"ok": True}


@router.delete("/watchlist/{symbol}")
def remove(symbol: str):
    with tx() as conn:
        conn.execute("DELETE FROM watchlist WHERE symbol=?", (symbol.upper(),))
    return {"ok": True}
