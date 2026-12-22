@echo off
setlocal
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" studio.py
) else if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" studio.py
) else (
    python studio.py
)
if errorlevel 1 pause
