
@echo off
cd /d "%~dp0"

echo =====================================
echo       CLIPPER DIRECTOS
echo          MODO DESARROLLO
echo =====================================
echo.

set PY=
py --version >nul 2>&1 && set PY=py
if "%PY%"=="" (
    python --version >nul 2>&1 && set PY=python
)

if "%PY%"=="" (
    echo No encuentro Python en Windows.
    pause
    exit /b 1
)

if not exist ffmpeg.exe (
    echo Falta ffmpeg.exe en esta carpeta.
    pause
    exit /b 1
)

%PY% -m clipper_app

pause
