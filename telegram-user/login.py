"""Alohida Telegram akkauntga bir martalik kirish. Buni akkaunt egasi O'Z terminalida ishga tushiradi.

api_hash va 2FA parol ekranda ko'rinmaydi. Telefon raqami, kod va parol hech qayerga yozilmaydi.
Saqlanadigani: sessiya fayli (telegram-user/account.session) va .env dagi api_id, api_hash, ega ID si.
DIQQAT: sessiya fayli qo'liga tushgan odam akkauntni to'liq boshqaradi.
"""

import asyncio
import os
import re
import shutil
import sys
import time
from getpass import getpass
from pathlib import Path

HOME = Path(os.environ.get("HERMES_HOME") or Path(os.environ["LOCALAPPDATA"]) / "hermes")
ENV = HOME / ".env"
SESSION = HOME / "telegram-user" / "account"


def env_get(key: str) -> str:
    if not ENV.exists():
        return ""
    found = [ln.split("=", 1)[1].strip() for ln in ENV.read_text(encoding="utf-8").splitlines()
             if re.match(rf"\s*{key}\s*=", ln)]
    return found[-1] if found else ""


def env_set(values: dict) -> None:
    if ENV.exists():
        shutil.copy(ENV, ENV.with_name(f".env.bak_{time.strftime('%Y%m%d_%H%M%S')}"))
    else:
        ENV.touch()
    keys = "|".join(map(re.escape, values))
    lines = [ln for ln in ENV.read_text(encoding="utf-8").splitlines() if not re.match(rf"\s*({keys})\s*=", ln)]
    tmp = ENV.with_name(".env.tmp_tguser")
    tmp.write_text("\n".join(lines + [f"{k}={v}" for k, v in values.items()]) + "\n", encoding="utf-8")
    os.replace(tmp, ENV)


def ask(label: str, pattern: str, default: str = "", hidden: bool = False) -> str:
    while True:
        hint = " [saqlangani bor, Enter]" if default and hidden else f" [{default}]" if default else ""
        v = (getpass if hidden else input)(f"{label}{hint}: ").strip() or default
        if re.fullmatch(pattern, v):
            return v
        print("  Format noto'g'ri, qayta kiriting.")


def phone_number(raw: str) -> str:
    """'90 123 45 67', '998901234567', '+998...' -> '+998901234567'. 9 xonali raqam O'zbekistonniki deb olinadi."""
    digits = re.sub(r"\D", "", raw)
    return "+" + ("998" + digits if len(digits) == 9 else digits)


