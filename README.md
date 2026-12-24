# Hermes + Telegram userbot: kompyuteringizni Telegram'dan boshqaring

Alohida Telegram akkaunt ichida yashaydigan AI yordamchi. Unga do'stingizga yozgandek yozasiz yoki **qo'ng'iroq qilasiz**,
u esa ishni kompyuteringizda bajaradi va o'zbekcha javob beradi.

Asosi: [Hermes Agent](https://github.com/NousResearch/hermes-agent) (Nous Research). Bu repo unga `telegram-user` plaginini,
o'zbekcha nutqni va o'rnatgichni qo'shadi.

| Nima qila oladi | Misol |
|---|---|
| Kompyuterda ish bajaradi | "Chrome'ni och", "ish stolini skrinshot qilib tashla" |
| Ovozli xabar, rasm, video tushunadi | golosovoy yuborasiz, u bajaradi |
| Telefonda gaplashadi | akkauntga Telegram'dan qo'ng'iroq qiling yoki "menga tel qil" deng |
| Kontaktlarga yozadi | "Aliga yoz: kech qolaman" |
| Kimdir yozsa, javob tayyorlaydi | "Ali yozibdi, javob ber": matnni ko'rsatadi, siz "ha" desangiz yuboradi |
| Kontaktga telefon qiladi | "Aliga telefon qilib ayt: majlis 3 da": javobini sizga yozib beradi |
| Ovozli xabar yuboradi | "Aliga ovozli xabar yubor: yetib keldim" |
| Sayt va dasturga kiradi | login-parolni bir marta berasiz, shifrlangan omborda saqlaydi |
| Ekran qulfda ham ishlaydi | `Win+L`; xohlasangiz Windows paroli kiritilmasdan ham |

---

## Ikki rejim: bot yoki userbot

O'rnatishda (`.\ORNATISH.cmd kirish`) rejim tanlanadi:

- 🤖 **bot** — BotFather boti. Faqat egasi bilan gaplashadi, kompyuterni boshqaradi, o'zi admin bo'lgan kanal/guruhga post qiladi. **Qo'ng'iroq yo'q, odamlarga o'zi yoza olmaydi, kanal tarixini o'qiy olmaydi.** Alohida SIM kerak emas (lekin `api_id`/`api_hash` baribir kerak). Xavfsizroq.
- 👤 **userbot** — alohida Telegram akkaunt. Qo'ng'iroq qiladi, kontaktlarga yozadi, kanal/guruhlarni to'liq o'qiydi. Alohida SIM kerak.

Ikkala rejimda ham egasi so'raganda Telegram ruxsat bergan hamma amal bajariladi (media yuborish/yuklash, forward, tahrir, reaksiya, pin, a'zolar, qidiruv, guruh admin). Faqat ikki chegara: hech narsa **o'chirilmaydi**, boshqalarga ta'sir qiladigan amal **tasdiq**dan keyin ketadi.

To'liq rejim-aware qo'llanma (0→100%): **[ORNAT.md](ORNAT.md)**. Quyidagi bosqichlar userbot uchun yozilgan; bot rejimida 1-bosqichda SIM emas, BotFather tokeni kerak, 6-bosqichda rejim `2` tanlanadi.

---

## Boshlashdan oldin: 3 ta muhim gap

1. **Userbot akkaunti alohida bo'lsin.** O'zingizning asosiy akkauntingizni ulamang. Yangi SIM yoki bo'sh raqamga alohida Telegram oching.
2. **Egasi qilib yozilgan odam kompyuteringizni to'liq boshqaradi:** fayllar, dasturlar, saqlangan parollar. Faqat o'zingizni yozing.
3. **`account.session` fayli akkauntning kalitidir.** `%LOCALAPPDATA%\hermes` papkasini hech kimga bermang va hech qayerga yuklamang.

Telegram oddiy akkauntni dastur boshqarishini cheklab qo'yishi mumkin, ayniqsa yangi akkaunt ko'p odamga yozsa. Shuning uchun plaginda
soatiga 15 ta, kuniga 40 ta chegara bor.

## Kerak bo'ladi

