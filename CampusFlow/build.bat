@echo off
REM ---------------------------------------------------------------
REM  CampusFlow - one-click Windows build  ->  dist\CampusFlow.exe
REM  Run from the project folder:  build.bat
REM ---------------------------------------------------------------
setlocal

if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error

python -m pip install --upgrade pip || goto :error
pip install -r requirements.txt || goto :error

echo Running tests...
python -m unittest discover -s tests || goto :error

echo Building executable...
pyinstaller --noconfirm --clean --onefile --windowed ^
    --name CampusFlow ^
    --collect-all ttkthemes ^
    main.py || goto :error

echo.
echo Done!  Your app is at:  dist\CampusFlow.exe
echo The database (campusflow.db) is created next to the .exe on first launch.
goto :eof

:error
echo.
echo BUILD FAILED - see the messages above.
exit /b 1
