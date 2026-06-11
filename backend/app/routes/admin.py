"""Admin: source health + manual 'Refresh Now'."""
from __future__ import annotations

import threading

from fastapi import APIRouter

from ..database import get_conn
from ..jobs import pipeline

router = APIRouter()


@router.get("/admin/health")
def source_health():
    rows = get_conn().execute("SELECT * FROM source_health ORDER BY source").fetchall()
    counts = get_conn().execute(
        """SELECT
             (SELECT COUNT(*) FROM raw_items) AS raw_items,
             (SELECT COUNT(*) FROM raw_items WHERE status='pending') AS pending,
             (SELECT COUNT(*) FROM catalysts) AS catalysts,
             (SELECT COUNT(*) FROM companies) AS companies,
             (SELECT COUNT(DISTINCT date) FROM prices) AS price_days"""
    ).fetchone()
    return {
        "sources": [dict(r) for r in rows],
        "totals": dict(counts),
        "pipeline_running": pipeline.is_running(),
    }


@router.post("/admin/refresh")
def refresh_now(days: int = 2):
    """Kick a full pipeline run in the background and return immediately."""
    if pipeline.is_running():
        return {"status": "already_running"}
    threading.Thread(target=pipeline.run_pipeline, kwargs={"days": days}, daemon=True).start()
    return {"status": "started"}
