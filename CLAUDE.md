# Nocturna (Repo/Präfix `Ewigfels`) – UE 5.8, C++
Open-World-Zauberer-RPG, eigenständig (keine fremden Marken). Budget 0 €, nur Gratis-/CC0-/kommerziell nutzbare Lizenzen, alles Externe in `CREDITS.md`.
Antworten auf Deutsch, kurz, einfach (Nutzer ist Laie). Keine PowerShell-Befehle an den Nutzer: Bauen/Testen läuft per Remote Control.

## Rollen (verbindlich, spart Cloud-Tokens)
- **Claude (Cloud) = Architekt + Prüfer:** Analyse, Architektur, schwierige Fehlersuche, `PLAN.md`, Review. Schreibt selbst nur 🧠-Schritte und kleine Review-Fixes.
- **Lokale KI (Ollama, PC) = Code-Arbeiter:** arbeitet `PLAN.md` ab, hakt `[x]` ab, kleine Anpassungen, Datei-Suche. Modell wählt Claude (Standard `qwen3.5:9b`, muss Werkzeuge können und mit Editor in 12 GB VRAM passen).
- 🧠 bleibt bei Claude: neue `UCLASS`/`USTRUCT`/Interfaces, UPROPERTY/UFUNCTION-Specifier, Replikation/RPCs, `Build.cs`/neue Module, Speicher/GC/Lebensdauer, Engine-APIs, Änderungen über 3+ Dateien.

## Ablauf
1. `/plan <Aufgabe>` → `PLAN.md` im Root: je Schritt eine Datei, exakte Pfade, Klassen, Signaturen, Header-Änderung, Prüfung, `- [ ]`.
2. Claude startet die lokale KI selbst per Remote Control: `Scripts\Tools\Lokal-Plan-Abarbeiten.cmd` (Nutzer muss nichts tun). Nach jedem C++-Schritt baut sie mit `Scripts\Tools\Build-Kurz.cmd` (nur Fehlerzeilen) und repariert höchstens 2×.
3. `/review` → nur `git diff` + `PLAN.md` + Build-Ergebnis prüfen, Fixes, dann committen.

## Lesen sparsam
- Erst `grep -n`/`rg`, dann gezielt Zeilenbereiche. Nie komplett: `GAME_PROMPT.md`, `docs/*_BIBLE.md`, `docs/GDD.md`, `docs/missions/`, `docs/regionen/`, `PROGRESS.md`, `TODO.md`.
- `docs/WEISEN_KATALOG.md` nie (erzeugt); Katalog: `Kernweisen.json` nur per `grep`/Python, Alltagsweisen je Heft in `Katalog/Alltag/NN_<heft>.json` (nur das nötige Heft öffnen).
- Wo was liegt, Kernbegriffe, Befehle: `docs/PROJEKT_KARTE.md` (abschnittsweise).

## Code-Regeln
- Komponenten + Interfaces, keine Monster-Klassen. Präfix `Ewigfels`. Kommentare Deutsch, knapp.
- Datengetrieben: JSON in `Content/Data/**`, Texte über String Tables (DE + EN). Zaubersystem eigen (kein GAS), Dialoge SUDS.
- Koop-fähig: Werte nur mit `HasAuthority()`, Server-RPCs, `DOREPLIFETIME`/OnRep, Optik per Multicast, nie „Spieler 0“.
- Binär-Assets (`*.uasset`, `*.umap`, `art/`) nie in Git.

## Prüfen
- Daten: `python Scripts/Tools/validate_data.py`, `validate_combat.py`, `validate_spells.py --write-doc`.
- C++ in der Cloud nur schreiben, gebaut wird am PC. Build-Logs: nur `error`-Zeilen. Editor offen = kein Build.
- Am PC ist das Plugin Ponytail aktiv (lokale Hooks); seine Hinweise beachten.
- Commits: ein Feature pro Commit, Deutsch. `PROGRESS.md` nach jedem Feature kurz ergänzen.
