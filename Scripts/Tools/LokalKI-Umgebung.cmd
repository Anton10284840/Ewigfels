@echo off
rem ==================================================================
rem  Hilfsdatei (nicht direkt starten): stellt Claude Code fuer das
rem  LOKALE Modell ueber Ollama ein. Aufruf: call LokalKI-Umgebung.cmd <modell>
rem  Gilt nur im aufrufenden Fenster, das normale "claude" (Abo) bleibt gleich.
rem ==================================================================
set "MODELL=%~1"
if "%MODELL%"=="" set "MODELL=gemma4:12b"
set "ANTHROPIC_BASE_URL=http://localhost:11434"
set "ANTHROPIC_AUTH_TOKEN=ollama"
set "ANTHROPIC_API_KEY="
set "ANTHROPIC_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_OPUS_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_SONNET_MODEL=%MODELL%"
set "ANTHROPIC_DEFAULT_HAIKU_MODEL=%MODELL%"
set "CLAUDE_CODE_SUBAGENT_MODEL=%MODELL%"
set "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"
