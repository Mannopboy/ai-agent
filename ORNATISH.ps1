# Hermes + Telegram userbot o'rnatgichi. ORNATISH.cmd orqali ishga tushiring.
#   hammasi  hamma qadam ketma-ket (odam uchun)
#   tekshir  Hermes bormi
#   nusxa    plaginni Hermes papkasiga nusxalash
#   model    o'zbekcha nutq modelini yuklab olish (~780 MB, uzilsa davom ettiradi)
#   sozla    plaginni yoqish, kutubxonalar va sozlamalar
#   ovoz     (ixtiyoriy) voiceprint: ega ovozini tanish uchun resemblyzer (torch) o'rnatish
#   kirish   Telegram akkauntga kirish (FAQAT odam, o'z terminalida)
#   ishga    Hermes'ni fonda ishga tushirish
#   holat    hammasi joyidami, qaysi qadam qolgan (hech narsani o'zgartirmaydi)
param(
  [ValidateSet('hammasi', 'tekshir', 'nusxa', 'model', 'sozla', 'ovoz', 'kirish', 'ishga', 'holat')][string]$Qadam = 'hammasi',
  [string]$HermesHome = $(if ($env:HERMES_HOME) { $env:HERMES_HOME } else { "$env:LOCALAPPDATA\hermes" })
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:HERMES_HOME = $HermesHome
$src = Join-Path $PSScriptRoot 'telegram-user'
$plug = Join-Path $HermesHome 'plugins\telegram-user'
$model = Join-Path $HermesHome 'telegram-user\models\uz-medium'

# rubaistt_v2_medium (Apache-2.0), CTranslate2 int8. Aniq versiya va nazorat yig'indisi: boshqa fayl kelsa, o'rnatilmaydi.
$hf = 'https://huggingface.co'
$rubai = "$hf/Mavlyudabegim/rubaistt-medium-int8-ct2/resolve/de51d45b838e39258abe0c2a0f724970e75f4bed"
$whisper = "$hf/openai/whisper-medium/resolve/abdf7c39ab9d0397620ccaea8974cc764cd0953e"
$fayllar = @(
  @('config.json', $rubai, '3622a2ddc41ec0e0fd4e68c13c6830f03b90c38d89aaad184de02c8c642cf807'),
  @('preprocessor_config.json', $rubai, 'a6a76d28c93edb273669eb9e0b0636a2bddbb1272c3261e47b7ca6dfdbac1b8d'),
  @('vocabulary.json', $rubai, '5ad28279db5e546349708b9a74736e2c018737ac5a600f1048f1f26c99b85b47'),
  @('tokenizer.json', $whisper, '27fc476bfe7f17299480be2273fc0608e4d5a99aba2ab5dec5374b4482d1a566'),
  @('model.bin', $rubai, '106516c656630af209be714ad8406ff513840a102ec1082d280f195729e01f96'))
$sozlamalar = @(
  @('stt.provider', 'local'), @('stt.language', 'uz'), @('stt.local.model', $model), @('stt.local.device', 'cpu'), @('stt.local.compute_type', 'int8'),
  @('stt.local.initial_prompt', 'claude, google chrome, telegram, skrinshot, golosovoy soobsheniye, kompyuter, ish stoli, papka, yoping, oching, drayver.'),
  @('stt.echo_transcripts', 'false'), @('tts.provider', 'edge'), @('tts.edge.voice', 'uz-UZ-MadinaNeural'), @('display.busy_ack_enabled', 'false'),
  @('display.platforms.telegram_user.memory_notifications', 'off'), @('display.platforms.telegram_user.busy_steer_ack_enabled', 'false'),
  @('platforms.telegram_user.gateway_restart_notification', 'false'))

function Sarlavha($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
function Xato($t) { Write-Host "XATO: $t" -ForegroundColor Red; exit 1 }
function Bormi-Hermes { [bool](Get-Command hermes -ErrorAction SilentlyContinue) }

function Invoke-Tekshir {
  Sarlavha 'Hermes borligini tekshirish'
  if (-not (Bormi-Hermes)) {
    Xato "Hermes topilmadi. README.md ning 2-bosqichini bajaring, YANGI terminal oching va shu faylni qayta ishga tushiring."
  }
  hermes --version | Select-Object -First 1
}

function Invoke-Nusxa {
  Sarlavha 'Plaginni nusxalash'
  New-Item -ItemType Directory -Force $plug | Out-Null
  Copy-Item "$src\*" $plug -Recurse -Force
  Write-Host "Nusxalandi: $plug"
}

function Invoke-Model {
  Sarlavha "O'zbekcha nutq modeli (~780 MB, bir marta)"
  New-Item -ItemType Directory -Force $model | Out-Null
  foreach ($f in $fayllar) {
    $joy = Join-Path $model $f[0]; $qism = "$joy.part"
    if ((Test-Path $joy) -and (Get-FileHash $joy -Algorithm SHA256).Hash -eq $f[2]) { Write-Host "bor: $($f[0])"; continue }
    Write-Host "yuklanmoqda: $($f[0])"
    curl.exe -L --fail --retry 5 --retry-delay 3 -C - --progress-bar -o $qism "$($f[1])/$($f[0])"
    if ($LASTEXITCODE -ne 0) { Xato "$($f[0]) yuklanmadi. Internetni tekshirib, shu qadamni qayta ishga tushiring: kelgan joyidan davom etadi." }
    if ((Get-FileHash $qism -Algorithm SHA256).Hash -ne $f[2]) { Remove-Item $qism -Force; Xato "$($f[0]) buzilib keldi, o'chirildi. Qayta ishga tushiring." }
    Move-Item $qism $joy -Force
  }
}

function Invoke-Sozla {
  Sarlavha 'Kutubxonalar va sozlamalar (birinchi marta 10-20 daqiqa, oynani yopmang)'
  if (-not (Test-Path "$plug\plugin.yaml")) { Xato "Avval 'nusxa' qadamini bajaring." }
  hermes plugins enable telegram-user --no-allow-tool-override
  if ($LASTEXITCODE -ne 0) { Xato "Plagin yoqilmadi. Yuqoridagi yozuvni o'qing, internetni tekshirib qayta ishga tushiring." }
  foreach ($kv in $sozlamalar) {
    hermes config set $kv[0] $kv[1] | Out-Null
    if ($LASTEXITCODE -ne 0) { Xato "Sozlama yozilmadi: $($kv[0])" }
  }
  Write-Host "$($sozlamalar.Count) ta sozlama yozildi."
}

function Invoke-Ovoz {
  Sarlavha "Ovoz bilan ega tanish (voiceprint) — ixtiyoriy, torch tortadi"
  $tele = @(Get-ChildItem "$HermesHome\installs\*\environments\*\venv\Lib\site-packages\telethon\__init__.py" -ErrorAction SilentlyContinue)
  if (-not $tele) { Xato "Avval '.\ORNATISH.cmd sozla' ni bajaring (kutubxonalar o'rnatilmagan)." }
  $ok = 0
  foreach ($t in $tele) {
    $py = Join-Path $t.Directory.Parent.Parent.Parent 'Scripts\python.exe'   # ...\venv\Scripts\python.exe
    if (-not (Test-Path $py)) { continue }
    Write-Host "resemblyzer o'rnatilmoqda (bir necha daqiqa): $py"
    & $py -m pip install --disable-pip-version-check resemblyzer
    if ($LASTEXITCODE -ne 0) { Xato "resemblyzer o'rnatilmadi. Internetni tekshirib, shu qadamni qayta ishga tushiring." }
    $ok++
  }
  if ($ok -eq 0) { Xato "Hermes muhiti (venv) topilmadi. Avval 'sozla' ni bajaring." }
  Write-Host "`nTAYYOR. Endi Telegram'da userbotga 10-15 soniyalik ovozli xabar yuboring, so'ng 'ovozimni o'rgan' deb yozing." -ForegroundColor Green
}

function Invoke-Kirish {
  Sarlavha 'Userbot akkauntiga kirish'
  if ([Console]::IsInputRedirected) { Xato "Bu qadamni odam o'z terminalida bajaradi: kod va parol faqat unga ko'rinishi kerak." }
  Write-Host "Avval rejim so'raladi: 1) userbot (alohida SIM + api_id/api_hash + kod) yoki 2) bot (BotFather tokeni + api_id/api_hash)."
  Write-Host "Ikkala rejimga ham: api_id va api_hash (my.telegram.org) va SIZNING shaxsiy Telegram ID raqamingiz kerak."
  & "$plug\login.cmd"
  if ($LASTEXITCODE -ne 0) { Xato "Kirilmadi. Qayta urinish: .\ORNATISH.cmd kirish" }
}

function Get-Ulanish {
  try { (Get-Content "$HermesHome\gateway_state.json" -Raw -Encoding UTF8 | ConvertFrom-Json).platforms.telegram_user } catch { $null }
}

function Invoke-Ishga {
  Sarlavha "Hermes'ni fonda ishga tushirish"
  $boshi = [DateTime]::UtcNow
  hermes gateway install --start-on-login --no-start-now
  if ($LASTEXITCODE -ne 0) { Xato "Fon xizmati o'rnatilmadi." }
  hermes gateway stop | Out-Null
  # Shu oynadan yoqilsa, Hermes uni ochgan ilovaga (masalan Claude) bog'lanib qoladi va ilova yangilanganda birga yopiladi.
  # Windows'ning o'zi (WMI) yoqsa, mustaqil bo'ladi.
  $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = "wscript.exe //B //Nologo `"$HermesHome\gateway-service\Hermes_Gateway.vbs`"" }
  if ($r.ReturnValue -ne 0) { Xato "Hermes ishga tushmadi (kod $($r.ReturnValue))." }
  foreach ($i in 1..45) {
    $u = Get-Ulanish
    if ($u -and $u.state -eq 'connected' -and ([DateTimeOffset]::Parse([string]$u.updated_at)).UtcDateTime -gt $boshi) {
      Write-Host "`nTAYYOR. O'z Telegramingizdan userbot akkauntiga 'salom' deb yozing." -ForegroundColor Green; return
    }
    Start-Sleep 2
  }
  Xato "Telegram'ga ulanmadi. Jurnal: $HermesHome\logs\gateway.log"
}

