"""BSE corporate announcements — the primary, most scraper-friendly source.

Uses the public JSON API that powers bseindia.com's announcements page.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from dateutil import parser as dtparse

from .base import RawItem, Source

log = logging.getLogger("catalystdesk.scrapers.bse")

API = "https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w"
PDF_BASE = "https://www.bseindia.com/xml-data/corpfiling/AttachLive/"


class BSEAnnouncements(Source):
    name = "bse_announcements"

    def fetch(self, since: datetime) -> list[RawItem]:
        items: list[RawItem] = []
        headers = {
            "Referer": "https://www.bseindia.com/corporates/ann.html",
            "Origin": "https://www.bseindia.com",
            "Accept": "application/json, text/plain, */*",
        }
        days = max(1, (datetime.now(timezone.utc) - since).days)
        with self.http_client(headers=headers) as client:
            for offset in range(days + 1):
                day = (datetime.now(timezone.utc) - timedelta(days=offset)).strftime("%Y%m%d")
                page = 1
                while page <= 10:  # safety cap per day
                    params = {
                        "pageno": page,
                        "strCat": "Company Update",
                        "strPrevDate": day,
                        "strScrip": "",
                        "strSearch": "P",
                        "strToDate": day,
                        "strType": "C",
                        "subcategory": "-1",
                    }
                    try:
                        resp = client.get(API, params=params)
                        resp.raise_for_status()
                        data = resp.json()
                    except Exception as exc:  # one bad day shouldn't kill the rest
                        log.warning("BSE fetch failed for %s page %s: %s", day, page, exc)
                        break
                    table = data.get("Table") or []
                    if not table:
                        break
                    for row in table:
                        items.append(self._to_item(row))
                    page += 1
                    time.sleep(0.5)  # be polite
        return items

    def _to_item(self, row: dict) -> RawItem:
        news_id = str(row.get("NEWSID") or row.get("NEWS_ID") or "")
        headline = (row.get("HEADLINE") or row.get("NEWSSUB") or "").strip()
        attachment = (row.get("ATTACHMENTNAME") or "").strip()
        url = PDF_BASE + attachment if attachment else "https://www.bseindia.com/corporates/ann.html"
        published = row.get("NEWS_DT") or row.get("DT_TM") or ""
        try:
            published_at = dtparse.parse(published)
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
        except (ValueError, TypeError):
            published_at = datetime.now(timezone.utc)
        return RawItem(
            source=self.name,
            source_uid=f"bse:{news_id or headline[:80]}",
            headline=headline,
            body=(row.get("MORE") or "").strip(),
            url=url,
            company_name_raw=(row.get("SLONGNAME") or row.get("SNAME") or "").strip(),
            published_at=published_at,
        )
