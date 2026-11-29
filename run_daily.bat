@echo off
REM JobHunter AI - daily launcher
REM This file exists so Task Scheduler only has to run a simple .bat
REM instead of dealing with python paths + spaces in folder names.

setlocal
cd /d "%~dp0"

if not exist "logs" mkdir "logs"

echo ============================================ >> "logs\run.log"
echo Start: %date% %time% >> "logs\run.log"

REM Try the py launcher first (most reliable on Windows), then python.exe
where py >nul 2>&1
if %errorlevel%==0 (
    echo Using: py launcher >> "logs\run.log"
    py main.py --run >> "logs\run.log" 2>&1
) else (
    where python >nul 2>&1
    if %errorlevel%==0 (
        echo Using: python >> "logs\run.log"
        python main.py --run >> "logs\run.log" 2>&1
    ) else (
        echo ERROR: Python not found on PATH >> "logs\run.log"
        echo ERROR: Python not found on PATH
    )
)

echo Exit code: %errorlevel% >> "logs\run.log"
echo End: %date% %time% >> "logs\run.log"

endlocal
