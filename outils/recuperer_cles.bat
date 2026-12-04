@echo off
rem Récupère les clés locales des appareils Tuya (QR code Smart Life).
cd /d "%~dp0.."
start "" ".venv\Scripts\pythonw.exe" outils\recuperer_cles.py %*
