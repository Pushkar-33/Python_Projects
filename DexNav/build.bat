@echo off
REM Builds dist\DexNav.exe  (run from this folder)
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name DexNav ^
  --icon assets\dexnav.ico ^
  --add-data "assets;assets" ^
  main.py
echo.
echo Done - your app is at dist\DexNav.exe
pause
