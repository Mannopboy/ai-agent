"""Adapter sinovi soxta Telegram mijozi bilan. Hermes muhitining python'ida, hermes-agent papkasidan ishga tushiriladi.
Haqiqiy Telegram'ga hech narsa yuborilmaydi."""
import asyncio
import importlib
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace as NS

ME, STRANGER = 1000000001, 555000111
os.environ["HERMES_HOME"] = __import__("tempfile").mkdtemp(prefix="hermes_test_")      # haqiqiy holat faylini buzmaslik uchun
os.environ["TG_USER_API_ID"], os.environ["TG_USER_API_HASH"] = "12345", "0" * 32
os.environ["TG_USER_ALLOWED_USERS"] = str(ME)

plug = Path(__file__).parents[1]
pkg = importlib.util.spec_from_file_location("telegram_user_plugin", plug / "__init__.py", submodule_search_locations=[str(plug)])
mod = importlib.util.module_from_spec(pkg)
sys.modules["telegram_user_plugin"] = mod
pkg.loader.exec_module(mod)

registered = {}
names, hooks = [], {}
mod.register(NS(register_tool=lambda **k: names.append(k['name']), register_platform=lambda **k: registered.update(k), register_hook=lambda n, f: hooks.setdefault(n, []).append(f)))
assert set(hooks) == {'pre_tool_call', 'post_tool_call'} and len(hooks['post_tool_call']) == 2, hooks   # guard.remember + journal.record
assert hooks['pre_tool_call'][0](tool_name='terminal', args={'command': 'rm x'})['action'] == 'block'
assert sorted(names) == ['telegram_archive', 'telegram_call_contact', 'telegram_call_owner', 'telegram_chat_info', 'telegram_chat_members',
                         'telegram_download_media', 'telegram_edit_message', 'telegram_find_contact', 'telegram_forward',
                         'telegram_learn_voice', 'telegram_list_chats', 'telegram_message_contact', 'telegram_moderate',
                         'telegram_pin', 'telegram_post_chat', 'telegram_program_login', 'telegram_react', 'telegram_read_chat',
                         'telegram_read_chat_feed', 'telegram_save_contact', 'telegram_save_login', 'telegram_search',
                         'telegram_send_media', 'telegram_set_greeting', 'telegram_voice_message'], names
# bot rejimi: qo'ng'iroq va shaxsiy kontakt vositalari yo'q; kanal/guruh va umumiy amallar (media, edit, react, pin, members, moderate) bor
os.environ["TG_USER_MODE"] = "bot"
bot_names, bot_reg = [], {}
mod.register(NS(register_tool=lambda **k: bot_names.append(k['name']), register_platform=lambda **k: bot_reg.update(k), register_hook=lambda n, f: None))
assert sorted(bot_names) == ['telegram_archive', 'telegram_chat_info', 'telegram_chat_members', 'telegram_download_media', 'telegram_edit_message',
                             'telegram_forward', 'telegram_list_chats', 'telegram_moderate', 'telegram_pin', 'telegram_post_chat',
                             'telegram_program_login', 'telegram_react', 'telegram_read_chat_feed', 'telegram_save_login',
                             'telegram_search', 'telegram_send_media'], bot_names
assert bot_reg["label"] == "Telegram (bot)", bot_reg.get("label")
del os.environ["TG_USER_MODE"]
A = sys.modules["telegram_user_plugin.adapter"]
from gateway.platform_registry import PlatformEntry, platform_registry  # noqa: E402

platform_registry.register(PlatformEntry(**registered))
from gateway.config import PlatformConfig  # noqa: E402

A.human.typing_delay = A.human.reading_delay = lambda *a, **k: 0


class Client:
    def __init__(self):
        self.sent, self.calls, self.fail = [], 0, None

    def action(self, target, what):
        class Ctx:
            async def __aenter__(s): return s
            async def __aexit__(s, *a): return False
        return Ctx()

    async def send_message(self, target, text, **k):
        if self.fail:
            raise self.fail
        self.sent.append((target, text))
        return NS(id=len(self.sent))

    async def send_file(self, target, path, **k):
        self.sent.append((target, path))
        return NS(id=len(self.sent))

    async def __call__(self, req):
        self.calls += 1


