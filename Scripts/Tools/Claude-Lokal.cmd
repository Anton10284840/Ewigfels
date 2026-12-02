@echo off
rem ==================================================================
rem  Claude Code mit LOKALEM Modell (Ollama) im Fenster starten - 0 Cloud-Tokens.
rem  Doppelklick genuegt. Ohne Angabe: gemma4:12b.
rem  Editor offen (wenig VRAM frei)? Stattdessen "Claude-Lokal-Klein.cmd".
rem ==================================================================
setlocal
call "%~dp0LokalKI-Umgebung.cmd" %1
cd /d "%~dp0..\.."
title Claude LOKAL (%MODELL%) - Ewigfels
echo Lokales Modell: %MODELL%  ^|  Ollama muss laufen.
echo Auftrag zum Beispiel: "Arbeite PLAN.md ab, Schritt fuer Schritt, und hake ab."
claude --model %MODELL%
endlocal
