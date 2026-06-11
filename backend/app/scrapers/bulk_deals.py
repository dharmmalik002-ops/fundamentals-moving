"""NSE bulk & block deals — marquee investor entries often show up here."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone

from .base import RawItem, Source

log = logging.getLogger("catalystdesk.scrapers.deals")

HOME = "https://www.nseindia.com"
API = "https://www.nseindia.com/api/historicalOR/bulk-block-short-deals"


class BulkBlockDeals(Source):
    name = "bulk_block_deals"

    def fetch(self, since: datetime) -> list[RawItem]:
        ist = timezone(timedelta(hours=5, minutes=30))
        params = {
            "optionType": "bulk_deals",
            "from": since.astimezone(ist).strftime("%d-%m-%Y"),
            "to": datetime.now(ist).strftime("%d-%m-%Y"),
        }
        headers = {
            "Referer": "https://www.nseindia.com/report-detail/display-bulk-and-block-deals",
            "Accept": "application/json, text/plain, */*",
        }
        items: list[RawItem] = []
        with self.http_client(headers=headers) as client:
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
                    time.sleep(2 ** (attempt + 1))
                    log.warning("bulk deals attempt %s failed: %s", attempt + 1, exc)
            if data is None:
                raise RuntimeError("NSE bulk deals unreachable after retries")

        for row in data.get("data", []):
            if (row.get("BD_BUY_SELL") or "").upper() != "BUY":
                continue  # only buys are positive-catalyst candidates
            symbol = (row.get("BD_SYMBOL") or "").strip()
            client_name = (row.get("BD_CLIENT_NAME") or "").strip()
            qty = row.get("BD_QTY_TRD")
            price = row.get("BD_TP_WATP")
            date_str = (row.get("BD_DT_DATE") or "").strip()
            headline = (
                f"Bulk deal: {client_name} bought {qty} shares of {symbol} at ~Rs {price}"
            )
            try:
                from dateutil import parser as dtparse
                published_at = dtparse.parse(date_str).replace(tzinfo=ist)
            except (ValueError, TypeError):
                published_at = datetime.now(timezone.utc)
            items.append(
                RawItem(
                    source=self.name,
                    source_uid=f"bulkdeal:{date_str}:{symbol}:{client_name}:{qty}",
                    headline=headline,
                    body=f"Buyer: {client_name}. Quantity: {qty}. Avg price: {price}.",
                    url="https://www.nseindia.com/report-detail/display-bulk-and-block-deals",
                    company_name_raw=(row.get("BD_SCRIP_NAME") or "").strip(),
                    symbol=symbol or None,
                    published_at=published_at,
                )
            )
        return items
