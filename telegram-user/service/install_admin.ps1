# Windows paroli kiritilmasdan ham ishlashi uchun ikkita vazifa yaratadi. O'zi administrator ruxsatini so'raydi.
#   "Hermes Before Login"  kompyuter yonganda va har 5 daqiqada: hech kim kirmagan bo'lsa Hermes'ni ishga tushiradi (oddiy foydalanuvchi huquqida)
#   "Hermes After Login"   egasi kirganda Hermes'ni uning ish stoliga o'tkazadi
# Yana: tokka ulangan noutbuk qopqog'i yopilganda uxlamaydi. -Ochirish ikkala vazifani olib tashlaydi.
param([string]$HermesHome = $(if ($env:HERMES_HOME) { $env:HERMES_HOME } else { "$env:LOCALAPPDATA\hermes" }),
      [string]$User = [Security.Principal.WindowsIdentity]::GetCurrent().Name, [switch]$Ochirish)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$log = Join-Path $HermesHome 'logs\before_login_install.log'
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) {
  if (-not $Ochirish -and -not (Test-Path "$HermesHome\plugins\telegram-user\service\before_login.cmd")) { Write-Host "Avval ORNATISH.cmd ni tugating."; exit 1 }
  $a = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -HermesHome `"$HermesHome`" -User `"$User`"" + $(if ($Ochirish) { ' -Ochirish' })
  try { $p = Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList $a } catch { Write-Host "Ruxsat berilmadi, hech narsa o'zgarmadi."; exit 1 }
  Get-Content $log -Encoding UTF8
  exit $p.ExitCode
}
try {
  if ($Ochirish) {
    'Hermes Before Login', 'Hermes After Login' | ForEach-Object { if (Get-ScheduledTask $_ -ErrorAction SilentlyContinue) { Unregister-ScheduledTask $_ -Confirm:$false } }
    "OK: ikkala vazifa olib tashlandi. Qopqoq sozlamasini xohlasangiz Windows'ning quvvat sozlamalaridan qaytaring." | Set-Content $log -Encoding UTF8
    exit 0
  }
  $sid = (New-Object Security.Principal.NTAccount($User)).Translate([Security.Principal.SecurityIdentifier]).Value
  $x = { param($t) [Security.SecurityElement]::Escape($t) }
  $umumiy = '<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>'
  $bosh = '<?xml version="1.0" encoding="UTF-16"?><Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">'
  $oldin = @"
$bosh
  <RegistrationInfo><Description>Runs Hermes while nobody is signed in to Windows</Description></RegistrationInfo>
  <Triggers>
    <BootTrigger><Enabled>true</Enabled><Delay>PT20S</Delay></BootTrigger>
    <EventTrigger><Enabled>true</Enabled><Subscription>&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name='Microsoft-Windows-Kernel-Boot'] and EventID=27]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;</Subscription><Delay>PT20S</Delay></EventTrigger>
    <TimeTrigger><Repetition><Interval>PT5M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition><StartBoundary>2026-01-01T00:00:00</StartBoundary><Enabled>true</Enabled></TimeTrigger>
  </Triggers>
  <Principals><Principal id="Author"><UserId>$sid</UserId><LogonType>S4U</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>$umumiy<StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT0S</ExecutionTimeLimit><Enabled>true</Enabled><Priority>5</Priority></Settings>
  <Actions Context="Author"><Exec><Command>cmd.exe</Command><Arguments>/d /c ""$(& $x "$HermesHome\plugins\telegram-user\service\before_login.cmd")""</Arguments></Exec></Actions>
</Task>
"@
  $keyin = @"
$bosh
  <RegistrationInfo><Description>Moves Hermes to the desktop session after sign-in</Description></RegistrationInfo>
  <Triggers />
  <Principals><Principal id="Author"><UserId>$sid</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>$umumiy<ExecutionTimeLimit>PT0S</ExecutionTimeLimit><Enabled>true</Enabled><Priority>4</Priority></Settings>
  <Actions Context="Author"><Exec><Command>wscript.exe</Command><Arguments>//B //Nologo "$(& $x "$HermesHome\gateway-service\Hermes_Gateway.vbs")"</Arguments></Exec></Actions>
</Task>
"@
  Register-ScheduledTask -TaskName 'Hermes Before Login' -Xml $oldin -Force | Out-Null
  Register-ScheduledTask -TaskName 'Hermes After Login' -Xml $keyin -Force | Out-Null
  powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
  powercfg /setactive SCHEME_CURRENT
  "OK: endi kompyuter yonishi bilan Hermes ishlaydi. Jurnal: $HermesHome\logs\before_login.log" | Set-Content $log -Encoding UTF8
} catch { "XATO: $_" | Set-Content $log -Encoding UTF8; exit 1 }
