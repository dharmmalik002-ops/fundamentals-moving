"""Credit rating actions (CRISIL / ICRA) — upgrades are deleveraging catalysts.

Rating agency sites change markup frequently and have no stable public API,
so this source does a best-effort scrape of the listing pages configured in
config.yaml (`rating_pages`), keeping only anchors that look like upgrade
announcements. Failures are logged to source health and never block the run.
"""
from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime

from ..config import get_config
from .base import RawItem, Source

log = logging.getLogger("catalystdesk.scrapers.ratings")

UPGRADE_RE = re.compile(r"upgrad|revised.{0,20}(upward|positive)|outlook.{0,20}positive", re.I)
ANCHOR_RE = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")


class RatingActions(Source):
    name = "rating_actions"

    def fetch(self, since: datetime) -> list[RawItem]:
        cfg = get_config()
        items: list[RawItem] = []
        failures = []
        with self.http_client() as client:
            for page in cfg.get("rating_pages", []):
                try:
                    resp = client.get(page["url"])
                    resp.raise_for_status()
                    html = resp.text
                except Exception as exc:
                    log.warning("rating page %s failed: %s", page["name"], exc)
                    failures.append(page["name"])
                    continue
                for href, inner in ANCHOR_RE.findall(html):
                    text = TAG_RE.sub(" ", inner)
                    text = re.sub(r"\s+", " ", text).strip()
                    if len(text) < 15 or not UPGRADE_RE.search(text):
                        continue
                    url = href if href.startswith("http") else page["url"].rstrip("/") + "/" + href.lstrip("/")
                    uid = hashlib.sha1(url.encode()).hexdigest()[:16]
                    items.append(
                        RawItem(
                            source=self.name,
                            source_uid=f"rating:{uid}",
                            headline=f"[{page['name']}] {text[:240]}",
                            body=text,
                            url=url,
                        )
                    )
        if failures and not items:
            raise RuntimeError(f"All rating pages failed: {', '.join(failures)}")
        return items
