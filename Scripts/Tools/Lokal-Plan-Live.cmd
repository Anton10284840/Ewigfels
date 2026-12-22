@echo off
rem ==================================================================
rem  Lokale KI arbeitet PLAN.md Schritt fuer Schritt ab - SICHTBAR.
rem  Das Fenster zeigt live, was die KI liest, schreibt und prueft.
rem  Gleiches steht in .lokal\live.txt.
rem  Aufruf: Lokal-Plan-Live.cmd [modell] [schritte, z. B. 6,7]
rem  Claude startet es per Remote Control mit:
rem    start "Lokale KI arbeitet" cmd /c Scripts\Tools\Lokal-Plan-Live.cmd
rem ==================================================================
setlocal
chcp 65001 >nul
title Lokale KI arbeitet
call "%~dp0LokalKI-Umgebung.cmd" %1
cd /d "%~dp0..\.."
set "SCHRITTE="
if not "%~2"=="" set "SCHRITTE=--steps %~2"
python Scripts\Tools\lokal_plan.py --model %MODELL% %SCHRITTE%
set "ERG=%ERRORLEVEL%"
echo.
echo Fertig. Das Fenster schliesst sich in 2 Minuten von selbst (oder Taste druecken).
timeout /t 120 >nul
endlocal & exit /b %ERG%
