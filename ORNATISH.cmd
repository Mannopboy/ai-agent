@echo off
rem Ikki marta bosing: hammasini o'rnatadi. Bitta qadam uchun: ORNATISH.cmd holat
chcp 65001 >nul
set "Q=%~1"
if not defined Q set "Q=hammasi"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ORNATISH.ps1" -Qadam %Q%
set "RC=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RC%