function Invoke-Holat {
  Sarlavha 'Holat'
  $script:qoldi = @()
  function Belgi($ok, $nom, $qadam) {
    if ($ok) { Write-Host "OK   $nom" -ForegroundColor Green } else { Write-Host "YOQ  $nom  ->  $qadam" -ForegroundColor Yellow; $script:qoldi += $qadam }
  }
  $h = Bormi-Hermes
  Belgi $h "Hermes o'rnatilgan" 'README.md, 2-bosqich'
  $bir = $true
  foreach ($f in Get-ChildItem $src -Recurse -File -Include *.py, *.yaml, *.cmd, *.ps1) {
    $n = Join-Path $plug $f.FullName.Substring($src.Length + 1)
    if (-not (Test-Path $n) -or (Get-FileHash $n).Hash -ne (Get-FileHash $f.FullName).Hash) { $bir = $false }
  }
  Belgi $bir 'Plagin nusxalangan va shu versiya' '.\ORNATISH.cmd nusxa'
  Belgi (@($fayllar | Where-Object { -not (Test-Path (Join-Path $model $_[0])) }).Count -eq 0) 'Nutq modeli bor' '.\ORNATISH.cmd model'
  $lib = @(Get-ChildItem "$HermesHome\installs\*\environments\*\venv\Lib\site-packages\telethon\__init__.py" -ErrorAction SilentlyContinue).Count -gt 0
  Belgi $lib "Kutubxonalar o'rnatilgan" '.\ORNATISH.cmd sozla'
  $mos = $h -and $lib
  if ($mos) { $mos = ([string](hermes config get stt.local.model)).Trim() -eq $model -and ([string](hermes config get tts.edge.voice)).Trim() -eq 'uz-UZ-MadinaNeural' }
  Belgi $mos 'Sozlamalar yozilgan' '.\ORNATISH.cmd sozla'
  $env_ = if (Test-Path "$HermesHome\.env") { Get-Content "$HermesHome\.env" -Encoding UTF8 } else { @() }
  function Test-EnvKey([string]$k) { [bool]($env_ | Where-Object { $_ -match "^\s*$k\s*=\s*\S" }) }
  $bot = [bool]($env_ | Where-Object { $_ -match '^\s*TG_USER_MODE\s*=\s*bot\s*$' })
  $kalit = (Test-EnvKey 'TG_USER_API_ID') -and (Test-EnvKey 'TG_USER_API_HASH') -and (Test-EnvKey 'TG_USER_ALLOWED_USERS')
  if ($bot) {
    Belgi ($kalit -and (Test-EnvKey 'TG_USER_BOT_TOKEN')) 'Telegram botga kirilgan (bot rejimi)' ".\ORNATISH.cmd kirish  (odam o'zi bajaradi)"
  } else {
    Belgi ($kalit -and (Test-Path "$HermesHome\telegram-user\account.session")) 'Telegram akkauntga kirilgan (userbot rejimi)' ".\ORNATISH.cmd kirish  (odam o'zi bajaradi)"
  }
  $u = Get-Ulanish
  $tirik = $false
  try { $tirik = [bool](Get-Process -Id (Get-Content "$HermesHome\gateway.pid" -Raw | ConvertFrom-Json).pid -ErrorAction Stop) } catch {}
  Belgi ($tirik -and $u.state -eq 'connected') "Hermes ishlayapti va Telegram'ga ulangan" '.\ORNATISH.cmd ishga'
  $oldin = [bool](Get-ScheduledTask 'Hermes Before Login' -ErrorAction SilentlyContinue)
  Write-Host "$(if ($oldin) { 'OK  ' } else { '--  ' }) Windows paroli kiritilmasdan ishlash (ixtiyoriy: KIRISHDAN-OLDIN.cmd)"
  if ($script:qoldi.Count) { Write-Host "`nKeyingi qadam: $($script:qoldi[0])"; exit 1 }
  Write-Host "`nHammasi joyida." -ForegroundColor Green
}

switch ($Qadam) {
  'tekshir' { Invoke-Tekshir }
  'nusxa' { Invoke-Nusxa }
  'model' { Invoke-Model }
  'sozla' { Invoke-Tekshir; Invoke-Sozla }
  'ovoz' { Invoke-Tekshir; Invoke-Ovoz }
  'kirish' { Invoke-Kirish }
  'ishga' { Invoke-Tekshir; Invoke-Ishga }
  'holat' { Invoke-Holat }
  default { Invoke-Tekshir; Invoke-Nusxa; Invoke-Model; Invoke-Sozla; Invoke-Kirish; Invoke-Ishga }
}
exit 0
