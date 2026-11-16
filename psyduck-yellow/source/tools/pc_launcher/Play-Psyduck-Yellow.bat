@echo off
rem Psyduck Yellow PC edition launcher. Builds the game from YOUR OWN HeartGold file the first time, then starts it.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Play.ps1"
if errorlevel 1 pause
