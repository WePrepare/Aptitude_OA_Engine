@echo off
REM ============================================================
REM  M10 - Aptitude / OA Engine, on its own.
REM
REM  This module's services only (PORTS.txt: API 8110, web 5210).
REM  It writes a section's results to M04 when M04 is up; that is optional.
REM  The backend's venv is Python 3.12.
REM
REM  Usage:  start_aptitude.bat          launch M10
REM          start_aptitude.bat -Check   verify prerequisites only
REM ============================================================

cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch.ps1" -Only m10 -Title "M10 - Aptitude - OA Engine" %*