- Windows 10 yoki 11 (64-bit), kamida 8 GB xotira, 15 GB bo'sh joy, internet.
- AI akkaunt: Claude, ChatGPT (Codex), OpenRouter yoki Hermes qo'llaydigan boshqasi. Xarajati o'sha akkauntdan ketadi.
- Userbot uchun alohida Telegram akkaunt (telefon raqami va unga keladigan kod).
- O'zingizning asosiy Telegram akkauntingiz.

Jami vaqt asosan yuklab olishga ketadi: birinchi o'rnatishda bir necha gigabayt keladi.

---

## Ikki yo'l bor

**A. O'zim qilaman.** Pastdagi 1-7-bosqichlarni tartib bilan bajaring.

**B. AI qilsin.** Claude Code, Codex yoki shunga o'xshash, kompyuteringizda buyruq bajara oladigan agentni oching va shuni yuboring:

```text
https://github.com/Mannopboy/ai-agent reposini shu kompyuterga klon qil, AGENTS.md va README.md ni o'qi
va Hermes userbotni oxirigacha o'rnat. [ODAM] deb belgilangan qadamlarda to'xtab, menga aynan nima qilishimni ayt.
Parol, kod va kalitlarni mendan chatda so'rama.
```

Bosqichlar belgisi: **[ODAM]** faqat siz (parol, kod, rozilik), **[IKKALASI]** siz ham, AI ham bajara oladi.
Har bosqich oxirida **Tekshirish** bor: natija boshqacha bo'lsa, keyingisiga o'tmang.

---

## 1-bosqich. Telegram ma'lumotlarini tayyorlash [ODAM]

1. **Alohida akkaunt oching.** Userbot raqami bilan Telegram'ga kiring, ism qo'ying va *Sozlamalar > Maxfiylik > Ikki bosqichli tekshiruv* ni yoqing.
2. **Kontaktlarni qo'shing.** Hermes faqat shu akkauntning kontaktlariga yoza oladi. Kerakli odamlarni va o'zingizni o'sha akkauntga kontakt qiling.
3. **`api_id` va `api_hash` oling.** <https://my.telegram.org> ga **userbot raqami** bilan kiring, *API development tools* ni oching,
   istalgan nom bilan ilova yarating va ikkala qiymatni saqlab qo'ying. `api_hash` ni hech kimga bermang.
4. **O'z ID raqamingizni biling.** **Asosiy** akkauntingizdan [@userinfobot](https://t.me/userinfobot) ga `/start` yozing, u raqamli `Id` beradi.

**Tekshirish:** qo'lingizda 4 ta narsa bor: `api_id`, `api_hash`, o'zingizning ID raqamingiz, userbotning telefon raqami.

## 2-bosqich. Hermes'ni o'rnatish [IKKALASI]

PowerShell oching (administrator kerak emas):

```powershell
iex (irm https://hermes-agent.nousresearch.com/install.ps1)
```

Bu manzil ba'zi tarmoqlarda `403` beradi. Unda o'sha o'rnatgichning GitHub'dagi nusxasini oling:

```powershell
iex (irm https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.ps1)
```

Savollarga: AI akkauntni hozir ulasangiz bo'ladi (3-bosqich), xabarlashuv platformalarini (Telegram, Discord) **o'tkazib yuboring**:
oddiy Telegram bot bu yerda kerak emas.

**Tekshirish:** YANGI terminalda

```powershell
hermes --version
```

`Hermes Agent v1...` chiqishi kerak.

## 3-bosqich. AI akkauntni ulash [ODAM]

```powershell
hermes model
```

Provayderni tanlang, brauzerda akkauntingizga kiring yoki API kalitni kiriting, keyin modelni tanlang. Bu loyiha `claude-sonnet-5-5` bilan
sinalgan. Telefonda gaplashish uchun tez model yaxshi, eng katta model sekin javob beradi. Obunangiz boshqa dasturda ishlatishga ruxsat berishi va
qo'shimcha pul yechilishini provayderingizdan tekshiring.

**Tekshirish:**

```powershell
hermes -z "Faqat 'tayyor' deb javob ber"
```

