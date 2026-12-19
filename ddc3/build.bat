@echo off
setlocal
cd /d "%~dp0.." || exit /b 1
if not defined DDC_PYTHON set "DDC_PYTHON=.venv\Scripts\python.exe"
call ddc3\test.bat || exit /b 1
"%DDC_PYTHON%" -m PyInstaller --noconfirm --log-level WARN --onefile --windowed --hidden-import win32timezone --paths . --specpath build --name DualDynamicCipher-3.0.0 --add-data "../ddc3/theme.qss:ddc3" --add-data "../ddc3/translations/*.qm:ddc3/translations" ddc3\launcher.py || exit /b 1
set "QT_QPA_PLATFORM=offscreen"
start "" /wait "dist\DualDynamicCipher-3.0.0.exe" --self-test
if errorlevel 1 exit /b 1
"%DDC_PYTHON%" -m ddc3.checksum || exit /b 1
exit /b 0
