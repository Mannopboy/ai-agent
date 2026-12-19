"""Writing to other people on the owner's request: who is meant, and when the owner must confirm first. No Telethon here."""

from __future__ import annotations

import os
import re
import time
from collections import deque
from dataclasses import dataclass

SAVES_PER_DAY = 20                  # new contacts a day: adding many strangers quickly gets an account restricted
PER_HOUR, PER_DAY = 15, 40          # Telegram restricts accounts that write to many people quickly
_CYR = dict(zip("абвгдезийклмнопрстуфхцъыьэқғҳў", ["a", "b", "v", "g", "d", "e", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                                                  "u", "f", "x", "s", "", "i", "", "e", "q", "g", "h", "o"]))
_CYR.update({"ё": "yo", "ж": "j", "ч": "ch", "ш": "sh", "щ": "sh", "ю": "yu", "я": "ya"})


def norm(s: str) -> str:
    """'Шоҳжаҳон', "Shohjahon" and 'SHOXJAXON' become the same key."""
    s = "".join(_CYR.get(c, c) for c in (s or "").lower())
    s = re.sub(r"['`ʻʼ‘’]", "", s).replace("kh", "h").replace("x", "h")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9_ ]", " ", s)).strip()


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    username: str = ""
    phone: str = ""

    def label(self) -> str:
        return self.name + (f" (@{self.username})" if self.username else "")


def find(query: str, people: list[Person]) -> list[Person]:
    """Best group of matches only: exact id/username/phone, then full name, then all words, then beginnings of words."""
    q = (query or "").strip()
    digits = re.sub(r"\D", "", q)
    if q.startswith("@"):
        return [p for p in people if p.username and p.username.lower() == q[1:].lower()]
    if digits and len(digits) >= 5 and re.fullmatch(r"[+\d\s()\-]+", q):
        return [p for p in people if str(p.id) == digits or (len(digits) >= 9 and p.phone.endswith(digits[-9:]))]
    key = norm(q)
    words = key.split()
    if not words:
        return []
    for test in (lambda n, u: n == key or u == key,
                 lambda n, u: all(w in n.split() for w in words),
                 lambda n, u: all(len(w) >= 3 and any(x.startswith(w) for x in n.split()) for w in words)):
        hits = [p for p in people if test(norm(p.name), norm(p.username))]
        if hits:
            return hits
    return []


def mentioned(p: Person, texts) -> bool:
    """Did the owner name this person? 'Aliga', 'Ali akaga' count for 'Ali Valiyev'. Keeps text from a web page from choosing recipients."""
    said = set(norm(" ".join(texts)).split())
    if p.username and norm(p.username) in said:
        return True
    if any(len(re.sub(r"\D", "", t)) >= 9 and p.phone and p.phone[-9:] in re.sub(r"\D", "", t) for t in texts):
        return True
    first = [w for w in norm(p.name).split() if len(w) >= 3]
    ends = ("", "ga", "ka", "qa", "ni", "ning", "dan", "bilan", "cha", "jon", "jonga", "aka", "akaga", "opa", "opaga", "gayam", "gaham")
    return any(s == w + e for w in first for e in ends for s in said)


def handle(text: str) -> tuple[str, str]:
    """('username', 'ali_v') / ('phone', '+998901112233') / ('', '') for what the owner gave to save a new contact."""
    t = (text or "").strip()
    if re.fullmatch(r"@?[A-Za-z][A-Za-z0-9_]{4,31}", t):
        return "username", t.lstrip("@").lower()
    digits = re.sub(r"\D", "", t)
    if re.fullmatch(r"\+?[\d\s()-]{9,20}", t) and 9 <= len(digits) <= 15:
        return "phone", "+" + ("998" + digits if len(digits) == 9 else digits)
    return "", ""


def typed(kind: str, value: str, texts) -> bool:
    """Did the owner type this username or phone themselves (not a web page or a file)?"""
    joined = " ".join(texts)
    if kind == "username":
        return value in set(norm(joined.replace("@", " ")).split())
    digits = re.sub(r"\D", "", joined)
    return kind == "phone" and value[-9:] in digits


