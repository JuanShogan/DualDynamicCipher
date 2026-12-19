@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
if not defined DDC_PYTHON set "DDC_PYTHON=.venv\Scripts\python.exe"
if not exist "%DDC_PYTHON%" call ddc3\install.bat
"%DDC_PYTHON%" -m ddc3.app
exit /b %errorlevel%
