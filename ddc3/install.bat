@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r ddc3\requirements-dev.txt || exit /b 1
".venv\Scripts\python.exe" -m ddc3.catalogs || exit /b 1
echo DDC3 installed.
