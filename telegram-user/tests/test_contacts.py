import importlib.util, sys
from pathlib import Path
sp = importlib.util.spec_from_file_location("contacts_t", Path(__file__).parents[1] / "contacts.py")
c = importlib.util.module_from_spec(sp); sys.modules["contacts_t"] = c; sp.loader.exec_module(c)
P = c.Person
ALI, ALI2, SHOH, NODIR, OQIL = P(1, "Ali Valiyev", "ali_v", "998901112233"), P(2, "Ali Karimov"), P(3, "Шоҳжаҳон"), P(4, "Nodira Opa"), P(5, "O'qil Ўткир")
ALL = [ALI, ALI2, SHOH, NODIR, OQIL]


def test_find():
    assert c.find("Ali", ALL) == [ALI, ALI2] and c.find("ali valiyev", ALL) == [ALI] and c.find("@ALI_V", ALL) == [ALI]
    assert c.find("+998 90 111-22-33", ALL) == [ALI] and c.find("2", ALL) == [] and c.find("Shohjahon", ALL) == [SHOH] == c.find("Shoxjaxon", ALL)
    assert c.find("Nodir", ALL) == [NODIR] and c.find("Oqil", ALL) == [OQIL] and c.find("Al", ALL) == [] and c.find("", ALL) == [] and c.find("Sardor", ALL) == []


def test_mentioned():
    assert c.mentioned(ALI, ["Aliga yoz: kechikaman"]) and c.mentioned(ALI, ["Valiyevga ayt"]) and c.mentioned(SHOH, ["shohjahonga yoz"])
    assert not c.mentioned(ALI, ["alifbo haqida yoz"]) and not c.mentioned(ALI, ["shu sahifani o'qi"]) and c.mentioned(ALI, ["998901112233 ga yoz"])


def test_gate():
    g = c.Gate()
    assert g.check(ALI, "x") == "confirm"                       # ega hali hech narsa demagan
    g.heard("Aliga yoz: salom", False); assert g.check(ALI, "salom") == "ok"; g.done(ALI, "salom", 0)
    assert g.check(SHOH, "salom") == "confirm" and g.check(SHOH, "salom") == "confirm"      # nomi aytilmagan; model o'zini o'zi tasdiqlay olmaydi
    g.heard("ha", False); assert g.check(SHOH, "salom") == "ok" and g.check(SHOH, "boshqa matn") == "confirm"
    g.heard("Aliga yoz", True); assert g.check(ALI, "kech qolaman") == "confirm"; g.heard("ha", True); assert g.check(ALI, "kech qolaman") == "ok"
    g = c.Gate(); g.heard("Ali, Shohjahon, Nodira, Oqil hammasiga yoz: a", False)
    assert [g.check(p, "a") == "ok" and (g.done(p, "a", 100) or True) for p in (ALI, SHOH, NODIR)] == [True] * 3 and g.check(OQIL, "a") == "confirm"
    g.sent.extend([100] * 15); assert g.check(ALI, "b", 200) == "limit" and g.check(ALI, "b", 100000) != "limit"


def test_trusted_owner(monkeypatch):
    """Egasi ishonch rejimini yoqsa: nomini aytgan odamga agent o'zi tuzgan matn ham darhol ketadi."""
    draft = "Assalomu alaykum, bugun lidga telefon qilishga necha daqiqa kech qoldingiz?"
    g = c.Gate(); g.heard("Aliga yozdingmi", False); g.heard("so'ra o'zidan nech kech qolgan bugun", False)
    assert g.check(ALI, draft) == "confirm"                                         # odatiy rejim o'zgarmagan
    monkeypatch.setenv("TG_USER_TRUST_OWNER", "1")
    g = c.Gate(); g.heard("Aliga yozdingmi", False); g.heard("so'ra o'zidan nech kech qolgan bugun", False)
    assert g.check(ALI, draft) == "ok" and g.check(SHOH, draft) == "confirm"         # faqat nomi aytilgan odamga
    assert g.check(ALI, draft, kind="call:", ask=True) == "confirm"                  # tunda qo'ng'iroq baribir so'raladi
    g.heard("Aliga yoz", True); assert g.check(ALI, "kech qolaman") == "confirm"      # ovozdan tanilgan buyruq baribir so'raladi
    g.sent.extend([100] * 15); assert g.check(ALI, "b", 200) == "limit"


def test_plugin_registers_its_tools():
    """Vositalar bir marta ulanmay qolgan edi: yaml'da yozilgani haqiqatan ro'yxatdan o'tishi kerak."""
    src = (Path(__file__).parents[1] / "__init__.py").read_text(encoding="utf-8")
    yaml = (Path(__file__).parents[1] / "plugin.yaml").read_text(encoding="utf-8")
    tools = (Path(__file__).parents[1] / "tools.py").read_text(encoding="utf-8")
    assert "register_tools(ctx)" in src
    for name in ("telegram_call_owner", "telegram_find_contact", "telegram_save_contact", "telegram_list_chats", "telegram_read_chat_feed", "telegram_post_chat", "telegram_read_chat", "telegram_message_contact", "telegram_save_login", "telegram_program_login", "telegram_call_contact", "telegram_voice_message"):
        assert f"- {name}" in yaml and f'"{name}"' in tools


