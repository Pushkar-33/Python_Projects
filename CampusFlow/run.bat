@echo off
setlocal
cd /d "%~dp0"
if not exist campusflow.env (
  echo campusflow.env was not found.
  echo Run setup.bat first.
  pause
  exit /b 1
)
for /f "usebackq tokens=1,* delims==" %%A in ("campusflow.env") do set "%%A=%%B"
if not exist .venv (
  echo Python environment not found. Run setup.bat first.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python main.py
