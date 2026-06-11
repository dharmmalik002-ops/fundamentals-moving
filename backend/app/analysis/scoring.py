"""Catalyst Score (0-100): materiality x certainty x freshness composite."""
from __future__ import annotations

from datetime import datetime, timezone

from dateutil import parser as dtparse

WEIGHTS = {"materiality": 0.5, "certainty": 0.3, "freshness": 0.2}


def freshness_score(event_date: str | None) -> int:
    if not event_date:
        return 50
    try:
        d = dtparse.parse(event_date)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return 50
    age_days = max(0.0, (datetime.now(timezone.utc) - d).total_seconds() / 86400)
    if age_days <= 1:
        return 100
    if age_days <= 3:
        return 85
    if age_days <= 7:
        return 65
    if age_days <= 14:
        return 45
    if age_days <= 30:
        return 25
    return 10


def composite_score(materiality: int, certainty: int, freshness: int) -> int:
    score = (
        WEIGHTS["materiality"] * materiality
        + WEIGHTS["certainty"] * certainty
        + WEIGHTS["freshness"] * freshness
    )
    return max(0, min(100, round(score)))
