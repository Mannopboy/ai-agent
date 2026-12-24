"""Pure helpers (no Telethon, no Hermes): who may talk to us, and natural-looking pacing/splitting."""

from __future__ import annotations

import os
import random
import re

MAX_LEN = 4000          # Telegram text limit is 4096 UTF-16 units
MAX_BUBBLES = 4         # a chatty person sends a few short messages, not fifteen


def parse_ids(raw: str) -> frozenset[int]:
    """Numeric ids only. '*', usernames and junk are ignored, so a typo can never open the account to everyone."""
    out = set()
    for part in re.split(r"[,\s]+", raw or ""):
        if re.fullmatch(r"\d{4,}", part):
            out.add(int(part))
    return frozenset(out)


def accepts(sender_id, is_private: bool, is_outgoing: bool, owners: frozenset[int]) -> bool:
    """Only an owner, only in a private chat, only incoming."""
    return bool(owners) and is_private and not is_outgoing and isinstance(sender_id, int) and sender_id in owners


TELEGRAM_SERVICE = 777000          # login codes come from here: never passed on
NOTIFY_PER_HOUR = 60                # a busy hour of other people's messages must not flood the owners
MEDIA = (("voice", "🎤 ovozli xabar"), ("video_note", "🎥 video xabar"), ("sticker", "stiker"), ("photo", "📷 rasm"),
         ("video", "🎬 video"), ("document", "📎 fayl"), ("contact", "👤 kontakt"), ("geo", "📍 joylashuv"))


MISSED_MAX_MINUTES = 60           # after a restart, older owner messages are not answered: the owner has moved on


def too_old(sent, now=None) -> bool:
    """Was this message sent more than MISSED_MAX_MINUTES ago? ``sent`` is Telethon's aware UTC datetime (or None)."""
    if sent is None:
        return False
    import datetime as _dt
    now = now or _dt.datetime.now(_dt.timezone.utc)
    return (now - sent).total_seconds() > MISSED_MAX_MINUTES * 60


def notify_others() -> bool:
    """TG_USER_NOTIFY_OTHERS=1 (the owner's own choice): tell the owners whenever somebody else writes to this account."""
    return os.environ.get("TG_USER_NOTIFY_OTHERS", "").strip().lower() in ("1", "ha", "true", "yes")


def should_notify(sender_id, is_private: bool, is_outgoing: bool, owners: frozenset[int]) -> bool:
    """A private incoming message from a real person who is not an owner (and not Telegram's own service chat)."""
    return (notify_others() and bool(owners) and is_private and not is_outgoing and isinstance(sender_id, int)
            and sender_id not in owners and sender_id != TELEGRAM_SERVICE)


def notice(name: str, username: str, text: str, media: str = "") -> str:
    """'📩 Diyora (@zakhidova_d) yozdi: ...' — what the owners see."""
    who = (name or "Noma'lum") + (f" (@{username})" if username else "")
    body = "\n".join(x for x in (media and f"[{media}]", (text or "").strip()) if x) or "[bo'sh xabar]"
    if len(body) > 700:
        body = body[:700].rstrip() + "…"
    return f"📩 {who} yozdi:\n{body}"


def bubbles(text: str) -> list[str]:
    """Split a conversational reply into a few messages at blank lines.

    Anything structured (code, tables, approval prompts, long reports) stays in one piece."""
    text = (text or "").strip()
    if not text:
        return []
    parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    structured = "```" in text or "/approve" in text or re.search(r"^\s*\|.*\|\s*$", text, re.M)
    if structured or len(parts) == 1 or len(parts) > MAX_BUBBLES or len(text) > 1200:
        return [text]
    return parts


def reading_delay(text: str, rng=random) -> float:
    """Seconds before the message is marked read."""
    return min(4.0, 0.6 + len(text or "") * 0.015 + rng.uniform(0.0, 0.9))


def typing_delay(text: str, rng=random) -> float:
    """Seconds of 'typing…' before a bubble goes out. Capped: nobody wants to wait a minute for a report."""
    return min(6.0, 0.7 + len(text or "") * 0.03 * rng.uniform(0.8, 1.2))


