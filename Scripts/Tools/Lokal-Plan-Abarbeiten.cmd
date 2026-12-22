@echo off
rem ==================================================================
rem  Lokale KI arbeitet PLAN.md Schritt fuer Schritt ab - OHNE Fenster.
rem  Gleicher Ablauf wie Lokal-Plan-Live.cmd (lokal_plan.py), nur ohne Warten am Ende.
rem  Aufruf: Lokal-Plan-Abarbeiten.cmd [modell] [schritte, z. B. 6,7]
rem  Protokoll: .lokal\live.txt
rem ==================================================================
setlocal
chcp 65001 >nul
call "%~dp0LokalKI-Umgebung.cmd" %1
cd /d "%~dp0..\.."
set "SCHRITTE="
if not "%~2"=="" set "SCHRITTE=--steps %~2"
python Scripts\Tools\lokal_plan.py --model %MODELL% %SCHRITTE%
exit /b %ERRORLEVEL%
