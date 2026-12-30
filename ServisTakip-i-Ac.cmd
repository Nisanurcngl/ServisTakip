@echo off
setlocal
pushd "%~dp0" || exit /b 1

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 (
        echo Python 3 gerekli. Python kuruluysa ServisTakip klasorundeki .venv yolunu kontrol edin.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -X utf8 evde_baslat.py %*
set "result=%errorlevel%"
if not "%result%"=="0" pause
popd
exit /b %result%
