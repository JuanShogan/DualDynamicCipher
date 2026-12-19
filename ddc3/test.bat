@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
if not defined DDC_PYTHON set "DDC_PYTHON=.venv\Scripts\python.exe"
set "QT_QPA_PLATFORM=offscreen"
"%DDC_PYTHON%" -m ddc3.catalogs || exit /b 1
"%DDC_PYTHON%" -m unittest discover -v || exit /b 1
exit /b 0
