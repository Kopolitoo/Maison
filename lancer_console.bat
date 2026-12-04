@echo off
rem Lance Maison avec le journal visible (pour essayer). Ctrl+C pour arrêter.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m maison --console
pause
