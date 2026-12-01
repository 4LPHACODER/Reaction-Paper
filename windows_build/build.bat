@echo off
setlocal
cd /d "%~dp0"

:menu
cls
echo ====================================
echo  REACTION PAPER WINDOWS BUILD SYSTEM
echo ====================================
echo.
echo 1. Setup Windows Build Environment
echo 2. Build Standalone Windows Application
echo 3. Build Single EXE
echo 4. Build Debug EXE
echo 5. Build All Versions
echo 6. Create Windows Installer
echo 7. Verify Existing Build
echo 8. Clean Build Files
echo 9. Exit
echo.
set /p CHOICE=Select an option: 

if "%CHOICE%"=="1" goto setup
if "%CHOICE%"=="2" goto onedir
if "%CHOICE%"=="3" goto onefile
if "%CHOICE%"=="4" goto debug
if "%CHOICE%"=="5" goto all
if "%CHOICE%"=="6" goto installer
if "%CHOICE%"=="7" goto verify
if "%CHOICE%"=="8" goto clean
if "%CHOICE%"=="9" goto end
echo Invalid option.
pause
goto menu

:setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
echo Exit code %ERRORLEVEL%
pause
goto menu

:onedir
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" -Mode Onedir
echo Exit code %ERRORLEVEL%
pause
goto menu

:onefile
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" -Mode Onefile
echo Exit code %ERRORLEVEL%
pause
goto menu

:debug
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" -Mode Debug
echo Exit code %ERRORLEVEL%
pause
goto menu

:all
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" -Mode All
echo Exit code %ERRORLEVEL%
pause
goto menu

:installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\build_installer.ps1"
echo Exit code %ERRORLEVEL%
pause
goto menu

:verify
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verify_build.ps1"
echo Exit code %ERRORLEVEL%
pause
goto menu

:clean
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0clean.ps1"
echo Exit code %ERRORLEVEL%
pause
goto menu

:end
exit /b 0
