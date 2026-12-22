@echo off
rem ==================================================================
rem  Lokalisierung Nocturna (C++-Texte + SUDS-Dialoge). Doku: docs/LOCALIZATION.md
rem    Lokalisierung.cmd sammeln     = Texte sammeln + .po exportieren (en\Game.po zum Uebersetzen)
rem    Lokalisierung.cmd uebernehmen = uebersetzte .po importieren + Game.locres bauen
rem  Editor muss zu sein. Log: .lokal\lokalisierung.txt (nur Fehler werden gezeigt)
rem ==================================================================
setlocal
set "ENGINE=%EWIGFELS_ENGINE%"
if "%ENGINE%"=="" set "ENGINE=C:\Program Files\Epic Games\UE_5.8"
set "CMD=%ENGINE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
cd /d "%~dp0..\.."
tasklist /FI "IMAGENAME eq UnrealEditor.exe" 2>nul | "%SystemRoot%\System32\find.exe" /I "UnrealEditor.exe" >nul
if not errorlevel 1 (
  echo EDITOR OFFEN: bitte erst schliessen.
  exit /b 3
)
if not exist .lokal mkdir .lokal
if /I "%~1"=="sammeln" (
  set "CONFIGS=Config/Localization/Game_Gather.ini;Config/Localization/Game_Export.ini"
) else if /I "%~1"=="uebernehmen" (
  set "CONFIGS=Config/Localization/Game_Import.ini;Config/Localization/Game_Compile.ini"
) else (
  echo Aufruf: Lokalisierung.cmd sammeln ^| uebernehmen
  exit /b 2
)
"%CMD%" "%CD%\Ewigfels.uproject" -run=GatherText -config="%CONFIGS%" -unattended -nop4 -nosplash -NullRHI > .lokal\lokalisierung.txt 2>&1
set "ERG=%ERRORLEVEL%"
findstr /I /C:"Error:" .lokal\lokalisierung.txt
if "%ERG%"=="0" (
  echo LOKALISIERUNG OK
  python Scripts\Tools\lokalisierung.py check
  exit /b 0
)
echo LOKALISIERUNG FEHLER (Code %ERG%), siehe .lokal\lokalisierung.txt
endlocal & exit /b 1
