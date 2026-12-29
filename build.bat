@echo off
rem One-click build: double-click this file.
rem Builds dist\Kinect VMD Polish.exe, then the Inno Setup
rem installer if Inno Setup 6 is installed.
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher ^(py^) not found.
  echo Install Python from https://www.python.org and tick
  echo "py launcher", then run this again.
  pause
  exit /b 1
)

echo Running selftest...
py kinect-vmd-polish.py --selftest
if errorlevel 1 (
  echo Selftest FAILED - not building.
  pause
  exit /b 1
)

echo Installing/upgrading PyInstaller...
py -m pip install --upgrade pyinstaller
if errorlevel 1 (
  echo PyInstaller install failed - check your connection.
  pause
  exit /b 1
)

echo Building exe...
py -m PyInstaller --onefile --windowed --name "Kinect VMD Polish" --icon kinect-vmd-polish.ico kinect-vmd-polish.py
if errorlevel 1 (
  echo PyInstaller build FAILED.
  pause
  exit /b 1
)
echo Built: dist\Kinect VMD Polish.exe

set "ISCC="
where iscc >nul 2>nul && set "ISCC=iscc"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
  echo.
  echo Inno Setup not found - exe built, installer skipped.
  echo Install Inno Setup 6 from https://jrsoftware.org/isinfo.php
  echo then run this file again to also build the installer.
  pause
  exit /b 0
)

echo Building installer...
"%ISCC%" installer.iss
if errorlevel 1 (
  echo Inno Setup compile FAILED.
  pause
  exit /b 1
)
echo.
echo Done: Output\Kinect-VMD-Polish-Setup-1.70.5.3.exe
pause
