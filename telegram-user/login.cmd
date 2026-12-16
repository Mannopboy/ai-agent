@echo off
rem Hermes muhitidagi (telethon bor) python ni topib login.py ni ishga tushiradi
setlocal
chcp 65001 >nul
set "PY="
for /d %%E in ("%LOCALAPPDATA%\hermes\installs\*") do for /d %%V in ("%%E\environments\*") do if exist "%%V\venv\Lib\site-packages\telethon\__init__.py" set "PY=%%V\venv\Scripts\python.exe"
if not defined PY (echo telethon topilmadi: hermes plugins enable telegram-user & exit /b 1)
"%PY%" -X utf8 "%~dp0login.py"
