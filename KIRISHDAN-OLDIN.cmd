@echo off
rem Ixtiyoriy: Windows paroli kiritilmasdan ham ishlashi uchun. Olib tashlash: KIRISHDAN-OLDIN.cmd ochirish
chcp 65001 >nul
if /i "%~1"=="ochirish" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0telegram-user\service\install_admin.ps1" -Ochirish
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0telegram-user\service\install_admin.ps1"
)
set "RC=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RC%