def plain(text: str) -> str:
    """Drop the markdown a person would not type; keep code blocks, inline code, **bold** and links."""
    out, in_code = [], False
    for line in (text or "").split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code:
            line = re.sub(r"^\s{0,3}#{1,6}\s+", "", line)
            line = re.sub(r"^(\s*)[*+]\s+", r"\1- ", line)
            if re.fullmatch(r"\s*([-*_])(\s*\1){2,}\s*", line):
                continue
        out.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


# ---------------------------------------------------------------------- phone calls
FAREWELL = {"xayr", "xop xayr", "boldi xayr", "rahmat xayr", "boldi rahmat xayr", "xayr rahmat", "mayli xayr", "sog boling", "xayr sog boling",
            "boldi gaplashdik", "telefonni qoy", "telefonni ochir", "gaplashdik xayr", "kechqurun gaplashamiz xayr"}
HUM = {"mhm", "mm", "mmm", "hmm", "hm", "aha", "uhu", "eee", "ee", "aa", "oo"}
HELLO = {"allo", "alo", "aloq", "aloo", "alla", "halo", "hallo", "alloh", "ale", "alyo", "ha", "salom", "eshityapsizmi", "eshitayapsizmi", "eshityapsanmi", "eshitayapsanmi", "eshitasizmi", "eshitasanmi"}
SPEECH_LIMIT = 480


