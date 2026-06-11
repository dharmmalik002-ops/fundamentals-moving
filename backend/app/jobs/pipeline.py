"""Ingestion pipeline: fetch from all sources -> map tickers -> dedupe ->
LLM impact analysis -> store catalysts. One broken source never blocks the run.
"""
from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timedelta, timezone

from ..analysis import dedupe, llm, scoring
from ..analysis.ticker_map import resolve_symbol
from ..database import get_conn, row_to_dict, set_meta, tx
from ..scrapers.base import RawItem
from ..scrapers.registry import all_sources

log = logging.getLogger("catalystdesk.pipeline")

_run_lock = threading.Lock()
_running = False


def is_running() -> bool:
    return _running


def record_health(source: str, ok: bool, items: int = 0, error: str = "") -> None:
    now = datetime.now(timezone.utc).isoformat()
    with tx() as conn:
        conn.execute(
            """INSERT INTO source_health(source, last_run, last_success, last_error, last_items, total_items, status)
               VALUES(?,?,?,?,?,?,?)
               ON CONFLICT(source) DO UPDATE SET
                 last_run=excluded.last_run,
                 last_success=CASE WHEN ? THEN excluded.last_run ELSE source_health.last_success END,
                 last_error=CASE WHEN ? THEN '' ELSE excluded.last_error END,
                 last_items=excluded.last_items,
                 total_items=source_health.total_items + excluded.last_items,
                 status=excluded.status""",
            (source, now, now if ok else None, error, items, items,
             "ok" if ok else "failing", ok, ok),
        )


def store_raw_items(items: list[RawItem]) -> int:
    """Insert raw items, skipping already-seen source_uids. Returns inserted count."""
    inserted = 0
    now = datetime.now(timezone.utc).isoformat()
    with tx() as conn:
        for it in items:
            symbol = it.symbol or resolve_symbol(it.company_name_raw, it.headline)
            cur = conn.execute(
                """INSERT OR IGNORE INTO raw_items
                   (source, source_uid, symbol, company_name_raw, headline, body, url, published_at, fetched_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (it.source, it.source_uid, symbol, it.company_name_raw,
                 it.headline, it.body, it.url, it.published_at.isoformat(), now),
            )
            inserted += cur.rowcount
    return inserted


def fetch_all(since: datetime) -> dict[str, int]:
    """Run every registered source; record per-source health."""
    counts: dict[str, int] = {}
    for source in all_sources():
        try:
            items = source.fetch(since)
            n = store_raw_items(items)
            record_health(source.name, ok=True, items=n)
            counts[source.name] = n
            log.info("source %s: %d new items", source.name, n)
        except Exception as exc:
            record_health(source.name, ok=False, error=str(exc)[:500])
            counts[source.name] = -1
            log.warning("source %s failed: %s", source.name, exc)
    return counts


def get_company(symbol: str | None) -> dict | None:
    if not symbol:
        return None
    row = get_conn().execute("SELECT * FROM companies WHERE symbol=?", (symbol,)).fetchone()
    return row_to_dict(row) if row else None


def analyze_pending(limit: int = 300) -> int:
    """Analyze pending raw items into catalyst cards. Returns # of new catalysts."""
    rows = get_conn().execute(
        "SELECT * FROM raw_items WHERE status='pending' ORDER BY published_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    created = 0
    for row in rows:
        try:
            created += _process_item(dict(row))
        except Exception as exc:
            log.error("item %s failed: %s", row["id"], exc)
            with tx() as conn:
                conn.execute("UPDATE raw_items SET status='error' WHERE id=?", (row["id"],))
    return created


def _process_item(item: dict) -> int:
    event_date = (item.get("published_at") or datetime.now(timezone.utc).isoformat())[:10]

    # Dedupe BEFORE spending LLM tokens.
    dup_id = dedupe.find_duplicate(item["symbol"], item["headline"], event_date)
    if dup_id:
        dedupe.merge_source(dup_id, item["source"], item["url"] or "", item["headline"])
        with tx() as conn:
            conn.execute(
                "UPDATE raw_items SET status='duplicate', catalyst_id=? WHERE id=?",
                (dup_id, item["id"]),
            )
        return 0

    company = get_company(item["symbol"])
    result = llm.analyze(item["headline"], item.get("body") or "", item["source"], company)

    if not result.get("is_catalyst"):
        with tx() as conn:
            conn.execute("UPDATE raw_items SET status='skipped' WHERE id=?", (item["id"],))
        return 0

    freshness = scoring.freshness_score(item.get("published_at"))
    materiality = int(result.get("materiality") or 0)
    certainty = int(result.get("certainty") or 0)
    score = scoring.composite_score(materiality, certainty, freshness)
    sources = [{"source": item["source"], "url": item.get("url") or "", "headline": item["headline"]}]

    with tx() as conn:
        cur = conn.execute(
            """INSERT INTO catalysts
               (symbol, catalyst_type, sentiment, title, what_happened, why_it_matters,
                impact_sales, impact_margin, impact_profit, timeframe, score,
                materiality, certainty, freshness, caveats, sources, event_date,
                created_at, analysis_engine, dedupe_tokens)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                item["symbol"] or "UNKNOWN",
                result["catalyst_type"],
                result.get("sentiment", "positive"),
                result["title"],
                result["what_happened"],
                result["why_it_matters"],
                result["impact_sales"],
                result["impact_margin"],
                result["impact_profit"],
                result["timeframe"],
                score,
                materiality,
                certainty,
                freshness,
                json.dumps(result.get("caveats", [])),
                json.dumps(sources),
                event_date,
                datetime.now(timezone.utc).isoformat(),
                result.get("analysis_engine", "unknown"),
                dedupe.signature(item["headline"]),
            ),
        )
        conn.execute(
            "UPDATE raw_items SET status='analyzed', catalyst_id=? WHERE id=?",
            (cur.lastrowid, item["id"]),
        )
    return 1


def run_pipeline(days: int = 2) -> dict:
    """Full run: fetch -> analyze -> update prices. Serialized via lock."""
    global _running
    if not _run_lock.acquire(blocking=False):
        return {"status": "already_running"}
    _running = True
    started = datetime.now(timezone.utc)
    try:
        since = started - timedelta(days=days)
        fetch_counts = fetch_all(since)
        new_catalysts = analyze_pending()
        try:
            from ..data.prices import update_prices_for_catalysts
            prices_updated = update_prices_for_catalysts()
        except Exception as exc:
            log.warning("price update failed: %s", exc)
            prices_updated = 0
        set_meta("last_pipeline_run", started.isoformat())
        return {
            "status": "ok",
            "started": started.isoformat(),
            "sources": fetch_counts,
            "new_catalysts": new_catalysts,
            "prices_updated": prices_updated,
        }
    finally:
        _running = False
        _run_lock.release()
