@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py extract_disc.py
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python extract_disc.py
    ) else (
        echo Python was not found. Install it from https://www.python.org/downloads/
        echo and tick "Add python.exe to PATH" in the installer, then run this again.
    )
)
pause
