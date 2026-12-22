@echo off
rem ==================================================================
rem  Laesst die LOKALE KI (Ollama) die PLAN.md OHNE Fenster abarbeiten.
rem  Gedacht fuer Claude per Remote Control (oder Doppelklick).
rem  Aufruf: Lokal-Plan-Abarbeiten.cmd [modell]   (Standard qwen3.5:9b)
rem  Ergebnis/Protokoll: .lokal\letzter-lauf.txt   Auftrag: Scripts\Tools\lokal-auftrag.md
rem  Darf nur: Dateien lesen/aendern, Validatoren, Build-Kurz.cmd und git diff/status.
rem  Kein Commit, kein Push, keine anderen Befehle.
rem ==================================================================
setlocal
chcp 65001 >nul
call "%~dp0LokalKI-Umgebung.cmd" %1
cd /d "%~dp0..\.."
if not exist PLAN.md (
  echo Keine PLAN.md im Projektordner gefunden.
  exit /b 2
)
if not exist .lokal mkdir .lokal
echo Lokale KI (%MODELL%) arbeitet PLAN.md ab ...
type "%~dp0lokal-auftrag.md" | claude -p --model %MODELL% --max-turns 150 ^
  --permission-mode acceptEdits ^
  --allowedTools "Read" "Edit" "Write" "Grep" "Glob" "Bash(python Scripts/Tools/validate_data.py:*)" "Bash(python Scripts/Tools/validate_combat.py:*)" "Bash(python Scripts/Tools/validate_spells.py:*)" "Bash(Scripts/Tools/Build-Kurz.cmd)" "Bash(./Scripts/Tools/Build-Kurz.cmd)" "Bash(git diff:*)" "Bash(git status:*)" ^
  > .lokal\letzter-lauf.txt 2>&1
set "ERG=%ERRORLEVEL%"
echo Fertig (Code %ERG%). Protokoll: .lokal\letzter-lauf.txt
endlocal & exit /b %ERG%
