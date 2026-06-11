"""Common scraper interface.

To add a new data source:
  1. Create a file in this package with a class subclassing `Source`.
  2. Implement `name` and `fetch(since)` returning a list of `RawItem`s.
  3. Register it in `registry.py`.

A source that raises is logged into source_health and skipped — one broken
source never blocks the pipeline.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

import httpx

from ..config import get_config

log = logging.getLogger("catalystdesk.scrapers")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


@dataclass
class RawItem:
    source: str
    source_uid: str            # stable unique id within the source
    headline: str
    body: str = ""
    url: str = ""
    company_name_raw: str = ""
    symbol: str | None = None  # set if the source already knows the ticker
    published_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class Source:
    """Base class for all data sources."""

    name: str = "base"

    def fetch(self, since: datetime) -> list[RawItem]:
        raise NotImplementedError

    # --- shared helpers -------------------------------------------------

    def http_client(self, **kwargs) -> httpx.Client:
        cfg = get_config()
        timeout = cfg["ingestion"]["request_timeout_seconds"]
        headers = {
            "User-Agent": UA,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
        }
        headers.update(kwargs.pop("headers", {}))
        return httpx.Client(timeout=timeout, headers=headers, follow_redirects=True, **kwargs)
