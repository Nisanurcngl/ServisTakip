@echo off
setlocal
call "%~dp0ServisTakip-i-Ac.cmd" --guncelle
if errorlevel 1 exit /b %errorlevel%
call "%~dp0ServisTakip-i-Ac.cmd"
exit /b %errorlevel%
