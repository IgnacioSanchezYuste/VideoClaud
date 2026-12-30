@echo off
set "P=%~dp0.venv\Scripts\python.exe"
if not exist "%P%" set "P=python"
rem En una linea: al actualizarse, este archivo cambia mientras se usa / One line: an update replaces this file while it runs
"%P%" "%~dp0editor\vc.py" %* && exit /b 0 || exit /b 1
