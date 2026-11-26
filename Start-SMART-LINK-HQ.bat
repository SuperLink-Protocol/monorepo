@echo off
title SMART-LINK HQ (Cluster Exhibition Launcher)
echo ============================================================
echo   SMART-LINK HQ -- Cluster Exhibition Windows Launcher
echo ============================================================
echo.
echo [1] Make sure Windows Wi-Fi is connected to: SMART-LINK-HQ (smartlink123)
echo [2] Plug Arduino Uno into USB (ESP32s stay powered from NodeMCU 5V rail!)
echo.
echo Opening Catppuccin Mocha HQ Dashboard: http://192.168.4.1
start "" http://192.168.4.1
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0smartlink.ps1" hq -LogVerbose
pause
