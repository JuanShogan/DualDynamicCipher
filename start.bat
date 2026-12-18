@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || goto fail
)
if not exist ".venv\ddc-installed" (
    .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
    type nul > ".venv\ddc-installed"
)
.venv\Scripts\python.exe app.py %* || goto fail
exit /b 0
:fail
echo Check the Python 3.12 installation and dependency versions.
pause
exit /b 1
