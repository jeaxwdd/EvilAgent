@echo off
title Evil Agent
cd /d "%~dp0"
set "PSModulePath="
if not exist "%~dp0app\bootstrap.ps1" (
  echo.
  echo   Extract the zip file to a folder first, then run Kur.bat.
  echo.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\bootstrap.ps1" %*
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
