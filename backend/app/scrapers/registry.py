"""Registry of all active data sources.

Add new sources here after implementing them (see base.py docstring).
Order matters only for display; each source runs independently.
"""
from __future__ import annotations

from .base import Source
from .bse_announcements import BSEAnnouncements
from .bulk_deals import BulkBlockDeals
from .nse_announcements import NSEAnnouncements
from .ratings import RatingActions
from .rss_news import NewsRSS


def all_sources() -> list[Source]:
    return [
        BSEAnnouncements(),   # primary
        NSEAnnouncements(),
        BulkBlockDeals(),
        NewsRSS(),
        RatingActions(),
    ]
