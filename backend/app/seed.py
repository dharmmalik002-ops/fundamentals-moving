"""First-run seeding.

1. Loads the bundled company master list into the companies table.
2. Tries a live ingest of the last `seed_days` days (BSE primary).
3. If the live fetch produced no catalysts (offline / blocked network), loads
   bundled DEMO announcements so the UI isn't empty — clearly tagged 'demo'.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from .analysis.ticker_map import invalidate_cache
from .config import SEED_DIR, get_config
from .database import get_conn, get_meta, set_meta, tx
from .jobs.pipeline import analyze_pending, run_pipeline, store_raw_items
from .scrapers.base import RawItem

log = logging.getLogger("catalystdesk.seed")


def load_companies() -> int:
    with open(SEED_DIR / "companies.json") as f:
        data = json.load(f)
    as_of = data["data_as_of"]
    with tx() as conn:
        for c in data["companies"]:
            conn.execute(
                """INSERT INTO companies
                   (symbol, name, aliases, sector, sub_sector, description, peers,
                    market_cap_cr, mcap_bucket, ttm_revenue_cr, ttm_profit_cr,
                    op_margin_pct, debt_cr, promoter_holding_pct, data_as_of)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(symbol) DO UPDATE SET
                     name=excluded.name, aliases=excluded.aliases, sector=excluded.sector,
                     sub_sector=excluded.sub_sector, description=excluded.description,
                     peers=excluded.peers, market_cap_cr=excluded.market_cap_cr,
                     mcap_bucket=excluded.mcap_bucket, ttm_revenue_cr=excluded.ttm_revenue_cr,
                     ttm_profit_cr=excluded.ttm_profit_cr, op_margin_pct=excluded.op_margin_pct,
                     debt_cr=excluded.debt_cr, promoter_holding_pct=excluded.promoter_holding_pct,
                     data_as_of=excluded.data_as_of""",
                (
                    c["symbol"], c["name"], json.dumps(c.get("aliases", [])),
                    c.get("sector"), c.get("sub_sector"), c.get("description"),
                    json.dumps(c.get("peers", [])), c.get("market_cap_cr"),
                    c.get("bucket"), c.get("ttm_revenue_cr"), c.get("ttm_profit_cr"),
                    c.get("op_margin_pct"), c.get("debt_cr"),
                    c.get("promoter_holding_pct"), as_of,
                ),
            )
    invalidate_cache()
    return len(data["companies"])


def load_demo_announcements() -> int:
    with open(SEED_DIR / "demo_announcements.json") as f:
        data = json.load(f)
    items = []
    now = datetime.now(timezone.utc)
    for d in data["items"]:
        published = now - timedelta(days=d["days_ago"], hours=3)
        items.append(
            RawItem(
                source="demo",
                source_uid=f"demo:{d['symbol']}:{d['days_ago']}:{d['headline'][:40]}",
                headline=d["headline"],
                body=d.get("body", ""),
                url="https://www.bseindia.com/corporates/ann.html",
                company_name_raw=d["company"],
                symbol=d["symbol"],
                published_at=published,
            )
        )
    return store_raw_items(items)


def seed_if_needed() -> None:
    n = load_companies()
    log.info("companies master: %d entries loaded", n)

    if get_meta("seeded") == "1":
        return

    seed_days = get_config()["ingestion"]["seed_days"]
    log.info("first run — ingesting last %d days (live sources)...", seed_days)
    try:
        result = run_pipeline(days=seed_days)
        live_catalysts = result.get("new_catalysts", 0)
    except Exception as exc:
        log.warning("live seed ingest failed: %s", exc)
        live_catalysts = 0

    if live_catalysts == 0:
        log.info("no live catalysts (offline?) — loading bundled demo announcements")
        load_demo_announcements()
        analyze_pending()

    set_meta("seeded", "1")
