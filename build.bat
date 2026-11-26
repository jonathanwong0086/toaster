@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv || goto :err
.venv\Scripts\python -m pip install -q -r requirements.txt pyinstaller || goto :err
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onedir --windowed --name Toaster ^
  --icon assets\Toaster.ico --hidden-import pystray._win32 --collect-all winrt ^
  --add-data "shortcut.ps1;." --add-data "assets\logo.png;assets" --add-data "assets\Toaster.ico;assets" ^
  main.py || goto :err
rmdir /s /q build 2>nul
del Toaster.spec 2>nul
echo Done: dist\Toaster\Toaster.exe
goto :eof
:err
echo Build failed.
exit /b 1
