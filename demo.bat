@echo off
setlocal
set "exe=%~dp0dist\DualDynamicCipher.exe"
if not exist "%exe%" exit /b 1
set "demo=%TEMP%\DDC-%RANDOM%-%RANDOM%"
mkdir "%demo%" || exit /b 1
pushd "%demo%" || exit /b 1
start "" /wait "%exe%" --demo
if errorlevel 1 goto fail
if not exist "DDC-demo\05-export.png" goto fail
start "" /wait "%exe%" --resume-demo
if errorlevel 1 goto fail
if not exist "DDC-demo\06-restart.png" goto fail
echo Demo snapshots: %demo%\DDC-demo
popd
pause
exit /b 0
:fail
echo Demo incomplete: %demo%
popd
pause
exit /b 1

