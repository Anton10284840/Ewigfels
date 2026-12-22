@echo off
rem Wie Spiel-Starten.cmd, beginnt aber die Geschichte von vorn (Charakter-Editor, dann Mission M101).
rem Engine-Pfad aendern: Umgebungsvariable EWIGFELS_ENGINE setzen.
setlocal
set "ENGINE=%EWIGFELS_ENGINE%"
if "%ENGINE%"=="" set "ENGINE=C:\Program Files\Epic Games\UE_5.8"
cd /d "%~dp0..\.."
start "" "%ENGINE%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Ewigfels.uproject" -game -NewGame -windowed -ResX=1920 -ResY=1080
endlocal
