"""APScheduler daily job — runs the full pipeline every morning (IST)."""
from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from ..config import get_config
from .pipeline import run_pipeline

log = logging.getLogger("catalystdesk.scheduler")

_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    cfg = get_config()["scheduler"]
    _scheduler = BackgroundScheduler(timezone=cfg["timezone"])
    _scheduler.add_job(
        lambda: run_pipeline(days=2),
        CronTrigger(hour=cfg["daily_run_hour"], minute=cfg["daily_run_minute"]),
        id="daily_ingest",
        replace_existing=True,
    )
    _scheduler.start()
    log.info(
        "daily ingest scheduled at %02d:%02d %s",
        cfg["daily_run_hour"], cfg["daily_run_minute"], cfg["timezone"],
    )
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
