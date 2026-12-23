"""Small local store for preferences the owner sets from chat, so calls and replies follow them.

Right now it holds the call greeting — the exact words the agent says when it picks up the owner's
phone call. Kept in ``<HERMES_HOME>/telegram-user/prefs.json`` so it survives restarts. Stdlib only."""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path

logger = logging.getLogger(__name__)
_lock = threading.Lock()
MAXLEN = 200


def home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "hermes")


def _path() -> Path:
    return home() / "telegram-user" / "prefs.json"


def load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def get(key: str, default: str = "") -> str:
    v = load().get(key)
    return v if isinstance(v, str) and v.strip() else default


def put(key: str, value: str) -> str:
    """Store one short preference; returns the trimmed value actually saved."""
    value = " ".join(str(value).split())[:MAXLEN]
    with _lock:
        data = load()
        data[key] = value
        p = _path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return value
