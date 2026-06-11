"""SQLite layer. Plain sqlite3 with WAL — no ORM needed at this scale."""
import json
import sqlite3
import threading
from contextlib import contextmanager

from .config import DB_PATH

_local = threading.local()

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    symbol TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    aliases TEXT NOT NULL DEFAULT '[]',          -- JSON list of name variations
    sector TEXT,
    sub_sector TEXT,
    description TEXT,                            -- plain-language "what it does"
    peers TEXT NOT NULL DEFAULT '[]',            -- JSON list of peer symbols
    market_cap_cr REAL,                          -- in INR crore
    mcap_bucket TEXT,                            -- micro/small/mid/large
    ttm_revenue_cr REAL,
    ttm_profit_cr REAL,
    op_margin_pct REAL,
    debt_cr REAL,
    promoter_holding_pct REAL,
    data_as_of TEXT
);

CREATE TABLE IF NOT EXISTS raw_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,                        -- scraper name
    source_uid TEXT NOT NULL UNIQUE,             -- stable id within source (dedupe re-fetches)
    symbol TEXT,                                 -- mapped NSE symbol, if resolved
    company_name_raw TEXT,
    headline TEXT NOT NULL,
    body TEXT,
    url TEXT,
    published_at TEXT,                           -- ISO timestamp
    fetched_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',      -- pending | analyzed | duplicate | skipped | error
    catalyst_id INTEGER
);

CREATE TABLE IF NOT EXISTS catalysts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    catalyst_type TEXT NOT NULL,
    sentiment TEXT NOT NULL DEFAULT 'positive',  -- positive | negative | neutral
    title TEXT NOT NULL,
    what_happened TEXT,
    why_it_matters TEXT,
    impact_sales TEXT,                           -- none/low/medium/high/game_changer
    impact_margin TEXT,
    impact_profit TEXT,
    timeframe TEXT,                              -- next_quarter | 2_4_quarters | 1_2_years
    score INTEGER NOT NULL DEFAULT 0,            -- 0-100 composite
    materiality INTEGER,                         -- 0-100 components
    certainty INTEGER,
    freshness INTEGER,
    caveats TEXT NOT NULL DEFAULT '[]',          -- JSON list of strings
    sources TEXT NOT NULL DEFAULT '[]',          -- JSON list of {source, url, headline}
    event_date TEXT,                             -- date the catalyst happened (ISO date)
    created_at TEXT NOT NULL,
    analysis_engine TEXT,                        -- 'claude' | 'heuristic'
    dedupe_tokens TEXT                           -- normalized token signature for clustering
);
CREATE INDEX IF NOT EXISTS idx_catalysts_symbol ON catalysts(symbol);
CREATE INDEX IF NOT EXISTS idx_catalysts_event_date ON catalysts(event_date);

CREATE TABLE IF NOT EXISTS watchlist (
    symbol TEXT PRIMARY KEY,
    added_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prices (
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    close REAL NOT NULL,
    PRIMARY KEY (symbol, date)
);

CREATE TABLE IF NOT EXISTS source_health (
    source TEXT PRIMARY KEY,
    last_run TEXT,
    last_success TEXT,
    last_error TEXT,
    last_items INTEGER DEFAULT 0,
    total_items INTEGER DEFAULT 0,
    status TEXT DEFAULT 'unknown'                -- ok | failing | unknown
);

CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def get_conn() -> sqlite3.Connection:
    conn = getattr(_local, "conn", None)
    if conn is None:
        conn = sqlite3.connect(DB_PATH, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        _local.conn = conn
    return conn


def init_db() -> None:
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()


@contextmanager
def tx():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    for key in ("aliases", "peers", "caveats", "sources"):
        if key in d and isinstance(d[key], str):
            try:
                d[key] = json.loads(d[key])
            except (json.JSONDecodeError, TypeError):
                pass
    return d


def get_meta(key: str) -> str | None:
    row = get_conn().execute("SELECT value FROM app_meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None


def set_meta(key: str, value: str) -> None:
    with tx() as conn:
        conn.execute(
            "INSERT INTO app_meta(key, value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
