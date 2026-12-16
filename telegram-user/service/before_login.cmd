@echo off
rem Hermes'ning o'z Python'i bilan before_login.py ni ishga tushiradi (yo'li yangilanishda o'zgaradi, shuning uchun har safar o'qiladi)
setlocal
set "PY="
for /f tokens^=1^ delims^=^" %%P in ('findstr /c:"-m hermes_cli" "%~dp0..\..\..\gateway-service\Hermes_Gateway.cmd"') do set "PY=%%P"
if not defined PY exit /b 1
"%PY%" "%~dp0before_login.py" %*
