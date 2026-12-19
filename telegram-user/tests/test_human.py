"""python -m pytest -q tests/test_human.py   (Telethon ham, Hermes ham kerak emas)"""
import importlib.util
import random
from pathlib import Path

spec = importlib.util.spec_from_file_location("human", Path(__file__).parents[1] / "human.py")
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
ME = 1000000001


def test_ids_never_open_to_everyone():
    assert h.parse_ids("1000000001, 999888777") == {ME, 999888777}
    for bad in ("", None, "*", "all", "@user", "-100123456", "12", "1000000001x"):
        assert h.parse_ids(bad) == frozenset(), bad


def test_only_owner_private_incoming():
    own = h.parse_ids(str(ME))
    assert h.accepts(ME, True, False, own)
    assert not h.accepts(ME, False, False, own)           # guruhda ega yozsa ham yo'q
    assert not h.accepts(ME, True, True, own)             # o'zining chiqqan xabari
    assert not h.accepts(777000, True, False, own)        # Telegram kirish kodlari
    assert not h.accepts(555, True, False, own) and not h.accepts(None, True, False, own)
    assert not h.accepts(str(ME), True, False, own)
    assert not h.accepts(ME, True, False, frozenset())    # ro'yxat bo'sh bo'lsa hech kim


def test_bubbles():
    assert h.bubbles("Salom\n\nCarry +129 $\n\nHammasi joyida") == ["Salom", "Carry +129 $", "Hammasi joyida"]
    assert h.bubbles("  ") == []
    for whole in ("a\n\n```\nx\n\ny\n```", "|a|b|\n\n|c|d|", "Ruxsat?\n\n/approve yoki /deny", "a\n\nb\n\nc\n\nd\n\ne", "x" * 700 + "\n\n" + "y" * 700):
        assert h.bubbles(whole) == [whole.strip()]


def test_plain_keeps_code_and_text():
    assert h.plain("## Holat\n* bir\n+ ikki\n---\n\n\n\n**qalin** `kod`") == "Holat\n- bir\n- ikki\n\n**qalin** `kod`"
    code = "```\n# izoh\n* yulduz\n---\n```"
    assert h.plain(code) == code


def test_delays_bounded():
    r = random.Random(1)
    for n in (0, 5, 200, 4000):
        assert 0 < h.reading_delay("x" * n, r) <= 4 and 0 < h.typing_delay("x" * n, r) <= 6


def test_phone_small_talk():
    assert h.is_greeting("aloq.") and h.is_greeting("Allo, eshityapsizmi?") and not h.is_greeting("ha") and not h.is_greeting("alo balans qancha")
    assert h.clean_speech("mhm.") == "" and h.clean_speech("ha") == "ha"
    assert h.speakable("gap. " * 300).endswith("Davomini aytaymi?")


def test_is_english():
    for t in ("Your request was not processed. Send it again if you still want me to carry it out.", "This turn did not complete. Some actions may already have run; verify their effects before resending.",
              "An automated delivery was interrupted and was not run again."):
        assert h.is_english(t), t
    for t in ("Ha, Telegram hali ochiq turibdi, hozir Support chatida. Yopaymi?", "Google Chrome yopildi.", "Aka, perekur qilamizmi deb yuboraymi?", "Task Manager ochildi, hammasi joyida", "", "Ok"):
        assert not h.is_english(t), t


def test_is_notice():
    for t in ("\U0001f4be Memory updated", "\U0001f4be Skill 'phone-calls' patched", "Steered into current run (iteration 2/90).", "Still working — 3 min", "Context compressed"): assert h.is_notice(t), t
    for t in ("Balans 9908 $", "Balans kamaydi", "MT5 ishlamayapti", "Skrinshot tayyor, yuboryapman", "Oltin savdosi yopildi, zarar 70 $", "Memory haqida yozib qo'ydim"): assert not h.is_notice(t), t


def test_owners_told_when_somebody_else_writes(monkeypatch):
    owners = frozenset({ME})
    assert not h.should_notify(42424242, True, False, owners)                       # odatiy holatda o'chiq
    monkeypatch.setenv("TG_USER_NOTIFY_OTHERS", "1")
    assert h.should_notify(42424242, True, False, owners)
    assert not h.should_notify(ME, True, False, owners)                             # egasining o'zi emas
    assert not h.should_notify(42424242, False, False, owners)                      # guruh emas
    assert not h.should_notify(42424242, True, True, owners)                        # o'zimiz yozgani emas
    assert not h.should_notify(h.TELEGRAM_SERVICE, True, False, owners)             # kirish kodlari hech kimga ketmaydi
    assert h.notice("Diyora", "zakhidova_d", "Salom") == "📩 Diyora (@zakhidova_d) yozdi:\nSalom"
    assert h.notice("", "", "", "📷 rasm") == "📩 Noma'lum yozdi:\n[📷 rasm]"
    assert h.notice("A", "", "x" * 900).endswith("…") and len(h.notice("A", "", "x" * 900)) < 760


def test_missed_messages_age():
    import datetime as dt
    now = dt.datetime(2026, 12, 19, 12, 0, tzinfo=dt.timezone.utc)
    assert not h.too_old(None, now) and not h.too_old(now - dt.timedelta(minutes=5), now)       # qayta yonish paytidagi xabar javob oladi
    assert h.too_old(now - dt.timedelta(minutes=h.MISSED_MAX_MINUTES + 1), now)                  # eskisi javobsiz qoladi

