@echo off
rem ==================================================================
rem  Claude Code mit LOKALEM Modell (Ollama) starten - 0 Cloud-Tokens.
rem  Doppelklick genuegt. Ohne Angabe: gemma4:12b.
rem  Editor offen (wenig VRAM frei)? Stattdessen "Claude-Lokal-Klein.cmd".
rem  Die Einstellungen gelten nur in diesem Fenster; das normale
rem  "claude" (Abo) bleibt unveraendert.
rem ==================================================================
setlocal
set "MODELL=%~1"
if "%MODELL%"=="" set "MODELL=gemma4:12b"

rem Alles an Ollama statt an Anthropic schicken
set "ANTHROPIC_BASE_URL=http://localhost:11434"
set "ANTHROPIC_AUTH_TOKEN=ollama"
set "ANTHROPIC_API_KEY="
rem Auch Hintergrund-Aufgaben und Sub-Agenten lokal halten
set "ANTHROPIC_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_OPUS_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_SONNET_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_HAIKU_MODEL=%MODELL%"
set "CLAUDE_CODE_SUBAGENT_MODEL=%MODELL%"
set "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"

cd /d "%~dp0..\.."
title Claude LOKAL (%MODELL%) - Ewigfels
echo Lokales Modell: %MODELL%  ^|  Ollama muss laufen.
echo Auftrag zum Beispiel: "Arbeite PLAN.md ab, Schritt fuer Schritt, und hake ab."
claude --model %MODELL%
endlocal