`tayyor` kelishi kerak. Kelmasa, davom etmang: muammo Telegram'da emas, AI akkauntda.

## 4-bosqich. Bu repo'ni olish [IKKALASI]

```powershell
git clone https://github.com/Mannopboy/ai-agent.git "$HOME\ai-agent"
```

```powershell
cd "$HOME\ai-agent"
```

`git` bo'lmasa: GitHub sahifasida *Code > Download ZIP*, papkani oching va terminalni o'sha papkada oching.

## 5-bosqich. O'rnatish [IKKALASI]

Odam uchun eng osoni: **`ORNATISH.cmd` ni ikki marta bosing.** U 5, 6 va 7-bosqichlarni ketma-ket o'zi bajaradi, sizdan faqat Telegram
ma'lumotlarini so'raydi. Tugagach, 7-bosqichdagi tekshirishga o'ting.

AI uchun yoki bittalab qilish uchun:

```powershell
.\ORNATISH.cmd nusxa
```

```powershell
.\ORNATISH.cmd model
```

```powershell
.\ORNATISH.cmd sozla
```

- `nusxa` plaginni `%LOCALAPPDATA%\hermes\plugins\telegram-user` ga qo'yadi.
- `model` o'zbekcha nutq modelini yuklaydi (~780 MB). Uzilsa, qayta ishga tushiring: kelgan joyidan davom etadi.
- `sozla` kutubxonalarni o'rnatadi (birinchi marta 10-20 daqiqa) va 13 ta sozlamani yozadi.

**Tekshirish:**

```powershell
.\ORNATISH.cmd holat
```

Birinchi 5 qator `OK` bo'lishi kerak. Qolmagan bo'lsa, o'ng tomonda qaysi qadam kerakligi yozilgan.

## 6-bosqich. Kirish — rejim shu yerda tanlanadi [ODAM]

```powershell
.\ORNATISH.cmd kirish
```

Avval **rejim** so'raydi (`1` = userbot, `2` = bot), keyin `api_id`, `api_hash` (ko'rinmaydi) va **o'zingizning** ID raqamingiz. Keyin:

