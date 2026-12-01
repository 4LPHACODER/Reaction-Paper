@echo off
setlocal
cd /d "%~dp0"
echo Reaction Paper — Windows setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
set ERR=%ERRORLEVEL%
if not "%ERR%"=="0" (
  echo Setup failed with exit code %ERR%
  pause
  exit /b %ERR%
)
echo Setup succeeded.
pause
exit /b 0