def _words(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-zа-яё ]", "", re.sub(r"['`ʻʼ‘’]", "", (text or "").lower()))).strip()


def is_farewell(text: str) -> bool:
    """Only a short, complete goodbye. 'Xayr demasdan oldin balansni ayt' must not hang up."""
    return _words(text) in FAREWELL


def is_verdict(text: str) -> bool:
    return (text or "").strip().lower().split(" ")[0] in {"yes", "no", "y", "n", "ok", "approve", "deny", "always", "cancel", "/approve", "/deny", "/always", "/cancel"}


def is_greeting(text: str) -> bool:
    """'Allo', 'allo, eshitayapsizmi' and the like."""
    w = _words(text).split()
    return 0 < len(w) <= 4 and all(x in HELLO for x in w) and any(x.startswith(("al", "hal", "eshit")) for x in w)


def clean_speech(text: str) -> str:
    """Drop what speech-to-text invents from noise: nothing, single letters, one word repeated over and over."""
    text = re.sub(r"\s+", " ", text or "").strip()
    w = _words(text).split()
    if not w or (len(w) == 1 and len(w[0]) < 2) or all(x in HUM for x in w) or (len(w) >= 5 and len(set(w)) == 1):
        return ""
    return text


_ENGLISH = set("the is are to you your it was were not and of for this that have has be been will can could please again with did do does an i we if want "
               "request turn may already error failed try send message from but or my as at".split())


def is_english(text: str) -> bool:
    """A whole reply in English (Hermes' own service notices are): an Uzbek voice cannot read it and the owner must not hear it."""
    w = re.findall(r"[a-z']+", (text or "").lower())
    return len(w) >= 4 and sum(x in _ENGLISH for x in w) >= 0.3 * len(w)


_UZBEK = set("va bilan uchun emas bor kerak siz sizga men menga bu shu ham yoki lekin qildim qilindi yubordim yuborildi yozildi yopildi ochildi bajarildi tayyor "
             "hozir xabar savdo zarar foyda ishlamayapti ishlayapti yangi edi ekan mumkin boshqa endi yana faqat keyin agar nima qanday".split())


def is_uzbek(text: str) -> bool:
    """Some plain sign of Uzbek. Used for messages that are not the agent's own reply: nearly all of those are English service notices."""
    t = re.sub(r"[ʻʼ‘’`]", "'", (text or "").lower())
    return bool(re.search(r"[og]'|[а-яёқғҳў]{3}", t)) or any(w in _UZBEK for w in re.findall(r"[a-z']+", t))


_SERVICE = set("memory updated skill skills profile saved created patched review reviewed self improvement steered steer current session context compressed compressing "
               "compaction working still running tool tools model provider retrying retry fallback interrupted interrupting queued queue gateway restarting restarted "
               "warning notice iteration elapsed delivered background task finished completed started credits usage limit reset".split())


def is_notice(text: str) -> bool:
    """Hermes talking about itself ('Memory updated'), not an answer. Only for messages that are not marked as the final reply."""
    return not is_uzbek(text) and any(w in _SERVICE or w in _ENGLISH for w in re.findall(r"[a-z']+", (text or "").lower()))


# Hermes' own status lines about itself (self-improvement, memory, skills, context,
# steering, progress). Strict markers only, so an ordinary English reply the owner
# actually asked for (a command, a snippet) is NOT caught — these may be dropped from
# the chat entirely, not just silenced on a call. ADR-012/ADR-014.
_NOTICE_PHRASES = ("self-improvement", "self improvement", "memory updated", "memory saved",
                   "context compress", "context compaction", "steered into", "still working",
                   "profile saved", "profile updated", "background task", "reviewed itself")


def is_system_notice(text: str) -> bool:
    if "\U0001F4BE" in (text or ""):          # 💾 prefixes Hermes "saved internal state" lines
        return True
    if is_uzbek(text):
        return False
    t = (text or "").lower()
    return any(p in t for p in _NOTICE_PHRASES) or bool(re.search(r"skill '[^']+' (written|patched|created|updated|learned)", t))


def speakable(text: str, limit: int = SPEECH_LIMIT) -> str:
    """Written reply -> something a voice can read: no markdown, links, code or emoji; symbols as words."""
    t = re.sub(r"```.*?```", " ", text or "", flags=re.S)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"https?://\S+", "havola", t)
    t = re.sub(r"[A-Za-z]:\\[^\s,;]+", "fayl", t)
    t = re.sub(r"[*_`#>|]+", " ", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    t = re.sub(r"(?<![\w.])[+](?=\s*\$?\d)", "plyus ", t)
    t = re.sub(r"(?<![\w.])[-−–](?=\s*\$?\d)", "minus ", t)
    t = re.sub(r"\$\s*(\d[\d\s.,]*\d|\d)", r"\1 dollar", t)
    t = t.replace("$", " dollar").replace("%", " foiz").replace("→", ", ").replace("&", " va ")
    t = re.sub(r"[^\w\s.,!?:;()'’‘ʻʼ\-/]", " ", t)
    t = re.sub(r"\s*\n+\s*", ". ", t.strip())
    t = re.sub(r"([.!?:;,])(\s*\.)+", r"\1", re.sub(r"\s+", " ", t)).strip()
    if len(t) <= limit:
        return t
    cut = max(t.rfind(x, 0, limit) for x in (". ", "! ", "? "))
    return (t[:cut + 1] if cut > limit // 3 else t[:limit].rsplit(" ", 1)[0] + ".") + " Davomini aytaymi?"


def sentences(text: str, size: int = 160) -> list[str]:
    """Short pieces, so the first words are heard quickly."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+", (text or "").strip()):
        if out and len(out[-1]) + len(s) < size // 2:
            out[-1] += " " + s
        elif s:
            out.append(s)
    return out


def describe(msg) -> str:
    """Location, contact, sticker and poll messages have no downloadable file worth keeping: say what they are."""
    geo, contact, poll = getattr(msg, "geo", None), getattr(msg, "contact", None), getattr(msg, "poll", None)
    if geo is not None and getattr(geo, "lat", None) is not None:
        return f"[Lokatsiya: {geo.lat:.6f}, {geo.long:.6f}]"
    if contact is not None:
        name = " ".join(x for x in (getattr(contact, "first_name", ""), getattr(contact, "last_name", "")) if x)
        return f"[Kontakt: {name}, +{str(getattr(contact, 'phone_number', '')).lstrip('+')}]"
    if poll is not None:
        return "[So'rovnoma yuborildi]"
    if getattr(msg, "sticker", None) is not None:
        return f"[Stiker {getattr(msg.file, 'emoji', None) or ''}]".replace(" ]", "]")
    return ""
