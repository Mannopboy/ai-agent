"""Call requests as small JSON files, so any local program (supervisor, cron, the agent's tool) can ask for a phone call.

<HERMES_HOME>/telegram-user/calls/<time>-<id>.json = {"text", "level": "info|warn|critical", "at": epoch, "source"}
Only this PC's own files are read; there is no network entry point. Stdlib only: supervisor.py imports it too.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

LEVELS = ("info", "warn", "critical")
MAX_AGE = 15 * 60               # an old alarm is sent as text, not phoned
QUIET = (23, 8)                 # local hours: only "critical" rings at night


def folder(home=None) -> Path:
    home = home or os.environ.get("HERMES_HOME") or Path(os.environ.get("LOCALAPPDATA", "")) / "hermes"
    return Path(home) / "telegram-user" / "calls"


def request(text: str, level: str = "warn", source: str = "", home=None, to: int = 0) -> Path:
    d = folder(home)
    d.mkdir(parents=True, exist_ok=True)
    name = f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
    body = {"text": str(text)[:1500], "level": level if level in LEVELS else "warn", "at": time.time(), "source": source, "to": to}
    tmp = d / f"{name}.tmp"
    tmp.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    path = d / f"{name}.json"
    tmp.replace(path)
    return path


def take(home=None) -> list[dict]:
    """Pop every pending request, oldest first."""
    out = []
    for f in sorted(folder(home).glob("*.json")):
        try:
            b = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(b, dict) and str(b.get("text", "")).strip():
                out.append({"text": str(b["text"]).strip(), "level": b.get("level") if b.get("level") in LEVELS else "warn",
                            "at": float(b.get("at") or 0), "source": str(b.get("source") or ""),
                            "to": b.get("to") if isinstance(b.get("to"), int) else 0})
        except (OSError, ValueError):
            pass
        f.unlink(missing_ok=True)
    return out


def should_ring(item: dict, now: float | None = None, hour: int | None = None) -> bool:
    now = time.time() if now is None else now
    hour = time.localtime(now).tm_hour if hour is None else hour
    if now - item["at"] > MAX_AGE:
        return False
    night = hour >= QUIET[0] or hour < QUIET[1]
    return item["level"] == "critical" or item["source"] == "agent" or not night