- 👤 **userbot (1):** userbotning telefon raqami, Telegram'ga kelgan kod, ikki bosqichli parol.
- 🤖 **bot (2):** BotFather **tokeni** (ko'rinmaydi). Tugagach, botni Telegram'da ochib, unga **`/start`** bosing (shundagina bot sizga yoza oladi); kanalga post uchun botni o'sha kanalga **admin** qiling.

Kod, parol va token hech qayerga saqlanmaydi (token shifrlangan `.env` dan boshqa joyga chiqmaydi).

**Tekshirish:** `TAYYOR: ... akkauntiga kirildi` chiqadi. Kodni hech kimga, AI'ga ham yubormang.

## 7-bosqich. Ishga tushirish va sinash [IKKALASI]

```powershell
.\ORNATISH.cmd ishga
```

```powershell
.\ORNATISH.cmd holat
```

`Hammasi joyida` chiqqach, **asosiy akkauntingizdan** userbotga yozib sinang [ODAM]:

| Yuboring | Kutiladi |
|---|---|
| `salom` | bir necha soniyada javob keladi |
| `ish stolini skrinshot qilib yubor` | rasm keladi; birinchi marta ruxsat so'rasa `/approve` deb yozing |
| ovozli xabar: "soat necha bo'ldi?" | to'g'ri tushunadi |
| userbotga Telegram'dan **qo'ng'iroq** | ko'taradi va o'zbekcha gaplashadi |
| `menga tel qil` | o'zi qo'ng'iroq qiladi |
| `Aliga yoz: salom` (yaqin odamingiz ismi) | xabar ketadi |

**Shu bilan 100%.** Hermes endi Windows'ga har kirganingizda fonda o'zi ishga tushadi.

## 8-bosqich (ixtiyoriy). Windows paroli kiritilmasdan ishlashi

`Win+L` bilan qulflangan ekranda u shundoq ham ishlaydi. Kompyuter yonib, hali hech kim parol kiritmagan paytda ham ishlasin desangiz:

```powershell
.\KIRISHDAN-OLDIN.cmd
```

Administrator ruxsatini so'raydi [ODAM]. Nima o'zgartiradi:

- Ikkita rejali vazifa yaratadi: `Hermes Before Login` va `Hermes After Login`. Hermes oddiy foydalanuvchi huquqida ishlaydi.
- Hermes kutilmaganda o'chib qolsa, 5 daqiqa ichida o'zi qayta yonadi (`hermes gateway stop` bilan o'zingiz to'xtatgan bo'lsangiz, yoqmaydi).
- Noutbuk tokka ulangan bo'lsa, qopqog'i yopilganda uxlamaydi. Batareyada avvalgidek uxlaydi.

Windows'ga kirilmagan paytda xabar, qo'ng'iroq va buyruqlar ishlaydi, lekin oynali dasturlarni boshqarib bo'lmaydi: ish stoli hali yo'q bo'ladi.

Bekor qilish: `.\KIRISHDAN-OLDIN.cmd ochirish`

---

## 9-bosqich (ixtiyoriy, 👤 userbot). Ovoz bilan ega tanish — voiceprint

Qo'ng'iroqda yoki ovozli xabarda agent sizning ovozingizni xonadagi boshqa odamlardan ajratadi (begona ovozni e'tiborga olmaydi). Yordamchi filtr — qattiq qulf emas.

```powershell
.\ORNATISH.cmd ovoz
```

Torch yuklaydi (bir necha daqiqa). So'ng userbotga 10–15 soniyalik ovozli xabar yuboring va `ovozimni o'rgan` deng. O'rnatilmasa xususiyat o'chiq qoladi. Shamollash/shovqinda adashishi mumkin, shuning uchun ishonchsiz bo'lsa so'raydi, kar qilib qo'ymaydi. Nozik sozlash: `.env` da `TG_USER_VOICE_SAME` (0.75) / `TG_USER_VOICE_MAYBE` (0.62).

---

## Kundalik ishlatish

**Kontaktga yozish qoidasi.** Odamni va matnni o'zingiz yozsangiz, darrov yuboradi. Matnni Hermes tuzsa, buyruqni ovozda bersangiz yoki uchtadan ko'p
odamga bo'lsa, avval ko'rsatib "ha" kutadi. Siz aytmagan narsani va'da qilmaydi. Kontaktlar yozganini o'zi sizga yubormaydi, "Ali nima deb yozdi?" deb so'raysiz.

**Saytga kirish.** "kabinet.uz ga kir, login ..., parol ..." deb *yozing* (ovozda emas). Parol shifrlangan omborga tushadi, keyingi safar so'ramaydi.
Keyin chatdagi parolli xabarni o'chirib qo'ying. SMS kodni sizdan so'raydi, captcha'ni o'zingiz bajarasiz.

**Kamera / LAN qurilma — agentga «ko'z».** O'z kameralaringizni ko'rsatish mumkin. Ko'p IP-kamera faqat **http** beradi va ichki manzilda turadi (`http://192.168.10.101`) — ichki/LAN manzil (`192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`, `localhost`, `*.local`) uchun http login **ruxsat** (parol tarmoqdan chiqmaydi); internetdagi sayt esa baribir **https** bo'lishi shart. Yozib bering: "kamera-1 ga kir: `http://192.168.10.101`, login admin, parol admin", so'ng "kamera-1 ga qarab nima ko'rinayotganini ayt". Faqat **o'zingizning** tarmog'ingizdagi qurilmalar — begona IP skanerlanmaydi/buzilmaydi; agent faqat ko'radi. Internetdagi (public) `http://` saytlarga ham kirsin desangiz, `.env` ga `TG_USER_ALLOW_HTTP_LOGIN=1` qo'shing (⚠️ public http parolni ochiq uzatadi — sukutda o'chiq).

**Saqlangan loginlar:** `hermes vault list`, o'chirish: `hermes vault rm <nomi>`

**Hech narsa o'chirmaydi.** Fayl, papka, savat, disk, baza yozuvi, git ishi, saqlangan login: egasi buyursa ham o'chirish to'silgan (`guard.py`, har bir
amal bajarilishidan oldin tekshiriladi). Ko'chirish mumkin. Faylni almashtirsa, eski nusxasi `%LOCALAPPDATA%\hermes\telegram-user\nusxalar` da qoladi.
Bu kuchli to'siq, lekin 100% kafolat emas: ishga tushirilgan begona dastur o'z fayllarini o'chirishi mumkin, muhim narsalaringizning zaxirasi bo'lsin.
O'chirishga ruxsat berish uchun `.env` ga qo'lda `TG_USER_ALLOW_DELETE=1` yozib, `.\ORNATISH.cmd ishga` qiling.

**Boshqa xavfli buyruqlarda** Hermes ruxsat so'raydi: `/approve` yoki `/deny` deb yozasiz.

**Nima qilganini ko'rish (arxiv).** Agent har bir qadamini lokal jurnalga yozib boradi (sukutda yoniq). `arxiv` yoki "bugun nima qilding?" deb yozsangiz, oxirgi qadamlarni ko'rsatadi. Jurnal `%LOCALAPPDATA%\hermes\telegram-user\journal\` da, sirlar yashirilgan, o'chmaydi. O'chirish: `.env` ga `TG_USER_JOURNAL=off`.

**Xulqini sozlash (chatdan).** Agentga oddiy til bilan aytasiz, u o'zini moslaydi va eslab qoladi: "meni boshliq deb chaqir", "telefonni ko'targanda 'Assalomu alaykum, labbay boshliq' de", "hurmat bilan gaplash". Qo'ng'iroq salomi saqlanadi va keyingi qo'ng'iroqdan ishlatiladi (userbot). Agent o'z kodi, fayllari yoki qanday ishlashini hech kimga aytmaydi. Hermes'ning o'zi haqidagi texnik xabarlari ("Self-improvement review", "Memory updated", skill yozildi/tuzatildi, "Context compressed") egaga **yuborilmaydi** — ko'rsin desangiz `.env` ga `TG_USER_SHOW_NOTICES=1`.

**Ikkinchi odam qo'shish.** `.\ORNATISH.cmd kirish` da ID raqamlarni vergul bilan yozing, keyin `.\ORNATISH.cmd ishga`. U odam ham kompyuteringizni
to'liq boshqaradi.

**To'xtatish:** `hermes gateway stop`. **Qayta yoqish:** `.\ORNATISH.cmd ishga`

**Yangilash.** Repo papkasida `git pull`, keyin `.\ORNATISH.cmd nusxa` va `.\ORNATISH.cmd ishga`. Hermes'ning o'zi: `hermes update`.

---

## Muammo chiqsa

Avval `.\ORNATISH.cmd holat`, keyin jurnal: `%LOCALAPPDATA%\hermes\logs\gateway.log`

| Belgi | Sabab va yechim |
|---|---|
| `hermes` topilmadi | terminalni yopib, yangisini oching; bo'lmasa 2-bosqich |
| Xabarga javob yo'q | xabar **asosiy** akkauntdan, shaxsiy chatda bo'lsin (guruhlarni e'tiborsiz qoldiradi); ID to'g'ri yozilganini `kirish` bilan qayta kiriting; 3-bosqich tekshiruvini qiling |
| Kompyuter o'chiq paytda yozgan xabarga javob yo'q | ataylab shunday: eski "ha" keyin biror narsani tasdiqlab yubormasin. Qayta yozing |
| `kirish` da "Telegram'ga ulanib bo'lmadi" | tarmoq to'sgan; telefon internetida urinib ko'ring |
| Telegram N soniya kutishni so'radi | ko'p urinilgan; shuncha kuting |
| Qo'ng'iroqni ko'tarmaydi | jurnalda `[phone]` qatorlarini qidiring; o'sha akkaunt boshqa qurilmada band bo'lmasin; kompyuter uxlab qolmasin |
| Nutqni noto'g'ri tushunadi | yaqinroq va aniqroq gapiring; model internetga ovoz yubormaydi, shu kompyuterda ishlaydi, shuning uchun kuchsiz protsessorda sekin |
| Dasturga parol yozolmayapti | administrator bo'lib ochilgan oynani Hermes boshqara olmaydi; dasturni oddiy oching |
| Hermes o'zidan o'zi o'chib qoldi | Claude yoki boshqa ilova ichidan `hermes gateway restart` qilingan bo'lsa, ilova yangilanganda birga yopiladi. `.\ORNATISH.cmd ishga` bilan yoqing; 8-bosqich qilingan bo'lsa, o'zi tiklanadi |
| `holat` da Telegram ulanmagan, jurnalda `not logged in` | Telegram shu seansni bekor qilgan (masalan, *Qurilmalar* dan tugatilgan). `.\ORNATISH.cmd kirish`, keyin `.\ORNATISH.cmd ishga` |
| Ikki marta javob keladi | bitta akkaunt ikki kompyuterda bir xil ega bilan ishlayapti; bittasini to'xtating |
| Javob bermay qo'ydi, AI xatosi | `hermes -z "salom"` ishlamasa, akkaunt limiti tugagan yoki kirish eskirgan: `hermes model` |

## Nima qayerga ketadi

- Yozishma va buyruqlar siz tanlagan **AI provayderga** boradi.
- Ovozni matnga aylantirish **shu kompyuterda** bo'ladi. Javobni ovozga aylantirish uchun **matn** Microsoft Edge TTS xizmatiga boradi.
- Telegram seansi, kalitlar va parollar `%LOCALAPPDATA%\hermes` da qoladi. Bu repo hech qayerga ma'lumot yubormaydi.

## Butunlay olib tashlash

1. `.\KIRISHDAN-OLDIN.cmd ochirish` (8-bosqichni qilgan bo'lsangiz)
2. `hermes gateway uninstall`, keyin `hermes plugins disable telegram-user`
3. Telefonda userbot akkaunti: *Sozlamalar > Qurilmalar* dan shu seansni tugating.
4. `%LOCALAPPDATA%\hermes\telegram-user` va `%LOCALAPPDATA%\hermes\plugins\telegram-user` papkalarini o'chiring.

---

## Dasturchi uchun

```text
ORNATISH.cmd / .ps1        o'rnatgich: tekshir nusxa model sozla kirish ishga holat
KIRISHDAN-OLDIN.cmd        ixtiyoriy: Windows'ga kirilmasdan ishlash
telegram-user/
  adapter.py               Telegram <-> Hermes, egasini tekshirish, kontaktlar
  guard.py                 o'chirishni to'sish, eski nusxalarni saqlash
  contacts.py              kimga va qachon yozish mumkin (tasdiqlash qoidalari)
  phone.py voice.py stt.py qo'ng'iroq, ovoz, nutqni tanish
  tools.py programs.py     agent vositalari, dasturlarga login
  media.py spool.py power.py human.py login.py
  service/                 kirishdan oldin ishlash
  tests/                   sinovlar
```

Boshqa dasturingizdan ega telefoniga qo'ng'iroq qildirish: `telegram-user/spool.py` dagi `request("matn", "critical")`. Fayl navbatga tushadi, Hermes
qo'ng'iroq qiladi, ko'tarilmasa yozib yuboradi.

Tez sinovlar (Hermes kerak emas): `python -m pytest -q telegram-user/tests`

Sinalgan: Windows 11 Pro, Hermes v1.0.3. Plagin Hermes'ning ichki qismlaridan foydalanadi, shuning uchun yangi versiyada nimadir buzilsa,
[Issues](https://github.com/Mannopboy/ai-agent/issues) ga jurnaldan xato qatorini yozing (kalit va raqamlarsiz).

Nutq modeli: [islomov/rubaistt_v2_medium](https://huggingface.co/islomov/rubaistt_v2_medium) (Apache-2.0), `int8` nusxasi
[Mavlyudabegim/rubaistt-medium-int8-ct2](https://huggingface.co/Mavlyudabegim/rubaistt-medium-int8-ct2); tokenizer
[openai/whisper-medium](https://huggingface.co/openai/whisper-medium) (Apache-2.0). Ular bu repoda saqlanmaydi, o'rnatgich yuklab oladi.

Litsenziya: [MIT](LICENSE)