async def main() -> int:
    try:
        from telethon import TelegramClient, errors
    except ImportError:
        print("telethon topilmadi. login.cmd orqali ishga tushiring; avval: hermes plugins enable telegram-user")
        return 1
    print("\nHermes uchun Telegram agentiga kirish. Ikki rejim:")
    print("  1) userbot — alohida Telegram akkaunt (SIM kerak). Qo'ng'iroq qiladi, odamlarga yozadi, kanal/guruhni o'qiydi. To'liq.")
    print("  2) bot     — BotFather boti (SIM kerak emas). Faqat egasi bilan gaplashadi, kanal/guruhga POST qiladi.")
    print("               Qo'ng'iroq, odamlarga yozish va kanal tarixini o'qish YO'Q.")
    is_bot = ask("Rejim (1 = userbot, 2 = bot)", r"[12]", "2" if env_get("TG_USER_MODE") == "bot" else "1") == "2"
    print("\napi_id va api_hash: https://my.telegram.org -> API development tools (ikkala rejimga ham kerak)\n")
    api_id = ask("api_id", r"\d{4,12}", env_get("TG_USER_API_ID"))
    api_hash = ask("api_hash (ko'rinmaydi)", r"[0-9a-fA-F]{32}", env_get("TG_USER_API_HASH"), hidden=True)
    owners = ask("SIZNING shaxsiy Telegram ID'ingiz (faqat shu odamga javob beradi; bir nechta bo'lsa vergul bilan)", r"\d{4,15}(\s*,\s*\d{4,15})*",
                 env_get("TG_USER_ALLOWED_USERS")).replace(" ", "")
    SESSION.parent.mkdir(parents=True, exist_ok=True)
    client = TelegramClient(str(SESSION), int(api_id), api_hash, device_model="Desktop")
    try:
        print("\nTelegram'ga ulanyapman...")
        await asyncio.wait_for(client.connect(), 60)
        if is_bot:
            token = ask("BotFather bot tokeni (123456:ABC...; ko'rinmaydi)", r"\d{6,}:[A-Za-z0-9_-]{30,}", env_get("TG_USER_BOT_TOKEN"), hidden=True)
            try:
                await client.sign_in(bot_token=token)
            except Exception as e:
                print(f"\nXATO: bot tokeni qabul qilinmadi ({type(e).__name__}). BotFather'da /token bilan qayta oling.")
                return 1
            me = await client.get_me()
            if not me.bot:
                print("\nXATO: bu token botga tegishli emas.")
                return 1
            env_set({"TG_USER_MODE": "bot", "TG_USER_BOT_TOKEN": token, "TG_USER_API_ID": api_id, "TG_USER_API_HASH": api_hash,
                     "TG_USER_ALLOWED_USERS": owners, "TG_USER_HOME_CHANNEL": owners.split(",")[0]})
            print(f"\nTAYYOR: bot @{me.username} ga kirildi (bot rejimi).")
            print("MUHIM: botni Telegram'da OCHIB, unga /start bosing — shundagina bot sizga javob yoza oladi.")
            print("Kanalga post qildirmoqchi bo'lsangiz, botni o'sha kanalga admin qiling.")
            print("Keyin: .\\ORNATISH.cmd ishga, so'ng botga 'salom' deb yozing.")
            return 0
        if not await client.is_user_authorized():
            for attempt in range(3):
                phone = phone_number(ask("Hermes akkauntining telefon raqami (+998...)", r"\+?[\d\s()-]{9,20}"))
                try:
                    await client.send_code_request(phone)
                    break
                except errors.PhoneNumberInvalidError:
                    print(f"  Telegram {phone} raqamini tanimadi, tekshirib qayta yozing.")
            else:
                return 1
            env_set({"TG_USER_API_ID": api_id, "TG_USER_API_HASH": api_hash})   # qayta urinishda yana so'ramaslik uchun
            print(f"Kod {phone} ga yuborildi.")
            print("Kod o'sha akkauntning Telegram ilovasiga yoki SMS ga keldi.")
            for attempt in range(3):
                try:
                    await client.sign_in(phone, ask("Kod", r"[\d\- ]{4,10}").replace(" ", "").replace("-", ""))
                    break
                except errors.PhoneCodeInvalidError:
                    print("  Kod noto'g'ri.")
                except errors.SessionPasswordNeededError:
                    for _ in range(3):
                        try:
                            await client.sign_in(password=getpass("2FA parol (ko'rinmaydi): "))
                            break
                        except errors.PasswordHashInvalidError:
                            print("  Parol noto'g'ri.")
                    break
        if not await client.is_user_authorized():
            print("\nKirish amalga oshmadi. Qayta urinib ko'ring.")
            return 1
        me = await client.get_me()
        if me.bot or str(me.id) in owners.split(","):
            print("\nXATO: bu bot yoki sizning asosiy akkauntingiz. Hermes uchun ALOHIDA akkaunt kerak. Chiqib ketyapman.")
            await client.log_out()
            return 1
        env_set({"TG_USER_MODE": "user", "TG_USER_API_ID": api_id, "TG_USER_API_HASH": api_hash, "TG_USER_ALLOWED_USERS": owners, "TG_USER_HOME_CHANNEL": owners.split(",")[0]})
        print(f"\nTAYYOR: {me.first_name or ''} {'@' + me.username if me.username else ''} akkauntiga kirildi (userbot rejimi).")
        print("Endi Hermes'ni qayta ishga tushiring (.\\ORNATISH.cmd ishga) va asosiy akkauntingizdan shu akkauntga 'salom' deb yozing.")
        return 0
    except asyncio.TimeoutError:
        print("\nTelegram'ga ulanib bo'lmadi (tarmoq to'sib qo'ygan bo'lishi mumkin). Keyinroq yoki telefon internetida urining.")
        return 1
    except errors.FloodWaitError as e:
        print(f"\nTelegram {e.seconds} soniya kutishni so'radi. Shundan keyin qayta urining.")
        return 1
    except errors.RPCError as e:
        print(f"\nTelegram rad etdi: {type(e).__name__}")
        return 1
    finally:
        await client.disconnect()


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except (KeyboardInterrupt, EOFError):
        print("\nBekor qilindi.")
        sys.exit(1)
