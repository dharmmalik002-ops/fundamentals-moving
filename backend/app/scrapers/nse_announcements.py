"""NSE corporate announcements.

NSE actively blocks naive scrapers. We warm a session against the homepage
to collect cookies, send browser-like headers, rate-limit, and retry with
backoff. If NSE still blocks (common from datacenter IPs) the source fails
gracefully and BSE remains the primary feed.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from dateutil import parser as dtparse

from .base import RawItem, Source

log = logging.getLogger("catalystdesk.scrapers.nse")

HOME = "https://www.nseindia.com"
API = "https://www.nseindia.com/api/corporate-announcements"


class NSEAnnouncements(Source):
    name = "nse_announcements"

    def fetch(self, since: datetime) -> list[RawItem]:
        headers = {
            "Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements",
            "Accept": "application/json, text/plain, */*",
            "X-Requested-With": "XMLHttpRequest",
        }
        from_date = since.astimezone(timezone(timedelta(hours=5, minutes=30)))
        to_date = datetime.now(timezone(timedelta(hours=5, minutes=30)))
        params = {
            "index": "equities",
            "from_date": from_date.strftime("%d-%m-%Y"),
            "to_date": to_date.strftime("%d-%m-%Y"),
        }
        with self.http_client(headers=headers) as client:
            # Warm up: NSE requires cookies set by the main site.
            client.get(HOME)
            time.sleep(1.0)
            data = None
            for attempt in range(3):
                try:
                    resp = client.get(API, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                    break
                except Exception as exc:
                    wait = 2 ** (attempt + 1)
                    log.warning("NSE attempt %s failed (%s); retrying in %ss", attempt + 1, exc, wait)
                    time.sleep(wait)
            if data is None:
                raise RuntimeError("NSE announcements unreachable after retries")

        items: list[RawItem] = []
        rows = data if isinstance(data, list) else data.get("data", [])
        for row in rows:
            desc = (row.get("desc") or "").strip()
            details = (row.get("attchmntText") or "").strip()
            published = row.get("an_dt") or row.get("sort_date") or ""
            try:
                published_at = dtparse.parse(published)
                if published_at.tzinfo is None:
                    published_at = published_at.replace(
                        tzinfo=timezone(timedelta(hours=5, minutes=30))
                    )
            except (ValueError, TypeError):
                published_at = datetime.now(timezone.utc)
            uid = f"nse:{row.get('seq_id') or (row.get('symbol'), published, desc[:60])}"
            items.append(
                RawItem(
                    source=self.name,
                    source_uid=uid,
                    headline=f"{desc}: {details[:200]}" if details else desc,
                    body=details,
                    url=row.get("attchmntFile") or HOME,
                    company_name_raw=(row.get("sm_name") or "").strip(),
                    symbol=(row.get("symbol") or "").strip() or None,
                    published_at=published_at,
                )
            )
        return items
