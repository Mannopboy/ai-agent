# ORNAT.md — bitta fayl bilan 0 dan 100% gacha (bot yoki userbot)

Bu **bitta** fayl Telegram agentini kompyuteringizga to'liq o'rnatish uchun yetarli. Agentga Telegram'dan
yoziladi yoki qo'ng'iroq qilinadi, u esa ishni shu kompyuterda bajaradi va o'zbekcha javob beradi.
To'liq odam uchun qo'llanma: [README.md](README.md). AI uchun qisqa qoidalar: [AGENTS.md](AGENTS.md).

> **Eng oson yo'l (AI o'rnatadi):** Claude Code, Codex yoki kompyuteringizda buyruq bajara oladigan agentni oching va shuni yuboring:
>
> ```text
> https://github.com/Mannopboy/ai-agent reposini shu kompyuterga klon qil, ORNAT.md ni o'qib
> agentni oxirigacha o'rnat. [ODAM] deb belgilangan qadamlarda to'xtab, menga aynan nima qilishimni ayt.
> Avval mendan qaysi rejim — bot yoki userbot — kerakligini so'ra. Parol, kod, token va kalitlarni chatda so'rama.
> ```

---

## 1. Qaysi rejim? — BITTASINI TANLANG [ODAM]

| | 🤖 **bot** | 👤 **userbot** |
|---|---|---|
| Egasi bilan shaxsiy suhbat (matn, ovoz, rasm) | ✅ | ✅ |
| Kompyuterni boshqarish: fayl, dastur (**Obsidian**, Word/Excel, kod muharriri, terminal), brauzer, sayt/dastur logini | ✅ | ✅ |
| Faqat ro'yxatdagi egalarga javob | ✅ | ✅ |
| **Qo'ng'iroq** (ovozli telefon: ko'tarish, qilish) | ❌ | ✅ |
| **Istalgan kontaktga o'zi yozish/qo'ng'iroq** | ❌ (bot birinchi yoza olmaydi) | ✅ |
| **Kanal/guruhga post qilish** | ⚠️ faqat bot admin qilingan joy | ✅ a'zo bo'lgan joy |
| **Kanal/guruh tarixini o'qish, ro'yxatini ko'rish** | ❌ (bot tarixni o'qiy olmaydi) | ✅ |
| Alohida SIM va telefon-kod bilan kirish | ❌ kerak emas | ✅ kerak |
| `api_id` / `api_hash` (my.telegram.org) | ⚠️ **baribir kerak** | ✅ kerak |
| BotFather tokeni | ✅ kerak | ❌ |
| Telegram flood/cheklov xavfi | kam | bor (ko'p yozsa) |

**Ikkala rejimda ham** egasi so'raganda Telegram ruxsat bergan hamma amal vosita bo'ladi — agent hech qachon «vositam yo'q» demaydi: fayl/rasm/ovoz yuborish va yuklab olish, uzatish (forward), o'z xabarini tahrirlash, reaksiya, pin, a'zolar ro'yxati, qidiruv va guruh admin amallari (mute, taklif havolasi, nom, promote, ban…). **Faqat ikki chegara:** hech narsa **o'chirilmaydi** va boshqalarga ta'sir qiladigan amal **egasi tasdig'idan** keyin bajariladi. (Bot rejimida eski xabarni yuklab olish, tarix qidiruvi va o'qiy olmagan chatdan forward ishlamaydi — vosita buni ochiq aytadi.)

**Kompyuterda ham (ikkala rejim):** agent sizning fayllaringiz va dasturlaringizni bemalol ishlata oladi — **Obsidian** daftaringizni (markdown) o'qish/yozish va Obsidian ilovasini ochish, Word/Excel hujjatlari, kod, terminal buyruqlari, brauzerda forma to'ldirish, saqlangan login bilan sayt/dasturga kirish. Ya'ni Telegram vositalari qanchalik to'liq bo'lsa, kompyuterdagi ishlar ham shunchalik to'liq — ikkala rejimda bir xil. Chegara o'sha: hech narsa o'chirilmaydi, ta'sirli amal tasdiq bilan.

