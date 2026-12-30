@echo off
set "P=%~dp0.venv\Scripts\python.exe"
if not exist "%P%" set "P=python"
"%P%" "%~dp0editor\vc.py" %* & exit /b
