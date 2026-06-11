"""Map raw company names from announcements/news to NSE symbols.

Uses the companies master table: exact alias containment first, then fuzzy
matching with rapidfuzz as a fallback. Returns None when not confident —
unmapped items are kept but shown without company context.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from rapidfuzz import fuzz

from ..database import get_conn

_SUFFIX_RE = re.compile(
    r"\b(limited|ltd\.?|india|industries|corporation|corp\.?|company|co\.?|pvt\.?|private)\b",
    re.I,
)


def _norm(s: str) -> str:
    s = _SUFFIX_RE.sub(" ", s.lower())
    s = re.sub(r"[^a-z0-9& ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


@lru_cache(maxsize=1)
def _alias_index() -> list[tuple[str, str]]:
    """[(normalized_alias, symbol), ...] sorted longest-alias-first."""
    rows = get_conn().execute("SELECT symbol, name, aliases FROM companies").fetchall()
    index: list[tuple[str, str]] = []
    for row in rows:
        names = [row["name"]] + json.loads(row["aliases"] or "[]")
        for n in names:
            norm = _norm(n)
            if len(norm) >= 3:
                index.append((norm, row["symbol"]))
    index.sort(key=lambda t: -len(t[0]))
    return index


def invalidate_cache() -> None:
    _alias_index.cache_clear()


def resolve_symbol(company_name_raw: str, headline: str = "") -> str | None:
    # 1) exact alias containment in the explicit company-name field
    if company_name_raw:
        norm = _norm(company_name_raw)
        for alias, symbol in _alias_index():
            if alias in norm or norm in alias:
                return symbol
        # 2) fuzzy match on the name field
        best_sym, best_score = None, 0.0
        for alias, symbol in _alias_index():
            score = fuzz.token_set_ratio(norm, alias)
            if score > best_score:
                best_sym, best_score = symbol, score
        if best_score >= 90:
            return best_sym
    # 3) alias containment in the headline (news items carry no name field)
    if headline:
        norm_h = _norm(headline)
        for alias, symbol in _alias_index():
            if f" {alias} " in f" {norm_h} ":
                return symbol
    return None
