"""CatalystDesk API — FastAPI entrypoint."""
from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .jobs.scheduler import shutdown_scheduler, start_scheduler
from .routes import admin, catalysts, companies, watchlist
from .seed import seed_if_needed

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Seed in the background so the API is responsive immediately on first run.
    threading.Thread(target=seed_if_needed, daemon=True).start()
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(title="CatalystDesk API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(catalysts.router, prefix="/api")
app.include_router(companies.router, prefix="/api")
app.include_router(watchlist.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/api/ping")
def ping():
    return {"ok": True}
