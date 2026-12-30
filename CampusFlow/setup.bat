@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo CampusFlow - first-time Windows setup
echo ==========================================
python --version >nul 2>&1 || (
  echo Python was not found. Install Python 3.10+ with "Add Python to PATH".
  pause
  exit /b 1
)
if not exist .venv (
  echo Creating Python virtual environment...
  python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
pip install -r requirements.txt || goto :error
echo.
echo Creating/configuring the local MySQL database...
python setup_database.py || goto :error
echo.
echo Setup complete.
echo Start CampusFlow with run.bat
pause
goto :eof
:error
echo.
echo SETUP FAILED. Read the message above and try again.
pause
exit /b 1
