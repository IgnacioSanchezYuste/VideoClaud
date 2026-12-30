@echo off
rem VideoClaud. La primera vez instala lo que falte / The first time it installs whatever is missing.
chcp 65001 >nul
title VideoClaud
cd /d "%~dp0"
if exist ".venv\listo.txt" fc /b ".venv\listo.txt" "editor\requisitos.txt" >nul 2>nul && goto abre
powershell -NoProfile -ExecutionPolicy Bypass -File "editor\instalar.ps1" %VC_INSTALAR%
if errorlevel 1 (pause & exit /b 1)
:abre
rem En una linea: al actualizarse, este archivo cambia mientras se usa / One line: an update replaces this file while it runs
(call vc.cmd app %* & if errorlevel 1 pause) & exit /b
