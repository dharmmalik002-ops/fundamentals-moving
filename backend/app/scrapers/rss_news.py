"""Financial news RSS feeds, pre-filtered by catalyst keywords.

Feeds are configured in config.yaml (`rss_feeds`); keywords in
`catalyst_keywords`. Only headlines matching at least one keyword are kept —
news is a secondary source, exchange filings stay authoritative.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

import feedparser
from dateutil import parser as dtparse

from ..config import get_config
from .base import RawItem, Source

log = logging.getLogger("catalystdesk.scrapers.rss")


class NewsRSS(Source):
    name = "news_rss"

    def fetch(self, since: datetime) -> list[RawItem]:
        cfg = get_config()
        keywords = [k.lower() for k in cfg["catalyst_keywords"]]
        max_items = cfg["ingestion"]["rss_max_items_per_feed"]
        items: list[RawItem] = []
        failures = []

        with self.http_client() as client:
            for feed_cfg in cfg["rss_feeds"]:
                try:
                    resp = client.get(feed_cfg["url"])
                    resp.raise_for_status()
                    parsed = feedparser.parse(resp.content)
                except Exception as exc:
                    log.warning("RSS feed %s failed: %s", feed_cfg["name"], exc)
                    failures.append(feed_cfg["name"])
                    continue

                for entry in parsed.entries[:max_items]:
                    title = (entry.get("title") or "").strip()
                    summary = (entry.get("summary") or "").strip()
                    text = f"{title} {summary}".lower()
                    if not any(kw in text for kw in keywords):
                        continue
                    published_at = self._entry_date(entry)
                    if published_at < since:
                        continue
                    link = entry.get("link") or ""
                    uid = hashlib.sha1((link or title).encode()).hexdigest()[:16]
                    items.append(
                        RawItem(
                            source=self.name,
                            source_uid=f"rss:{uid}",
                            headline=title,
                            body=summary,
                            url=link,
                            published_at=published_at,
                        )
                    )

        if failures and not items:
            raise RuntimeError(f"All RSS feeds failed: {', '.join(failures)}")
        return items

    @staticmethod
    def _entry_date(entry) -> datetime:
        for key in ("published", "updated"):
            if entry.get(key):
                try:
                    dt = dtparse.parse(entry[key])
                    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                except (ValueError, TypeError):
                    pass
        return datetime.now(timezone.utc)
