"""Aggressive event-level dedupe.

The same order win is typically reported by the exchange filing plus several
news sites. We collapse them into one catalyst card: token-signature overlap
within a +/-3-day window for the same symbol. Exchange filings are
authoritative — when a news item matches an existing catalyst, its link is
appended to the card's sources instead of creating a new card.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

from ..database import get_conn, tx

_STOP = {
    "the", "a", "an", "and", "or", "of", "for", "to", "in", "on", "with", "its",
    "ltd", "limited", "company", "india", "from", "has", "have", "announces",
    "announced", "informs", "regarding", "intimation", "crore", "lakh", "rs",
    "approx", "approximately", "worth", "about", "受",
}


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOP}


def signature(text: str) -> str:
    return " ".join(sorted(tokens(text)))


def find_duplicate(symbol: str | None, headline: str, event_date: str) -> int | None:
    """Return existing catalyst id if this looks like the same event."""
    if not symbol:
        return None
    try:
        d = datetime.fromisoformat(event_date)
    except ValueError:
        d = datetime.utcnow()
    lo = (d - timedelta(days=3)).date().isoformat()
    hi = (d + timedelta(days=3)).date().isoformat()
    rows = get_conn().execute(
        "SELECT id, dedupe_tokens FROM catalysts "
        "WHERE symbol=? AND event_date BETWEEN ? AND ?",
        (symbol, lo, hi),
    ).fetchall()
    new_tokens = tokens(headline)
    if not new_tokens:
        return None
    for row in rows:
        existing = set((row["dedupe_tokens"] or "").split())
        if not existing:
            continue
        overlap = len(new_tokens & existing) / len(new_tokens | existing)
        if overlap >= 0.45:
            return row["id"]
    return None


def merge_source(catalyst_id: int, source: str, url: str, headline: str) -> None:
    """Attach an additional source link to an existing catalyst card."""
    row = get_conn().execute("SELECT sources FROM catalysts WHERE id=?", (catalyst_id,)).fetchone()
    if not row:
        return
    sources = json.loads(row["sources"] or "[]")
    if any(s.get("url") == url for s in sources):
        return
    entry = {"source": source, "url": url, "headline": headline}
    # Exchange filings are authoritative — keep them at the front.
    if source in ("bse_announcements", "nse_announcements"):
        sources.insert(0, entry)
    else:
        sources.append(entry)
    with tx() as conn:
        conn.execute("UPDATE catalysts SET sources=? WHERE id=?", (json.dumps(sources), catalyst_id))
