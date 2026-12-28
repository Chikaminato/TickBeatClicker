@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py -3"
echo [1/3] Generating vector icon...
%PY% "scripts\generate_icon.py"
if errorlevel 1 exit /b 1
echo [2/3] Building Chinese Release exe...
%PY% -m PyInstaller --noconfirm --clean "TickBeat连点器.spec"
if errorlevel 1 exit /b 1
echo [3/3] Building English Release exe...
%PY% -m PyInstaller --noconfirm --clean "TickBeatClicker.spec"
if errorlevel 1 exit /b 1
if not exist "release_output" mkdir "release_output"
copy /y "dist\TickBeatClicker_v1.0.2_CN.exe" "release_output\" >nul
copy /y "dist\TickBeatClicker_v1.0.2_EN.exe" "release_output\" >nul
echo Done! Release exes are in release_output\
pause
