@echo off
rem Lance Maison en arrière-plan (sans fenêtre). Journal : logs\maison.log
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m maison
