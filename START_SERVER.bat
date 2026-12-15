@echo off
title Medicine Identification System - Flask Server
color 0A
cls
echo.
echo  ============================================================
echo   Medicine Identification System - Flask Backend
echo  ============================================================
echo.
echo  Getting your PC's IP address...
echo.

REM Show the PC IP so user can connect from phone
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4" ^| findstr "172.31"') do (
    set PCIP=%%a
)

echo  ============================================================
echo.
echo   On this PC browser:   http://127.0.0.1:5000/app
echo.
echo   On your PHONE:        http://172.31.239.226:5000/app
echo.
echo  ============================================================
echo.
echo  Make sure your phone is connected to this PC's hotspot
echo  OR this PC is connected to your phone's hotspot (same WiFi).
echo.
echo  Press Ctrl+C to stop the server.
echo  ============================================================
echo.

cd /d "%~dp0ML_Backend"

if exist "%~dp0ML_Backend\venv\Scripts\python.exe" (
    echo [INFO] Starting Flask with venv python...
    echo.
    "%~dp0ML_Backend\venv\Scripts\python.exe" app.py
) else (
    echo [INFO] Trying system python...
    echo.
    python app.py
)

echo.
echo  [SERVER STOPPED]
pause
