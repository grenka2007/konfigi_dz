@echo off
setlocal
set "exe=python"
if exist "%~dp0.venv\Scripts\python.exe" set "exe=%~dp0.venv\Scripts\python.exe"
"%exe%" "%~dp0src\main.py" %*
