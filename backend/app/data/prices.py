"""EOD prices from NSE bhavcopy — used by the history/backtest view.

We fetch the daily bhavcopy CSV for recent trading days and store closes for
symbols that have catalysts, so the UI can show "price move since catalyst".
Graceful: failures just leave moves blank.
"""
from __future__ import annotations

import csv
import io
import logging
import zipfile
from datetime import date, datetime, timedelta

import httpx

from ..database import get_conn, tx
from ..scrapers.base import UA

log = logging.getLogger("catalystdesk.prices")

# New-format bhavcopy (BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip)
BHAV_URL = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{ymd}_F_0000.csv.zip"


def _fetch_bhavcopy(day: date) -> dict[str, float]:
    """Return {symbol: close} for one trading day. Raises on failure."""
    url = BHAV_URL.format(ymd=day.strftime("%Y%m%d"))
    headers = {"User-Agent": UA, "Referer": "https://www.nseindia.com/"}
    with httpx.Client(timeout=30, headers=headers, follow_redirects=True) as client:
        resp = client.get(url)
        resp.raise_for_status()
        zf = zipfile.ZipFile(io.BytesIO(resp.content))
        name = zf.namelist()[0]
        text = zf.read(name).decode("utf-8", errors="replace")
    closes: dict[str, float] = {}
    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        # New format columns: TckrSymb, SctySrs, ClsPric
        series = (row.get("SctySrs") or row.get(" SERIES") or "").strip()
        if series not in ("EQ", "BE"):
            continue
        symbol = (row.get("TckrSymb") or row.get("SYMBOL") or "").strip()
        close = row.get("ClsPric") or row.get("CLOSE")
        if symbol and close:
            try:
                closes[symbol] = float(close)
            except ValueError:
                pass
    return closes


def update_prices_for_catalysts(lookback_days: int = 45) -> int:
    """Store closes for the last N calendar days for catalyst symbols."""
    symbols = {
        r["symbol"]
        for r in get_conn().execute(
            "SELECT DISTINCT symbol FROM catalysts WHERE symbol != 'UNKNOWN'"
        ).fetchall()
    }
    if not symbols:
        return 0

    have_dates = {
        r["date"]
        for r in get_conn().execute("SELECT DISTINCT date FROM prices").fetchall()
    }
    stored = 0
    today = date.today()
    failures = 0
    for offset in range(lookback_days):
        day = today - timedelta(days=offset)
        if day.weekday() >= 5 or day.isoformat() in have_dates:
            continue
        try:
            closes = _fetch_bhavcopy(day)
        except Exception:
            failures += 1
            if failures >= 5:  # market holiday gaps are fine; persistent failure isn't
                log.warning("bhavcopy unreachable; stopping price update early")
                break
            continue
        with tx() as conn:
            for sym in symbols:
                if sym in closes:
                    conn.execute(
                        "INSERT OR REPLACE INTO prices(symbol, date, close) VALUES(?,?,?)",
                        (sym, day.isoformat(), closes[sym]),
                    )
                    stored += 1
    return stored


def price_move_since(symbol: str, event_date: str) -> dict | None:
    """% move from the first close on/after event_date to the latest close."""
    conn = get_conn()
    base = conn.execute(
        "SELECT date, close FROM prices WHERE symbol=? AND date>=? ORDER BY date ASC LIMIT 1",
        (symbol, event_date),
    ).fetchone()
    latest = conn.execute(
        "SELECT date, close FROM prices WHERE symbol=? ORDER BY date DESC LIMIT 1",
        (symbol,),
    ).fetchone()
    if not base or not latest or base["close"] == 0 or latest["date"] <= base["date"]:
        return None
    return {
        "base_date": base["date"],
        "base_close": base["close"],
        "latest_date": latest["date"],
        "latest_close": latest["close"],
        "move_pct": round(100.0 * (latest["close"] - base["close"]) / base["close"], 2),
    }
