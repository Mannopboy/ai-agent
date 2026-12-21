"""Owner voice recognition — voiceprint (ADR-009). A HELPER filter, never a hard lock.

On the owner's explicit request the agent learns their voice once (from a voice message they
sent) and stores a small embedding next to the session. Later, on a call, it can tell the
owner's voice from other people in the room and quietly ignore the others. Everything is local
(ADR-002): the model and the print never leave this computer.

Off by default: it does nothing unless ``resemblyzer`` is installed AND the owner has enrolled,
so a plain install (and the bot mode) are unaffected. It is deliberately soft — spoofing and a
bad microphone exist, so an uncertain voice is let through, and the real guard stays the owner
allowlist plus the confirmation gate. ``resemblyzer`` pulls in torch, hence opt-in."""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

RATE = 16000
MIN_LEN = RATE * 6 // 10         # shorter than 0.6 s is too little to judge
KEEP = 6                         # how many samples make up the stored print

_lock = threading.Lock()
_encoder = None                  # resemblyzer VoiceEncoder, or a test double
_print = None                    # cached centroid (np.ndarray), or False once checked and absent


def _thr(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name) or default)
    except ValueError:
        return default


def thresholds() -> tuple[float, float]:
    """(same, maybe) cosine cut-offs. Resemblyzer: same speaker ~0.80+, a different one ~0.5-0.6."""
    return _thr("TG_USER_VOICE_SAME", 0.75), _thr("TG_USER_VOICE_MAYBE", 0.62)


def path() -> Path:
    try:
        from .adapter import session_path
        return session_path().with_name("voiceprint.npz")
    except Exception:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home()) / "telegram-user" / "voiceprint.npz"


def set_encoder(enc) -> None:
    """Tests inject a double here; passing None restores the real lazy load and clears the cache."""
    global _encoder, _print
    _encoder, _print = enc, None


def available() -> bool:
    if _encoder is not None:
        return True
    try:
        import resemblyzer  # noqa: F401
        return True
    except Exception:
        return False


def _enc():
    global _encoder
    if _encoder is None:
        from resemblyzer import VoiceEncoder
        _encoder = VoiceEncoder("cpu", verbose=False)
    return _encoder


def _wav(pcm) -> np.ndarray:
    x = np.asarray(pcm, np.float32) / 32768.0
    try:
        from resemblyzer import preprocess_wav
        return preprocess_wav(x, source_sr=RATE)
    except Exception:                       # no resemblyzer (a test double): feed the raw float
        return x


def _unit(v) -> np.ndarray:
    v = np.asarray(v, np.float32)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else v


def embed(pcm) -> "np.ndarray | None":
    """One utterance -> a unit embedding, or None when it is too short or cannot be read."""
    if not available() or len(np.asarray(pcm)) < MIN_LEN:
        return None
    try:
        with _lock:
            return _unit(_enc().embed_utterance(_wav(pcm)))
    except Exception as e:
        logger.info("[voiceprint] could not embed: %s", type(e).__name__)
        return None


def _stored() -> list:
    p = path()
    if p.exists():
        try:
            return [np.asarray(e, np.float32) for e in np.load(p)["emb"]]
        except Exception:
            logger.info("[voiceprint] could not read %s", p.name)
    return []


def _load():
    global _print
    if _print is None:
        embs = _stored()
        _print = _unit(np.mean(embs, axis=0)) if embs else False
    return _print


def enrolled() -> bool:
    return available() and _load() is not False


def enroll(pcm) -> dict:
    """Add this utterance to the owner's print (keeps the last ``KEEP`` samples). Overwrites, never deletes."""
    global _print
    if not available():
        return {"ok": False, "reason": "no_model", "note": "Ovoz izi o'chiq: `pip install resemblyzer` qilingach ishlaydi."}
    v = embed(pcm)
    if v is None:
        return {"ok": False, "reason": "no_voice", "note": "Ovoz juda qisqa yoki tushunarsiz — 10-15 soniya gapirib yuboring."}
    embs = _stored()
    match = round(float(np.dot(v, _unit(np.mean(embs, axis=0)))), 2) if embs else 1.0
    embs = (embs + [v])[-KEEP:]
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    np.savez(p, emb=np.asarray(embs, np.float32))
    _print = _unit(np.mean(embs, axis=0))
    return {"ok": True, "samples": len(embs), "match_to_existing": match}


def verify(pcm) -> tuple[str, float]:
    """('owner'|'other'|'unsure', score), or ('off', 0.0) when voiceprint is unavailable or not enrolled.

    Callers treat 'off' and 'unsure' as pass-through; only a clear 'other' is acted on (soft filter)."""
    if not available():
        return ("off", 0.0)
    pr = _load()
    if pr is False:
        return ("off", 0.0)
    v = embed(pcm)
    if v is None:
        return ("off", 0.0)
    score = float(np.dot(v, pr))
    same, maybe = thresholds()
    if score >= same:
        return ("owner", score)
    if score < maybe:
        return ("other", score)
    return ("unsure", score)