def dictated(text: str, texts) -> bool:
    """Are these the owner's own typed words (spelling and endings may differ)? Anything the agent composed itself is not."""
    said = set(norm(" ".join(texts)).split())
    words = norm(text).split()

    def known(w: str) -> bool:
        if w in said:
            return True
        n = max(4, len(w) - 3)
        return not any(c.isdigit() for c in w) and len(w) >= 4 and any(s[:n] == w[:n] for s in said if len(s) >= n)
    return bool(words) and sum(known(w) for w in words) >= 0.85 * len(words) and all(known(w) for w in words if any(c.isdigit() for c in w))


_YES = {"ha", "haa", "yubor", "yuboring", "yuborgin", "yuvor", "yuvoring", "jonat", "jonating", "mayli", "boladi", "bopti", "hop", "ok", "okey", "yes", "da",
        "davay", "togri", "tasdiqlayman", "tasdiqladim", "roziman", "ketdi", "zor", "yahshi", "yoz", "yozing"}
_NO = {"yoq", "yuborma", "yubormang", "yubormay", "yuvorma", "yuvormang", "kerakmas", "emas", "tohta", "tohtang", "shoshma", "shoshmang", "kut", "kuting",
       "yozma", "yozmang", "bekor", "no", "net", "boshqacha", "ozgartir", "ozgartiring"}


def trusted() -> bool:
    """TG_USER_TRUST_OWNER=1 (the owner's own choice): once the owner has named the person, the agent's own wording goes out without a
    separate 'ha'. Voice and phone instructions, night-time calls and the hourly/daily limits still apply."""
    return os.environ.get("TG_USER_TRUST_OWNER", "").strip().lower() in ("1", "ha", "true", "yes")


def approves(text: str) -> bool:
    w = set(norm(text).split())
    return bool(w & _YES) and not w & _NO


class Gate:
    """Decides 'send now' or 'ask the owner first'. Only the owner's own dictated words go out at once; a text the agent wrote waits
    until the owner, in a newer message, has agreed to exactly that text."""

    def __init__(self):
        self.texts: deque = deque(maxlen=6)
        self.turn, self.spoken = 0, False
        self.drafts: dict[tuple[int, str], int] = {}
        self.sent: deque = deque(maxlen=200)
        self.fresh: set[int] = set()            # people written to since the owner's last message

    def heard(self, text: str, spoken: bool) -> None:
        self.texts.append(text or "")
        self.turn, self.spoken, self.fresh = self.turn + 1, spoken, set()

    def check(self, p: Person, text: str, now: float | None = None, kind: str = "", ask: bool = False) -> str:
        """'ok', 'confirm' or 'limit'. ``kind``: a yes to writing is not a yes to calling. ``ask``: always confirm first."""
        draft = (p.id, kind + text.strip())
        now = time.time() if now is None else now
        if sum(now - t < 3600 for t in self.sent) >= PER_HOUR or sum(now - t < 86400 for t in self.sent) >= PER_DAY:
            return "limit"
        asked = self.drafts.get(draft)
        if asked is not None and 0 < self.turn - asked <= 2:         # an old draft is not revived by a later unrelated 'ha'
            last = self.texts[-1] if self.texts else ""
            # a voice message is transcribed later, so its words are unknown here and the agent judges them
            if approves(last) or (self.spoken and not last):
                return "ok"
        if not ask and self.turn and not self.spoken and mentioned(p, self.texts) and (trusted() or dictated(text, self.texts)) \
                and len(self.fresh | {p.id}) <= 3:
            return "ok"
        self.drafts[draft] = self.turn
        return "confirm"

    def done(self, p: Person, text: str, now: float | None = None, kind: str = "") -> None:
        self.sent.append(time.time() if now is None else now)
        self.fresh.add(p.id)
        self.drafts.pop((p.id, kind + text.strip()), None)
