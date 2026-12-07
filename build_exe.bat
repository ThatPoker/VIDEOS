@echo off
REM Ejecuta esto en WINDOWS (no en WSL), en la carpeta donde estan los archivos .py y ffmpeg.exe.
REM Requisitos: Python 3.12 (winget install -e --id Python.Python.3.12) y ffmpeg.exe en esta carpeta.

set PY=
py --version >nul 2>&1 && set PY=py
if "%PY%"=="" (
  python --version >nul 2>&1 && set PY=python
)
if "%PY%"=="" (
  echo No encuentro Python en Windows. Instalalo, cierra esta ventana y vuelve a ejecutar.
  pause
  exit /b 1
)
if not exist ffmpeg.exe (
  echo Falta ffmpeg.exe en esta carpeta.
  pause
  exit /b 1
)

%PY% -m pip install --upgrade pip || goto :error
%PY% -m pip install --upgrade pyinstaller numpy faster-whisper yt-dlp || goto :error

%PY% -m PyInstaller --noconfirm --onedir --console --name ClipperDirectos ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all av ^
  --collect-all onnxruntime --collect-all tokenizers --collect-all yt_dlp ^
  --hidden-import ui_html --hidden-import fuentes --hidden-import clipper ^
  clipper_app.py || goto :error

copy /Y ffmpeg.exe dist\ClipperDirectos\ffmpeg.exe || goto :error
if exist reacciones.txt copy /Y reacciones.txt dist\ClipperDirectos\reacciones.txt
echo.
echo Listo: dist\ClipperDirectos\ClipperDirectos.exe
echo (se abre una ventana negra y tu navegador; deja la ventana negra abierta mientras lo usas)
pause
exit /b 0

:error
echo.
echo Algo fallo (mira los mensajes de arriba). No se creo el .exe.
pause
exit /b 1
