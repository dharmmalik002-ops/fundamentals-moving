"""Central configuration: config.yaml + environment variables."""
import os
from functools import lru_cache
from pathlib import Path

import yaml

BACKEND_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(os.environ.get("CATALYSTDESK_CONFIG", BACKEND_DIR / "config.yaml"))
DB_PATH = Path(os.environ.get("CATALYSTDESK_DB", BACKEND_DIR / "catalystdesk.db"))
SEED_DIR = BACKEND_DIR / "seed"


@lru_cache(maxsize=1)
def get_config() -> dict:
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def anthropic_api_key() -> str | None:
    return os.environ.get("ANTHROPIC_API_KEY") or None


def llm_enabled() -> bool:
    return anthropic_api_key() is not None
