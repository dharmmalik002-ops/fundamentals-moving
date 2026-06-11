"""Claude-powered impact analysis with structured JSON output.

Falls back to the deterministic heuristic analyzer when no API key is set or
when the API call fails, so ingestion never blocks on the LLM.
"""
from __future__ import annotations

import json
import logging

from ..config import anthropic_api_key, get_config
from . import heuristic
from .prompts import ANALYSIS_SCHEMA, SYSTEM_PROMPT, build_user_prompt

log = logging.getLogger("catalystdesk.llm")

_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    return _client


def analyze(headline: str, body: str, source: str, company: dict | None) -> dict:
    """Return the structured analysis dict (see ANALYSIS_SCHEMA) + engine tag."""
    if not anthropic_api_key():
        result = heuristic.analyze(headline, body, source, company)
        result["analysis_engine"] = "heuristic"
        return result

    cfg = get_config()["llm"]
    try:
        client = _get_client()
        response = client.messages.create(
            model=cfg["model"],
            max_tokens=cfg["max_tokens"],
            system=[{
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},  # same prefix across all items in a run
            }],
            messages=[{"role": "user", "content": build_user_prompt(headline, body, source, company)}],
            output_config={"format": {"type": "json_schema", "schema": ANALYSIS_SCHEMA}},
        )
        if response.stop_reason == "refusal":
            log.warning("Claude refused analysis for: %s", headline[:80])
            result = heuristic.analyze(headline, body, source, company)
            result["analysis_engine"] = "heuristic"
            return result
        text = next(b.text for b in response.content if b.type == "text")
        result = json.loads(text)
        result["analysis_engine"] = "claude"
        return result
    except Exception as exc:
        log.error("LLM analysis failed (%s); falling back to heuristic", exc)
        result = heuristic.analyze(headline, body, source, company)
        result["analysis_engine"] = "heuristic"
        return result
