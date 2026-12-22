@echo off
rem ==================================================================
rem  Kurzer Build-Check fuer die lokale KI: baut EwigfelsEditor (Win64 Development)
rem  und zeigt NUR Fehlerzeilen (max. 30). Ganzes Log: .lokal\build.txt
rem  Exit 0 = gruen, 1 = Fehler, 3 = Editor offen (kein Build moeglich).
rem  Engine-Pfad aendern: Umgebungsvariable EWIGFELS_ENGINE setzen.
rem ==================================================================
setlocal
set "ENGINE=%EWIGFELS_ENGINE%"
if "%ENGINE%"=="" set "ENGINE=C:\Program Files\Epic Games\UE_5.8"
cd /d "%~dp0..\.."
tasklist /FI "IMAGENAME eq UnrealEditor.exe" 2>nul | "%SystemRoot%\System32\find.exe" /I "UnrealEditor.exe" >nul
if not errorlevel 1 (
  echo EDITOR OFFEN: Build uebersprungen. Schritt mit "Build offen" markieren.
  exit /b 3
)
if not exist .lokal mkdir .lokal
call "%ENGINE%\Engine\Build\BatchFiles\Build.bat" EwigfelsEditor Win64 Development -Project="%CD%\Ewigfels.uproject" -WaitMutex > .lokal\build.txt 2>&1
set "ERG=%ERRORLEVEL%"
findstr /R /C:": error" /C:": fatal error" /C:"error LNK" /C:"error C[0-9]" .lokal\build.txt > .lokal\build-fehler.txt
if "%ERG%"=="0" (
  echo BUILD GRUEN
  exit /b 0
)
echo BUILD FEHLER (Code %ERG%). Erste Fehlerzeilen:
powershell -NoProfile -Command "Get-Content '.lokal\build-fehler.txt' -TotalCount 30"
endlocal & exit /b 1