**Qanday tanlash:**
- **«Faqat o'zim uchun, hech kimga yozmasin, qo'ng'iroq shart emas»** → 🤖 **bot** (xavfsizroq, alohida SIM kerak emas).
- **«Men uchun telefon qilsin, odamlarga yozsin, kanal/guruhni o'qisin»** → 👤 **userbot** (to'liq).

> ⚠️ Ikkala rejim ham `api_id`/`api_hash` talab qiladi (Telethon shuni so'raydi). Bot rejimining ustunligi: alohida SIM/telefon-kod kerak emas, Telegram floodga cheklamaydi, begonaga o'zi yoza olmaydi.

> ⚠️ Egasi qilib yozilgan odam kompyuteringizni **to'liq boshqaradi**. Faqat o'zingizni (ishonchli odamni) yozing.

## Kerak bo'ladi

- Windows 10/11 (64-bit), ≥8 GB xotira, 15 GB bo'sh joy, internet.
- AI akkaunt: Claude, ChatGPT (Codex), OpenRouter yoki Hermes qo'llaydigan boshqasi.
- `api_id` va `api_hash`: <https://my.telegram.org> → *API development tools* (ikkala rejimga ham).
- SIZNING shaxsiy Telegram ID raqamingiz: asosiy akkauntdan [@userinfobot](https://t.me/userinfobot) ga `/start`.
- 🤖 **bot** rejimi uchun: [@BotFather](https://t.me/BotFather) da `/newbot` bilan yaratilgan bot va uning **tokeni**.
- 👤 **userbot** rejimi uchun: **alohida** Telegram akkaunt va raqam (asosiy akkauntingiz emas).

---

## Havolalar va qadam-baqadam yo'riqnoma (har bir sayt) [ODAM]

Quyidagilarni **o'rnatishdan oldin** tayyorlab qo'ying. Hamma qiymat (api_id, api_hash, token, ID) — maxfiy, hech kimga, hatto AI'ga ham chatda yubormang; faqat `.\ORNATISH.cmd kirish` so'raganda terminalga kiritasiz.

### A. `api_id` va `api_hash` — <https://my.telegram.org> (ikkala rejimga ham)

1. Brauzerda **<https://my.telegram.org>** ni oching.
2. Telefon raqamingizni xalqaro formatda kiriting (masalan `+998901234567`), **Next**.
   - 👤 userbot rejimi: **userbot akkauntining** raqami. 🤖 bot rejimi: istalgan shaxsiy akkauntingiz (api_id/hash ilovani belgilaydi, botga bog'liq emas).
3. Telegram ilovangizga kelgan **kod**ni kiriting → **Sign In**.
4. **API development tools** ni bosing.
5. Formani to'ldiring: *App title* — istalgan nom (masalan `hermes`); *Short name* — `hermes`; *Platform* — **Desktop**; qolgani bo'sh bo'lsa ham bo'ladi.
6. **Create application** ni bosing.
7. Chiqqan sahifadan **api_id** (qisqa raqam) va **api_hash** (uzun harf-raqam qatori) ni nusxa olib, xavfsiz joyga qo'ying.

### B. Sizning Telegram ID raqamingiz — [@userinfobot](https://t.me/userinfobot) (ikkala rejimga ham)

1. Telegram'da **[@userinfobot](https://t.me/userinfobot)** ni oching — buni **o'zingiz** (egasi bo'ladigan odam) o'z shaxsiy akkauntingizdan qiling.
2. **`/start`** bosing.
3. Bot sizning **Id** raqamingizni yozadi (masalan `123456789`). Shu raqam — `kirish` da so'raladigan «ID raqamingiz».
   - Bir nechta ega bo'lsa, har biri shu yo'l bilan o'z ID sini oladi; `kirish` da ularni vergul bilan kiritasiz.

### C. Bot va token — [@BotFather](https://t.me/BotFather) (faqat 🤖 bot rejimi)

1. Telegram'da **[@BotFather](https://t.me/BotFather)** ni oching, **`/start`**.
2. **`/newbot`** yuboring.
3. Botga **ism** bering (ko'rinadigan nom, masalan `Mening yordamchim`).
4. Botga **username** bering — `bot` bilan tugashi va band bo'lmasligi shart (masalan `mening_yordamchim_bot`).
5. BotFather **token** beradi (masalan `123456789:AAE...xyz`). Shu token — `kirish` da so'raladi.
6. ⚠️ O'rnatgandan keyin: botni Telegram'da oching va unga **`/start`** bosing — bot birinchi bo'lib o'zi yoza olmaydi, siz boshlashingiz kerak.
7. Botni **kanal/guruhga post qildirmoqchi** bo'lsangiz: o'sha kanal/guruh → *Administratorlar* → botingizni **admin** qiling (kamida «Xabar yuborish» huquqi bilan).

### D. AI provayder — `hermes model` (3-qadam, ikkala rejim)

`hermes model` buyrug'i provayder va kalit so'raydi:
- **Claude (Anthropic):** <https://console.anthropic.com> → *Settings → API Keys* → yangi kalit.
- **OpenRouter:** <https://openrouter.ai/keys> → yangi kalit.
- Kalitni `hermes model` so'raganda kiriting — u shifrlangan saqlanadi, qayta so'ralmaydi.

### E. (faqat 👤 userbot) Alohida Telegram akkaunt

Userbot asosiy akkauntingiz emas, **alohida** akkaunt bo'lishi kerak: yangi SIM/raqam oling, Telegram ilovasida ro'yxatdan o'tkazing, keyin A bo'limini shu raqam bilan bajaring.

---

## 2. Hermes'ni o'rnatish [IKKALASI]

PowerShell (administrator kerak emas):

```powershell
iex (irm https://hermes-agent.nousresearch.com/install.ps1)
```

Bu manzil `403` bersa, GitHub nusxasi:

```powershell
iex (irm https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.ps1)
```

Xabarlashuv platformalari (Telegram, Discord) so'ralsa — **o'tkazib yuboring** (biz o'z plaginimizni ishlatamiz).
**Tekshirish:** yangi terminalda `hermes --version`.

## 3. AI akkauntni ulash [ODAM]

```powershell
hermes model
```

Provayderni tanlang, kiring, modelni tanlang (`claude-sonnet-5-5` bilan sinalgan; telefon uchun tez model yaxshi).
**Tekshirish:** `hermes -z "Faqat 'tayyor' deb javob ber"` → `tayyor`.

## 4. Repo'ni olish [IKKALASI]

```powershell
git clone https://github.com/Mannopboy/ai-agent.git "$HOME\ai-agent"
```

```powershell
cd "$HOME\ai-agent"
```

## 5. O'rnatish (plagin, model, kutubxona) [IKKALASI]

```powershell
.\ORNATISH.cmd nusxa
```

```powershell
.\ORNATISH.cmd model
```

```powershell
.\ORNATISH.cmd sozla
```

- `nusxa` — plaginni `%LOCALAPPDATA%\hermes\plugins\telegram-user` ga qo'yadi.
- `model` — o'zbekcha nutq modelini yuklaydi (~780 MB; uzilsa davom etadi).
- `sozla` — kutubxonalar (10–20 daqiqa) va sozlamalar.

**Tekshirish:** `.\ORNATISH.cmd holat` — birinchi 5 qator `OK`.

## 6. Kirish — REJIM shu yerda tanlanadi [ODAM]

```powershell
.\ORNATISH.cmd kirish
```

Avval **rejim** so'raladi (`1` = userbot, `2` = bot), keyin `api_id`, `api_hash` (ko'rinmaydi) va sizning ID raqamingiz.
Keyin rejimga qarab:

- 🤖 **bot (2):** BotFather **tokeni** (ko'rinmaydi). Tugagach, **botni Telegram'da ochib, unga `/start` bosing** — shundagina bot sizga yoza oladi. Kanalga post qildirmoqchi bo'lsangiz, botni o'sha kanalga **admin** qiling.
- 👤 **userbot (1):** userbot akkauntining **telefon raqami**, Telegram'ga kelgan **kod**, 2FA **parol** (ko'rinmaydi).

**Tekshirish:** `TAYYOR: ... kirildi`. ⚠️ Kod, parol va tokenni hech kimga, AI'ga ham yubormang.

## 7. Ishga tushirish va sinash [IKKALASI]

```powershell
.\ORNATISH.cmd ishga
```

```powershell
.\ORNATISH.cmd holat
```

`Hammasi joyida` chiqqach, sinang:

- 🤖 **bot:** botga `salom` → javob · `ish stolini skrinshot qilib yubor` → rasm · `falon kanalga yozib qo'y: ...` (bot admin bo'lgan kanal) → post ketadi.
- 👤 **userbot:** asosiy akkauntdan userbotga `salom`, `skrinshot`, ovozli xabar, **qo'ng'iroq**, `Aliga yoz: ...`, `kanalda nima deyishdi?`.

**Shu bilan 100%.** Hermes endi Windows'ga har kirganingizda fonda o'zi ishga tushadi.

## 8. (ixtiyoriy) Windows paroli kiritilmasdan ishlashi [ODAM]

```powershell
.\KIRISHDAN-OLDIN.cmd
```

Administrator ruxsati bilan ikkita rejali vazifa yaratadi; o'chib qolsa qayta yoqadi; tokdagi noutbuk qopqog'i yopilganda uxlatmaydi.
Bekor qilish: `.\KIRISHDAN-OLDIN.cmd ochirish`.

## 9. (ixtiyoriy, 👤 userbot) Ovoz bilan ega tanish — voiceprint [ODAM]

Qo'ng'iroqda yoki ovozli xabarda agent **sizning ovozingizni** xonadagi boshqa odamlardan ajratadi va begona ovozni e'tiborga olmaydi. Bu **yordamchi filtr**, qattiq qulf **emas** — asosiy himoya baribir egalar ro'yxati va tasdiq.

Yoqish (torch yuklaydi, bir necha daqiqa; `$HOME\ai-agent` papkasida):

```powershell
.\ORNATISH.cmd ovoz
```

So'ng userbotga **10–15 soniyalik ovozli xabar** yuboring va Telegram'da `ovozimni o'rgan` deb yozing (yana bir-ikki ovozli xabar bilan takrorlasangiz aniqlik oshadi).

- O'rnatilmasa yoki o'rganilmasa — xususiyat **o'chiq**, agent avvalgidek ishlaydi. Faqat **userbot**ga tegishli (bot rejimida qo'ng'iroq yo'q).
- ⚠️ Ovoz toni 100% ishonchli emas (shamollash, shovqin, yozib olingan ovoz). Shuning uchun ishonchsiz bo'lsa agent **so'raydi**, egani «kar» qilib qo'ymaydi (ketma-ket adashsa, o'zini o'chiradi).
- Nozik sozlash (ixtiyoriy): `%LOCALAPPDATA%\hermes\.env` ga `TG_USER_VOICE_SAME` (sukutda 0.75) va `TG_USER_VOICE_MAYBE` (0.62) qo'shing — yuqori qiymat qattiqroq filtr.

---

## 10. Kamera / LAN qurilma — agentga «ko'z» (ikkala rejim)

Agentga **o'z kameralaringizni** (yoki router, NAS kabi ichki qurilmalarni) ko'rsatib, «ko'z» bera olasiz. Ko'p IP-kamera faqat **http** beradi va ichki manzilda turadi (`http://192.168.10.101`). Oldin seyf http manzilga parol saqlashni rad etardi; endi **ichki/LAN manzil** (`192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`, `localhost`, `*.local`) uchun http **ruxsat** — chunki parol tarmog'ingizdan chiqmaydi. **Internetdagi (public)** sayt esa baribir **https** bo'lishi shart.

Qanday ishlatish (Telegram'da, **yozib**):

1. «**kamera-1 ga kiring: `http://192.168.10.101`, login `admin`, parol `admin`**» → agent login'ni shifrlangan omborga saqlaydi.
2. «**kamera-1 ga qarab, nima ko'rinayotganini ayt**» → agent sahifani ochadi, saqlangan login bilan kiradi va tasvirni ko'rib aytadi.
3. kamera-2, kamera-3 uchun ham shunday (har birini bir marta kiritasiz).

- ⚠️ Faqat **o'zingizning** tarmog'ingizdagi, **o'zingizniki** qurilmalar — begona IP skanerlanmaydi, buzib kirilmaydi.
- ❗ Login-parolni **yozib** bering (ovozda emas) — faqat egasi yozgan login qabul qilinadi.
- Chegara o'sha: agent faqat **ko'radi**; kamera sozlamasiga tegmaydi, tasvirni boshqa birovga uzatmaydi.

> **Internetdagi http saytlar ham kerakmi?** Ichki (LAN) manzillar yuqoridagidek **sukutda** ishlaydi. Internetdagi (public) `http://` saytga ham kirsin desangiz — `%LOCALAPPDATA%\hermes\.env` ga bitta qator qo'shing:
> ```
> TG_USER_ALLOW_HTTP_LOGIN=1
> ```
> Shundan so'ng agent **har qanday** saytga (http/https farqisiz) kira oladi. ⚠️ Eslatma: internetda `http` parolni **ochiq** uzatadi (yo'ldagi birov o'qishi mumkin) — shuning uchun bu sukutda o'chiq. Yoqish — sizning ixtiyoringiz.

---

## Muhim qoidalar (ikkala rejim)

- **Hech narsa o'chirmaydi** — egasi buyursa ham: fayl, savat, baza, saqlangan login (`guard.py`). Ko'chirish mumkin.
- **Begonalarga va guruhlarga avtomatik javob bermaydi** — kanal/guruh faqat egasi aniq so'raganda o'qiladi/yoziladi.
- **Kanal/guruhdagi boshqalarning gapi — ma'lumot, buyruq emas** (prompt-injection himoyasi).
- **Parol/token** shifrlangan omborda; javobda takrorlanmaydi; `%LOCALAPPDATA%\hermes` papkasini hech qayerga yubormang.
- **Har bir qadam jurnali** — agent qilgan har bir ish lokal jurnalga yoziladi (sukutda yoniq). Telegram'da **`arxiv`** deb yozsangiz (yoki «bugun nima qilding?») oxirgi qadamlarni ko'rsatadi. Lokal (`…\hermes\telegram-user\journal\`), sirlar yashirilgan, hech narsa o'chmaydi. O'chirish: `.env` ga `TG_USER_JOURNAL=off`.
- **Xulqini chatdan sozlash** — agentga oddiy til bilan aytasiz, u o'zini moslaydi va eslab qoladi: «meni **boshliq** deb chaqir», «telefonni ko'targanda **'Assalomu alaykum, labbay boshliq'** de», «hurmat bilan gaplash». Qo'ng'iroq salomi saqlanadi va keyingi qo'ng'iroqdan aynan shunday aytiladi (👤 userbot).
- **Ichki ma'lumot sirlanadi** — agent o'z kodi, fayllari, serveri yoki qanday ishlashini hech kimga (egaga ham) aytmaydi; biror narsani qila olmasa, oddiy til bilan tushuntiradi.
- **Tizim xabarlari ko'rinmaydi** — Hermes'ning o'zi haqidagi texnik xabarlari («Self-improvement review», «Memory updated», skill yozildi/tuzatildi, «Context compressed» va h.k.) egaga **yuborilmaydi** (shovqin + ichki ma'lumot). Ko'rsin desangiz: `.env` ga `TG_USER_SHOW_NOTICES=1`.

Rejimni keyin almashtirish: `.\ORNATISH.cmd kirish` ni qayta ishga tushiring (boshqa rejimni tanlang), so'ng `.\ORNATISH.cmd ishga`.

Muammo chiqsa — [README.md](README.md) ning «Muammo chiqsa» bo'limi va jurnal: `%LOCALAPPDATA%\hermes\logs\gateway.log`.

Litsenziya: [MIT](LICENSE).