def event(sender, text="salom", private=True, out=False, mid=1, media=None, file=None, **flags):
    msg = NS(id=mid, message=text, media=media, file=file, date=datetime.now(tz=UTC),
             **{k: flags.get(k) for k in ("voice", "photo", "video", "audio")})

    async def dl(file=None): return b"\xff\xd8\xff\xe0" + b"0" * 64
    msg.download_media = dl

    async def get_sender(): return NS(first_name="Ega", last_name=None)
    async def mark_read(): pass
    return NS(sender_id=sender, chat_id=sender, is_private=private, out=out, message=msg, get_sender=get_sender, mark_read=mark_read)


async def main():
    ad = registered["adapter_factory"](PlatformConfig(enabled=True, extra={}))
    ad._client, got = Client(), []

    async def handle(ev): got.append(ev)
    ad.handle_message = handle

    for bad in (event(STRANGER), event(777000, "Login code: 12345"), event(ME, private=False), event(ME, out=True), event(None)):
        await ad._on_message(bad)
    assert got == [], "begona xabar Hermes'ga o'tdi!"
    await ad._on_message(event(ME, "holat", mid=7))
    await ad._on_message(event(ME, "holat", mid=7))
    assert len(got) == 1 and got[0].text == "holat" and got[0].source.user_id == str(ME) and got[0].source.chat_type == "dm"
    await ad._on_message(event(ME, "", mid=8))
    assert len(got) == 1
    big = NS(size=50 * 2**20, name="a.zip", ext=".zip", mime_type="application/zip")
    await ad._on_message(event(ME, "mana", mid=9, media=1, file=big))
    assert "20 MB" in got[-1].text and not got[-1].media_urls
    doc = NS(size=10, name="hisobot.txt", ext=".txt", mime_type="text/plain")
    await ad._on_message(event(ME, "", mid=10, media=1, file=doc))
    assert got[-1].media_urls and Path(got[-1].media_urls[0]).exists()
    Path(got[-1].media_urls[0]).unlink()

    geo = event(ME, "", mid=11); geo.message.geo = NS(lat=41.311081, long=69.240562)
    await ad._on_message(geo)
    assert "41.311081" in got[-1].text

    # qo'ng'iroq paytida javob ovozda; ruxsat so'rovi va uzun matn yozma ham boradi
    class P:
        said, rings, active, answer = [], [], True, "answered"
        def on_call(s, uid): return s.active and uid == ME
        def say(s, uid, t): s.said.append(t)
        async def ring(s, uid, t): s.rings.append((uid, t)); return s.answer
    ad._phone = ph = P()
    assert (await ad.send(str(ME), "Balans 9908 $")).success and ph.said == ["Balans 9908 $"] and not ad._client.sent
    await ad.send(str(ME), "rm -rf x\n\n/approve yoki /deny")
    assert len(ad._client.sent) == 1 and "rm" not in ph.said[-1] and "yes yoki no" in ph.said[-1]
    await ad.send(str(ME), "Uzun gap. " * 100)
    assert len(ad._client.sent) == 1 and ph.said[-1].startswith("Uzun gap"), "qo'ng'iroqda chatga matn ketmasligi kerak"
    n = len(ph.said); await ad.send(str(ME), "Your request was not processed. Send it again if you still want me to carry it out.")
    assert len(ph.said) == n, "tizimning inglizcha yozuvi o'qilmasin"
    for t in ("\U0001f4be Memory updated", "\U0001f4be Skill 'phone' updated", "Steered into current run. Your message arrives after the next tool call."):
        await ad.send(str(ME), t); assert len(ph.said) == n, t
    await ad.send(str(ME), "Arzimaydi, marhamat.", metadata={"notify": True}); assert len(ph.said) == n + 1; n += 1
    await ad.send(str(ME), "This turn did not complete. Some actions may already have run; verify their effects before resending.", metadata={"notify": True})
    assert len(ph.said) == n + 1 and "Kechirasiz" in ph.said[-1] and len(ad._client.sent) == 1
    await ad._on_speech(STRANGER, "salom", ""); n = len(got)
    await ad._on_speech(ME, "yes", "Oltin yopildi")
    assert len(got) == n + 1 and got[-1].text.startswith("[Telefonda aytdi") and "Oltin yopildi" in got[-1].text and got[-1].source.user_id == str(ME)
    # ogohlantirish: avval yozadi, keyin jiringlatadi
    import time
    ph.active, ph.said = False, []
    w = {"text": "MT5 ishlamayapti", "level": "critical", "at": time.time(), "source": "supervisor"}
    ad._client.sent.clear()
    await ad._alarm([w])
    assert ad._client.sent == [(ME, "MT5 ishlamayapti")] and ph.rings == [(ME, "MT5 ishlamayapti")]
    await ad._alarm([{**w, "at": 0}])
    assert len(ph.rings) == 1 and len(ad._client.sent) == 2, "eski ogohlantirish faqat yoziladi"
    ph.answer = "privacy"; await ad._alarm([w])
    assert "ruxsat bering" in ad._client.sent[-1][1]
    ph.active = True; await ad._alarm([w])
    assert ph.said == ["MT5 ishlamayapti"] and len(ph.rings) == 2
    # telefon suhbati alohida sessiyada; yozma yes/no o'sha suhbatga boradi, boshqa matn oddiy chatga
    assert got[n].source.thread_id == "telefon" and ad._asked
    await ad._on_message(event(ME, "yes", mid=31)); assert got[-1].source.thread_id == "telefon" and not ad._asked
    await ad._on_message(event(ME, "yes", mid=32)); assert not got[-1].source.thread_id
    ad._client.sent.clear(); ph.active, ad._warming = False, True
    assert (await ad.send(str(ME), "tayyor", metadata={"thread_id": "telefon"})).success and not ad._client.sent, "isitish javobi ko'rinmasligi kerak"
    await ad.send(str(ME), "oddiy javob"); assert len(ad._client.sent) == 1
    ad._warming = False
    ad._phone = None; ad._client.sent.clear()

    # chatda (qo'ng'iroqsiz) tizim notice'lari egaga BORMAYDI — self-improvement, memory, skill, context
    for note in ("\U0001F4BE Self-improvement review: Skill 'telegram-owner-assistant' written (references/camera-search.md)",
                 "\U0001F4BE Memory updated", "Context compressed", "Steered into current run (iteration 2/90)."):
        await ad.send(str(ME), note)
    assert ad._client.sent == [], f"tizim notice'lari chatga ketmasligi kerak: {ad._client.sent}"
    await ad.send(str(ME), "Yubordim, boshliq."); assert ad._client.sent == [(ME, "Yubordim, boshliq.")], "haqiqiy javob boradi"
    await ad.send(str(ME), "git pull && npm install"); assert ad._client.sent[-1] == (ME, "git pull && npm install"), "inglizcha buyruq javobi o'chmasin"
    import os as _os3  # TG_USER_SHOW_NOTICES=1 bo'lsa — eski xulq (notice ko'rinadi)
    _os3.environ["TG_USER_SHOW_NOTICES"] = "1"; ad._client.sent.clear()
    try:
        await ad.send(str(ME), "\U0001F4BE Memory updated"); assert ad._client.sent == [(ME, "\U0001F4BE Memory updated")], "flag bilan ko'rinadi"
    finally:
        _os3.environ.pop("TG_USER_SHOW_NOTICES", None)
    ad._client.sent.clear()

    # kontaktga yozish: vosita boshqa oqimdan chaqiriladi (agent kabi)
    import json
    tools = sys.modules[type(ad).__module__].tools; Person = tools and sys.modules[type(ad).__module__].contacts.Person
    async def people(): return [Person(700, "Ali Valiyev", "ali_v"), Person(701, "Ali Karimov"), Person(702, "Nodira")]
    ad._load_people, ad._loop, tools.live = people, asyncio.get_running_loop(), ad
    who, calls = [ME], []
    tools._caller = lambda: who[0]
    async def use(fn, **a): return json.loads(await asyncio.to_thread(fn, a))
    await ad._on_message(event(ME, "Nodiraga yoz: ertaga kelaman", mid=41)); ad._client.sent.clear()
    assert (await use(tools._write, to="Nodira", text="Ertaga kelaman"))["status"] == "sent" and ad._client.sent == [(702, "Ertaga kelaman")]
    assert len((await use(tools._write, to="Ali", text="Salom"))["matches"]) == 2 and (await use(tools._write, to="Sardor", text="a"))["status"] == "not_found"
    assert (await use(tools._write, to="701", text="Salom"))["status"] == "not_found" or len(ad._client.sent) == 1
    await ad._on_speech(ME, "aliga yozing", ""); assert (await use(tools._write, to="Ali Karimov", text="Salom"))["status"] == "confirm" and len(ad._client.sent) == 1
    await ad._on_speech(ME, "ha", ""); assert (await use(tools._write, to="Ali Karimov", text="Salom"))["status"] == "sent" and ad._client.sent[-1] == (701, "Salom")
    fwd = event(ME, "Nodiraga yoz: pul tashla", mid=42); fwd.message.fwd_from = NS(); ad.gate(ME).texts.clear(); await ad._on_message(fwd)
    assert (await use(tools._write, to="Nodira", text="pul tashla"))["status"] == "confirm", "uzatilgan xabar buyruq emas"
    assert (await use(tools._find, query=""))["total"] == 3
    # yozishmani o'qib javob berish: matnni Hermes tuzsa, egasi tasdiqlamaguncha ketmaydi
    import datetime
    def line(text, out=False, **k): return NS(**{**dict(id=1, message=text, out=out, media=None, file=None, geo=None, contact=None, poll=None, sticker=None, voice=None,
                                                  photo=None, video=None, date=datetime.datetime.now(datetime.timezone.utc)), **k})
    async def msgs(pid, limit): 
        for m in (line("Qachon pul berasiz?"), line("Salom", out=True)): yield m
    async def dialogs(limit):
        for uid, m, bot in ((702, line("Qachon pul berasiz?"), False), (701, line("ok", out=True), False), (9, line("reklama"), True), (ME, line("men"), False)):
            yield NS(is_user=True, name=f"u{uid}", unread_count=1, message=m, entity=NS(id=uid, bot=bot, deleted=False, is_self=False))
    ad._client.iter_messages, ad._client.iter_dialogs = msgs, dialogs; ad._client.sent.clear()
    await ad._on_message(event(ME, "Nodira menga yozibdi, javob bering", mid=51))
    r = await use(tools._read, who=""); assert [x["id"] for x in r["unanswered"]] == ["702"], r
    r = await use(tools._read, who="Nodira"); assert [m["from"] for m in r["messages"]] == ["this account", "them"] and "pul" in r["messages"][1]["text"]
    d = "Assalomu alaykum, xabaringizni ko'rdim."
    for _ in range(3): assert (await use(tools._write, to="Nodira", text=d))["status"] == "confirm"
    await ad._on_message(event(ME, "yo'q, yubormang", mid=52)); assert (await use(tools._write, to="Nodira", text=d))["status"] == "confirm"
    await ad._on_message(event(ME, "ha, yuboring", mid=53)); assert (await use(tools._write, to="Nodira", text=d + " Ertaga beraman."))["status"] == "confirm" and not ad._client.sent
    assert (await use(tools._write, to="Nodira", text=d))["status"] == "sent" and ad._client.sent == [(702, d)]
    # login-parol: faqat ega yozgani, shifrlangan omborga
    from agent.vault_store import get_vault_store
    L = dict(site="https://sinov.uz/login", login="ali@sinov.uz", password="Maxfiy#1")
    assert (await use(tools._login, **L))["status"] == "refused" and not get_vault_store().list_items()
    await ad._on_message(event(ME, "sinov.uz ga kiring: ali@sinov.uz parol Maxfiy#1", mid=61))
    assert (await use(tools._login, **{**L, "site": "http://sinov.uz"}))["status"] == "refused"
    r = await use(tools._login, **L); assert r["status"] == "saved" and r["origin"] == "https://sinov.uz" and "Maxfiy" not in json.dumps(r)
    assert get_vault_store().resolve_secret(r["handle"])["password"] == "Maxfiy#1" and (await use(tools._login, **L))["handle"] == r["handle"]
    # LAN http (egasining o'z kamerasi/qurilmasi): ichki manzilga parol saqlashga ruxsat; public http esa baribir rad etiladi
    assert tools._is_local_host("192.168.10.101") and tools._is_local_host("10.0.0.5") and tools._is_local_host("cam.local") and tools._is_local_host("localhost")
    assert not tools._is_local_host("8.8.8.8") and not tools._is_local_host("sinov.uz") and not tools._is_local_host("172.32.0.1")
    await ad._on_message(event(ME, "kamera 192.168.10.101 ga kiring: admin parol admin", mid=620))
    C = dict(site="http://192.168.10.101", login="admin", password="admin")
    rc = await use(tools._login, **C); assert rc["status"] == "saved" and rc["origin"] == "http://192.168.10.101", rc
    assert get_vault_store().resolve_secret(rc["handle"])["password"] == "admin"
    assert (await use(tools._login, **{**C, "site": "http://cam.example.com"}))["status"] == "refused", "public http rad etilishi kerak"
    import os as _os2  # egasi yoqsa (TG_USER_ALLOW_HTTP_LOGIN=1) — public http ham ruxsat
    _os2.environ["TG_USER_ALLOW_HTTP_LOGIN"] = "1"
    try:
        assert (await use(tools._login, **{**C, "site": "http://cam.example.com"}))["status"] == "saved", "flag bilan public http ruxsat"
    finally:
        _os2.environ.pop("TG_USER_ALLOW_HTTP_LOGIN", None)
    assert (await use(tools._login, **{**C, "site": "http://cam2.example.com"}))["status"] == "refused", "flag o'chsa yana rad"
    # dastur logini: oynaga bog'lanadi, brauzerga va boshqa dasturga yozilmaydi, natijada parol ko'rinmaydi
    pr, typed_in = tools.programs, []
    assert pr.key("C:/x/1cv8c.exe") == "app://1cv8c.exe" and not pr.key("chrome.exe") and not pr.key("powershell.exe") and pr.key("powershell.exe", "Sinov Kassa") == "app://powershell.exe--sinov-kassa"
    pr.type_in = lambda sid, task, steps: typed_in.extend(steps) or ""
    pr.current = lambda sid, task=None: ("kassa.exe", "Kassa")
    pw = dict(login="kassir1", password="Kassa#22")
    assert (await use(tools._program, action="save", **pw))["status"] == "refused" and (await use(tools._program, action="fill", password_element="3"))["status"] == "not_saved"
    await ad._on_message(event(ME, "Kassaga kiring, login kassir1 parol Kassa#22", mid=62))
    assert (await use(tools._program, action="save", **pw))["status"] == "saved"
    r = await use(tools._program, action="fill", login_element="1", password_element="3"); assert r["status"] == "filled" and "Kassa#22" not in json.dumps(r) and typed_in == [(1, "kassir1"), (3, "Kassa#22")], r
    pr.current = lambda sid, task=None: ("boshqa.exe", "Kassa"); assert (await use(tools._program, action="fill", password_element="3"))["status"] == "not_saved"
    pr.current = lambda sid, task=None: ("chrome.exe", "Kassa"); assert (await use(tools._program, action="fill", password_element="3"))["status"] == "refused" and len(typed_in) == 2
    r = await use(tools._program, action="list"); assert [x["login"] for x in r["programs"]] == ["kassir1"] and "Kassa#22" not in json.dumps(r)
    import pathlib, os as _os
    assert not any(b"Maxfiy#1" in f.read_bytes() for f in pathlib.Path(_os.environ["HERMES_HOME"], "vault").rglob("*") if f.is_file()), "ochiq saqlanmasin"
    # ikkinchi ega: to'liq foydalanadi, lekin birining "ha"si boshqasinikini tasdiqlamaydi
    TWO = 9990000002; ad._owners = frozenset({ME, TWO}); n = len(got); ad._client.sent.clear()
    await ad._on_message(event(TWO, "Nodira menga yozibdi, javob bering", mid=71)); assert len(got) == n + 1 and got[-1].source.chat_id == str(TWO)
    who[0] = TWO; assert (await use(tools._write, to="Nodira", text="Rahmat, ko'rdim."))["status"] == "confirm"
    await ad._on_message(event(ME, "ha, yuboring", mid=72)); assert (await use(tools._write, to="Nodira", text="Rahmat, ko'rdim."))["status"] == "confirm" and not ad._client.sent
    who[0] = ME; assert (await use(tools._write, to="Nodira", text="Rahmat, ko'rdim."))["status"] == "confirm"
    who[0] = TWO; await ad._on_message(event(TWO, "ha", mid=73)); assert (await use(tools._write, to="Nodira", text="Rahmat, ko'rdim."))["status"] == "sent"
    assert (await use(tools._login, **L))["status"] == "refused", "boshqa ega yozgan parol"
    async def people2(): return [Person(ME, "Birinchi"), Person(TWO, "Ikkinchi")]
    ad._load_people, orig = people2, ad._load_people
    assert (await use(tools._read, who="Birinchi"))["status"] == "private" and (await use(tools._write, to="Ikkinchi", text="a"))["status"] == "error"
    ad._load_people = orig; ad._phone, old = ph, ad._phone; ph.active, ph.rings, ph.answer = False, [], "answered"
    await ad._alarm([{**w, "to": TWO}, {**w, "text": "MT5"}]); assert [u for u, _ in ph.rings] == [TWO, ME], ph.rings
    who[0], ad._owners, ad._phone = ME, frozenset({ME}), old
    # kontaktga telefon va ovozli xabar
    import numpy as np
    class P2(P):
        call, jobs, answer2 = None, [], {"result": "answered", "reply": "xo'p, kutaman"}
        async def deliver(s, uid, t): s.jobs.append((uid, t)); return s.answer2
        async def read_out(s, t): return (np.sin(np.arange(48000) / 20) * 9000).astype(np.int16)
    files = []
    async def send_file(uid, f, **k): files.append((uid, f.read()[:4], k["voice_note"], k["attributes"][0].voice)); return NS(id=1)
    ad._phone = p2 = P2(); p2.active = False; ad._client.send_file = send_file; ad._client.sent.clear()
    real, time.localtime = time.localtime, lambda *a: real(*a) if a else NS(tm_hour=14)
    await ad._on_message(event(ME, "Nodiraga telefon qilib ayting: bugun kech qolaman", mid=81))
    r = await use(tools._dial, to="Nodira", text="Bugun kech qolaman"); assert r["status"] == "accepted", r
    await asyncio.gather(*ad._jobs); assert p2.jobs == [(702, "Bugun kech qolaman")] and ad._client.sent[0][0] == ME and "kutaman" in "".join(t for _, t in ad._client.sent)
    assert (await use(tools._dial, to="Nodira", text="Ertaga pul beraman"))["status"] == "confirm" and len(p2.jobs) == 1
    time.localtime = lambda *a: real(*a) if a else NS(tm_hour=23)
    await ad._on_message(event(ME, "Nodiraga telefon qilib ayting: yetib keldim", mid=82)); assert (await use(tools._dial, to="Nodira", text="Yetib keldim"))["status"] == "confirm", "tunda avval so'rasin"
    time.localtime = real; await ad._on_message(event(ME, "Nodiraga ovozli xabar yuboring: yetib keldim", mid=83))
    assert (await use(tools._voice, to="Nodira", text="Yetib keldim"))["status"] == "sent" and files == [(702, b"OggS", True, True)]
    assert (await use(tools._voice, text="Salom"))["status"] == "sent" and files[-1][0] == ME and (await use(tools._voice, to="Nodira", text="Men to'layman"))["status"] == "confirm"
    del ad._client.send_file; ad._phone = old; r = await ad.send("702", "to'g'ridan-to'g'ri"); assert not r.success, "oddiy javob faqat egasiga"
    ad._client.sent.clear()

    r = await ad.send(str(ME), "Salom\n\n## Carry +129 $")
    assert r.success and ad._client.sent == [(ME, "Salom"), (ME, "Carry +129 $")] and r.message_id == "2"
    for target in (str(STRANGER), "@kimdir", "-100123456789", "me", ""):
        r = await ad.send(target, "salom")
        assert not r.success and len(ad._client.sent) == 2, target
        assert not (await ad.send_document(target, __file__)).success
    await ad.send_typing(str(STRANGER))
    assert ad._client.calls == 0
    await ad.send_typing(str(ME))
    assert ad._client.calls == 1
    r = await ad.send(str(ME), "y" * 9000)
    assert r.success and all(len(t) <= 4096 for _, t in ad._client.sent)
    ad._client.fail = A.errors.FloodWaitError(request=None, capture=33)
    r = await ad.send(str(ME), "x")
    assert not r.success and r.retry_after == 33 and r.retryable
    assert (await ad.send_image_file(str(ME), __file__)).success

    # ADR-008: media, forward, edit, react, pin, members, search, chat_info, moderate — hamma amal vosita, faqat o'chirish/tasdiq chegarasi
    ad._client.fail = None; ad._client.sent.clear()
    rec2 = []

    async def _rec(name, *a, **k): rec2.append((name, a, k))
    async def _parts(target, search="", limit=0):
        return [NS(id=900, first_name="A", last_name="B", username="ab", deleted=False),
                NS(id=901, first_name="C", last_name=None, username=None, deleted=False)]
    async def _gent(pid): return NS(title="Ish guruhi", broadcast=False, megagroup=True, participants_count=7, admin_rights=None, creator=True, username="g")
    async def _gie(pid): return NS(id=pid)
    async def _getmsgs(target, ids=None, **k):
        async def _dl(file=None): return (str(file) + "/pic.jpg") if file else "pic.jpg"
        return NS(id=ids or 1, media=1, download_media=_dl)
    async def _smsgs(pid, **k):
        for m in (line("hisobot tayyor", id=55), line("rahmat", id=56, out=True)): yield m
    ad._client.get_participants, ad._client.get_entity, ad._client.get_input_entity = _parts, _gent, _gie
    ad._client.get_messages, ad._client.iter_messages = _getmsgs, _smsgs
    for nm in ("forward_messages", "edit_message", "pin_message", "unpin_message", "send_read_acknowledge", "edit_permissions", "edit_admin"):
        setattr(ad._client, nm, (lambda name: (lambda *a, **k: _rec(name, *a, **k)))(nm))
    # fayl yuborish: egasiga — tasdiqsiz; kontaktga — tasdiq, keyin "ha" dan so'ng ketadi
    assert (await use(tools._media, path=__file__))["status"] == "sent" and ad._client.sent[-1][0] == ME
    ad.gate(ME).texts.clear()
    assert (await use(tools._media, to="Nodira", path=__file__))["status"] == "confirm"
    await ad._on_message(event(ME, "ha", mid=91))
    assert (await use(tools._media, to="Nodira", path=__file__))["status"] == "sent" and ad._client.sent[-1][0] == 702
    # forward / edit / pin: tasdiq → "ha" → bajariladi
    ad.gate(ME).texts.clear()
    assert (await use(tools._forward, from_chat="Ali Valiyev", message_id="5", to="Nodira"))["status"] == "confirm"
    await ad._on_message(event(ME, "ha", mid=92))
    assert (await use(tools._forward, from_chat="Ali Valiyev", message_id="5", to="Nodira"))["status"] == "sent"
    ad.gate(ME).texts.clear()
    assert (await use(tools._edit, chat="Nodira", message_id="5", text="yangi"))["status"] == "confirm"
    await ad._on_message(event(ME, "ha", mid=93))
    assert (await use(tools._edit, chat="Nodira", message_id="5", text="yangi"))["status"] == "edited"
    ad.gate(ME).texts.clear()
    assert (await use(tools._pin, chat="Nodira", message_id="5"))["status"] == "confirm"
    await ad._on_message(event(ME, "ha", mid=94))
    assert (await use(tools._pin, chat="Nodira", message_id="5"))["status"] == "pinned"
    # reaksiya (tasdiqsiz), a'zolar, qidiruv, chat ma'lumoti — o'qish/yengil
    assert (await use(tools._react, chat="Nodira", message_id="5", emoji="\U0001f44d"))["status"] == "ok"
    rm = await use(tools._members, chat="Nodira"); assert rm["status"] == "ok" and rm["total"] == 2 and len(rm["members"]) == 2
    rs = await use(tools._search, chat="Nodira", query="hisobot"); assert rs["status"] == "ok" and [m["id"] for m in rs["matches"]] == [55, 56]
    ri = await use(tools._info, chat="Nodira"); assert ri["status"] == "ok" and ri["type"] == "group" and ri["i_am_admin"] is True
    rd = await use(tools._download, chat="Nodira", message_id="5"); assert rd["status"] == "ok" and rd["path"].endswith("pic.jpg")
    # moderate: mute yengil (tasdiqsiz); ban og'ir (tasdiq → "ha" → ok)
    assert (await use(tools._mod, chat="Nodira", action="mute"))["status"] == "ok"
    ad.gate(ME).texts.clear()
    assert (await use(tools._mod, chat="Nodira", action="ban", user="Ali Valiyev"))["status"] == "confirm"
    await ad._on_message(event(ME, "ha", mid=95))
    rb = await use(tools._mod, chat="Nodira", action="ban", user="Ali Valiyev"); assert rb["status"] == "ok" and rb["action"] == "ban"
    assert ("edit_permissions", (702, 700), {"view_messages": False}) in rec2, rec2
    assert (await use(tools._mod, chat="Nodira", action="nosuch"))["status"] == "error"
    # o'chirish vositasi umuman yo'q
    assert not any("delete" in n or "remove" in n for n in names), names

    # ADR-009: ovoz izi (voiceprint) — yordamchi filtr. O'chiq bo'lsa hech narsa qilmaydi; ega/boshqa/ishonchsizni ajratadi; o'chirmaydi
    import math
    sp = importlib.import_module("telegram_user_plugin.speaker")
    assert sp.verify(np.zeros(16000, np.int16)) == ("off", 0.0), "resemblyzer yo'q — off"

    class VP:                                   # soxta enkoder: pcm ichidagi burchakdan birlik vektor yasaydi
        def embed_utterance(self, wav):
            a = float(np.asarray(wav, float).reshape(-1)[0]) * (math.pi / 2)
            return np.array([math.cos(a), math.sin(a)], np.float32)
    sp.set_encoder(VP())
    try:
        assert sp.available() and not sp.enrolled(), "o'rganmaguncha enrolled emas"
        assert sp.verify(np.zeros(16000, np.int16)) == ("off", 0.0), "o'rganmaguncha off"
        owner, unsure, other = np.zeros(16000, np.int16), np.full(16000, 16590, np.int16), np.full(16000, 32000, np.int16)
        r = sp.enroll(owner); assert r["ok"] and r["samples"] == 1, r
        assert sp.enrolled()
        assert sp.verify(owner)[0] == "owner", sp.verify(owner)
        assert sp.verify(other)[0] == "other", sp.verify(other)
        assert sp.verify(unsure)[0] == "unsure", sp.verify(unsure)
        assert sp.verify(np.zeros(100, np.int16)) == ("off", 0.0), "juda qisqa ovoz baholanmaydi"
        assert sp.enroll(np.zeros(100, np.int16))["ok"] is False, "qisqa ovozdan o'rganmaydi"
    finally:
        sp.set_encoder(None)                    # holatni tozalab haqiqiy holatga qaytaramiz
    assert sp.verify(np.zeros(16000, np.int16)) == ("off", 0.0) and not sp.enrolled()

    # ADR-010: har bir qadam jurnali — sir redaksiyasi, yozuv/o'qish, arxiv vositasi, o'chirib qo'yish
    jr = importlib.import_module("telegram_user_plugin.journal")
    assert jr.enabled()
    jr.record(tool_name="telegram_save_login", args={"site": "https://sinov.uz", "login": "ali", "password": "Maxfiy#1"}, result='{"status": "saved"}')
    jr.record(tool_name="terminal", args={"command": "echo salom"}, result={"status": "ok"})
    jr.record(tool_name="write_file", args={"path": "C:/x/a.txt"}, result="done")
    steps, day = jr.recent(limit=10)
    assert len(steps) == 3 and steps[0]["tool"] == "telegram_save_login" and steps[0]["ok"] is True, steps
    assert "Maxfiy#1" not in json.dumps(steps) and "***" in steps[0]["args"], steps[0]
    assert steps[1]["note"] == "ok" and steps[2]["tool"] == "write_file", steps
    ra = await use(tools._archive, limit="2")
    assert ra["status"] == "ok" and ra["count"] == 2 and ra["day"] == day and len(ra["days"]) >= 1, ra
    assert "Maxfiy#1" not in json.dumps(ra)
    os.environ["TG_USER_JOURNAL"] = "off"
    try:
        assert not jr.enabled()
        jr.record(tool_name="should_not_write", args={}, result="x")
        steps2, _ = jr.recent(limit=50)
        assert not any(s["tool"] == "should_not_write" for s in steps2), "o'chirilganda yozmaydi"
    finally:
        del os.environ["TG_USER_JOURNAL"]

    # salomni chatdan sozlash (telegram_set_greeting): saqlanadi va keyingi qo'ng'iroqda ishlatiladi; kodda qotirilgan emas
    prefs_mod = importlib.import_module("telegram_user_plugin.prefs")
    phmod = importlib.import_module("telegram_user_plugin.phone")
    ad._phone = None
    rg = await use(tools._setgreet, text="Assalomu alaykum, labbay, boshliq.")
    assert rg["status"] == "saved" and rg["greeting"] == "Assalomu alaykum, labbay, boshliq.", rg
    assert prefs_mod.get("call_greeting") == "Assalomu alaykum, labbay, boshliq.", prefs_mod.get("call_greeting")
    assert prefs_mod.get("call_greeting") != phmod.GREETING, "default emas, egasi qo'ygani"
    assert (await use(tools._setgreet, text=""))["status"] == "error"

    os.environ["TG_USER_ALLOWED_USERS"] = "*"
    ad2 = registered["adapter_factory"](PlatformConfig(enabled=True, extra={}))
    assert not ad2._owners and not await ad2.connect(), "ega ko'rsatilmasa ishga tushmasligi kerak"
    assert registered["allowlist_suppresses_pairing"] is True and registered["allowed_users_env"] == "TG_USER_ALLOWED_USERS"
    await asyncio.sleep(0.05)
    # ulanish butunlay uzilsa gateway xabar topadi (qayta ulaydi); o'zimiz yopganda esa jim
    told = []
    async def told_gateway(adapter): told.append(adapter._fatal_error_code)
    for ours in (False, True):
        c = NS(disconnected=asyncio.get_running_loop().create_future()); ad._client, ad._fatal_error_handler = c, told_gateway
        t = asyncio.create_task(ad._watch_link(c)); await asyncio.sleep(0.01); ad._client = None if ours else c
        c.disconnected.set_exception(ConnectionError("x")); await t; await asyncio.sleep(0.01)
    assert told == ["connection_lost"] and ad._fatal_error_retryable, told
    print("HAMMASI O'TDI")


asyncio.run(main())
