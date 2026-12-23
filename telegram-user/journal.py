"""Every step the agent takes, written to a local append-only journal (ADR-010).

A ``post_tool_call`` hook records one line per executed tool call — timestamp, tool, a short
redacted summary of the arguments, and the outcome — into ``<HERMES_HOME>/telegram-user/journal/
YYYY-MM-DD.jsonl``. The owner reads it with the ``telegram_archive`` tool (``arxiv``).

Local only (ADR-002): never uploaded. Append-only, a new file per day, never auto-deleted
(ADR-004). Secrets (password/token/hash/code…) are redacted; values are clipped. On by default;
set ``TG_USER_JOURNAL=off`` to switch it off. Stdlib only, and every failure is swallowed — the
journal must never break a tool call."""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

SECRET = re.compile(r"pass|pwd|token|secret|hash|api_?id|2fa|otp|\bcode\b|\bkey\b|credential|auth", re.I)
MAXVAL = 120            # per argument value
MAXSUM = 500            # whole argument summary
MAXNOTE = 160           # outcome note
_lock = threading.Lock()


def home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "hermes")


def enabled() -> bool:
    return (os.environ.get("TG_USER_JOURNAL") or "").strip().lower() not in ("off", "0", "false", "no")


def _dir() -> Path:
    return home() / "telegram-user" / "journal"


def path_for(day: str = "") -> Path:
    return _dir() / f"{day or time.strftime('%Y-%m-%d')}.jsonl"


def _clip(v, n: int = MAXVAL) -> str:
    s = " ".join(str(v).split())
    return s if len(s) <= n else s[:n] + "…"


def _summary(args) -> str:
    """Short, human-readable, secrets redacted."""
    if not isinstance(args, dict):
        return _clip(args, MAXSUM) if args else ""
    parts = []
    for k, v in args.items():
        if v in (None, "", [], {}):
            continue
        parts.append(f"{k}={'***' if SECRET.search(str(k)) else _clip(v)}")
    return _clip(", ".join(parts), MAXSUM)


def _outcome(result) -> tuple[bool, str]:
    """(ok, short note). Reads a 'status'/'success'/'error' when the result is JSON."""
    obj = result
    if isinstance(obj, str):
        s = obj.strip()
        if s[:1] in "{[":
            try:
                obj = json.loads(s)
            except ValueError:
                pass
    if isinstance(obj, dict):
        if obj.get("error"):
            return False, _clip(obj.get("error"), MAXNOTE)
        status = obj.get("status") or ("ok" if obj.get("success", True) else "error")
        ok = str(status).lower() not in ("error", "failed", "refused", "false")
        return ok, _clip(status, MAXNOTE)
    note = _clip(result, MAXNOTE) if result not in (None, "") else ""
    return True, note


def record(tool_name: str = "", args=None, result=None, session_id: str = "", **_) -> None:
    """post_tool_call hook: one line per executed step. Never raises."""
    try:
        if not enabled() or not tool_name:
            return
        ok, note = _outcome(result)
        entry = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "tool": str(tool_name)[:80],
                 "args": _summary(args), "ok": ok, "note": note}
        line = json.dumps(entry, ensure_ascii=False)
        p = path_for()
        with _lock:
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
    except Exception as e:                      # journaling must never break a tool call
        logger.debug("[journal] not written: %s", type(e).__name__)


def days() -> list[str]:
    """Available journal days (newest first)."""
    try:
        return sorted((p.stem for p in _dir().glob("*.jsonl")), reverse=True)
    except OSError:
        return []


def recent(day: str = "", limit: int = 30) -> tuple[list[dict], str]:
    """(entries, day). Last ``limit`` steps of ``day`` (default today, or the newest day with data)."""
    day = (day or "").strip()
    if not day:
        today = time.strftime("%Y-%m-%d")
        day = today if path_for(today).exists() else (days()[0] if days() else today)
    p = path_for(day)
    if not p.exists():
        return [], day
    out = []
    try:
        with p.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return [], day
    limit = limit if isinstance(limit, int) and limit > 0 else 30
    return out[-limit:], day
