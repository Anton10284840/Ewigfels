@echo off
rem Startet Nocturna direkt als Spiel (ohne Editor-Fenster). Desktop-Verknuepfung "Nocturna spielen" zeigt hierher.
rem Engine-Pfad aendern: Umgebungsvariable EWIGFELS_ENGINE setzen.
setlocal
set "ENGINE=%EWIGFELS_ENGINE%"
if "%ENGINE%"=="" set "ENGINE=C:\Program Files\Epic Games\UE_5.8"
cd /d "%~dp0..\.."
start "" "%ENGINE%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Ewigfels.uproject" -game -windowed -ResX=1920 -ResY=1080
endlocal
