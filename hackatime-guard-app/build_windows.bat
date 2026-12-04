@echo off
REM Builds HackatimeGuard.exe and, if Inno Setup is installed, HackatimeGuard-Setup.exe (the real installer).
cd /d "%~dp0"
py -3 -m venv .buildenv || goto :fail
call .buildenv\Scripts\activate.bat
pip install -q -r requirements-build.txt || goto :fail
pyinstaller --noconfirm --clean --onefile --windowed --name HackatimeGuard ^
  --icon assets\icon.ico --add-data "dashboard.html;." --collect-data tzdata --collect-data certifi ^
  guard.py || goto :fail
set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if exist "%ISCC%" ("%ISCC%" installer.iss || goto :fail) else echo (Inno Setup not found: skipped the installer. Get it free from jrsoftware.org/isdl.php)
echo.
echo Done. Files in dist\ :  HackatimeGuard.exe  and  HackatimeGuard-Setup.exe
exit /b 0
:fail
echo Build failed.
exit /b 1