def test_composed_text_needs_approval():
    assert c.dictated("Bugun kech qolaman.", ["Aliga yoz: bugun kech qolaman"]) and c.dictated("Majlis soat 3 da boshlanadi", ["Aliga majlis soat 3 da boshlanishini yoz"])
    assert not c.dictated("Majlis soat 4 da boshlanadi", ["Aliga majlis soat 3 da boshlanishini yoz"]) and not c.dictated("Xo'p, ertaga pulni beraman", ["Aliga javob yoz"])
    for t in ("ha", "Ha, yubor", "yuboring", "mayli", "xo'p", "bo'ladi"): assert c.approves(t), t
    for t in ("yo'q", "yuborma", "ha, lekin boshqacha yoz", "to'xta", "nima deb yozgan?", "kerak emas", "", "pulni qachon beradi"): assert not c.approves(t), t
    g, draft = c.Gate(), "Assalomu alaykum, xabaringizni ko'rdim."
    g.heard("Ali yozibdi, javob ber", False); assert g.check(ALI, draft) == "confirm" and g.check(ALI, draft) == "confirm"
    g.heard("nima deb yozgan ekan?", False); assert g.check(ALI, draft) == "confirm"
    g.heard("ha yubor", False); assert g.check(ALI, draft + " Ertaga to'layman.") == "confirm"      # tasdiqdan keyin matnni o'zgartira olmaydi
    g.heard("yo'q, yuborma", False); assert g.check(ALI, draft) == "confirm"
    g.heard("mayli, yuboring", False); assert g.check(ALI, draft) == "ok"


def test_save_contact_handles():
    assert c.handle("@Shovkativich567") == ("username", "shovkativich567") and c.handle("shovkativich567") == ("username", "shovkativich567")
    assert c.handle("+998 90 001 49 56") == ("phone", "+998900014956") and c.handle("90 001 49 56") == ("phone", "+998900014956")
    assert c.handle("Ali") == ("", "") and c.handle("12") == ("", "") and c.handle("salom dunyo") == ("", "")
    said = ["o'zin saqla @shovkativich567 ga yoz", "+998 90 001 49 56"]
    assert c.typed("username", "shovkativich567", said) and c.typed("phone", "+998900014956", said)
    assert not c.typed("username", "boshqa_odam", said) and not c.typed("phone", "+998901112233", said)    # sahifadan kelgan raqam emas
    assert c.mentioned(P(9, "Shovkat", "shovkativich567"), ["@shovkativich567 ga yoz"])                    # saqlangach yozish ham ruxsat


def test_tools_register_without_clashes():
    """`add(name, ...)` parametri bilan bir xil nomli maydon plaginni butunlay o'chirib qo'ygan edi (2026-12-19)."""
    import types
    root = Path(__file__).parents[1]
    pkg = types.ModuleType("tgu_t"); pkg.__path__ = [str(root)]; sys.modules["tgu_t"] = pkg
    for m in ("programs", "spool", "tools"):
        spec = importlib.util.spec_from_file_location(f"tgu_t.{m}", root / f"{m}.py"); mod = importlib.util.module_from_spec(spec)
        sys.modules[f"tgu_t.{m}"] = mod; spec.loader.exec_module(mod)
    got = []

    class Ctx:
        def register_tool(self, **kw): got.append(kw["name"])
    sys.modules["tgu_t.tools"].register_tools(Ctx())
    assert {"telegram_save_contact", "telegram_list_chats", "telegram_read_chat_feed", "telegram_post_chat"} <= set(got) and len(got) == len(set(got)) >= 12


def test_post_to_group_needs_the_owner_to_name_it(monkeypatch):
    """ADR-007: guruh/kanalga yozish ham kontaktga yozish qoidalari bilan — nomi aytilmagan joyga yozilmaydi."""
    group = P(-100123, "Ish guruhi", "ish_guruhi")
    g = c.Gate(); g.heard("ish guruhiga yoz: majlis 15:00 da", False)
    assert g.check(group, "Majlis 15:00 da", kind="post:") == "ok"                 # egasi aytgan matn
    assert g.check(group, "Majlis bekor qilindi", kind="post:") == "confirm"        # model o'zi tuzgan matn — tasdiq kerak
    monkeypatch.setenv("TG_USER_TRUST_OWNER", "1")
    assert g.check(group, "Majlis bekor qilindi", kind="post:") == "ok"             # ishonch rejimida nomi aytilgani yetarli
    assert g.check(P(-100999, "Boshqa kanal", ""), "salom", kind="post:") == "confirm"
    assert c.find("ish guruhi", [group]) == [group] and c.find("@ish_guruhi", [group]) == [group]

