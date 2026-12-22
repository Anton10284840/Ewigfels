# Nocturna (Repo/Präfix `Ewigfels`) – UE 5.8, C++
Open-World-Zauberer-RPG, eigenständig (keine fremden Marken). Budget 0 €, nur Gratis-/CC0-/kommerziell nutzbare Lizenzen, alles Externe in `CREDITS.md`.
Antworten auf Deutsch, kurz, einfach (Nutzer ist Laie). Keine PowerShell-Befehle an den Nutzer: Bauen/Testen läuft per Remote Control.

## Rollen (verbindlich, spart Cloud-Tokens)
- **Claude (Haupt-Instanz) = Architekt + Prüfer:** Analyse, Architektur, schwierige Fehlersuche, `PLAN.md`, finales Review. Schreibt selbst nur 🧠-Schritte, kleine Review-Fixes und übernimmt, wenn die lokale KI 2× am selben Fehler scheitert.
- **Suchen:** größere Datei-/Code-Suchen an den Sub-Agenten `ue5-explorer` (nur lesen, günstiges Modell, kurze Antwort mit `Datei:Zeile`). Kleine gezielte `grep` darf Claude selbst.
- **Lokale KI (Ollama, PC) = Code-Arbeiter:** arbeitet `PLAN.md` ab, hakt `[x]` ab, Routine-Code, Refactorings, kleine Fixes. Kein Cloud-Sub-Agent für Umsetzung oder Review (kosten Cloud-Tokens).
- **Modelle:** nicht starr. Claude wählt: stark fürs Planen/Prüfen, günstig für Suche, lokal fürs Umsetzen (Standard `qwen3.5:9b`, muss Werkzeuge können, mit Editor in 12 GB VRAM).
- 🧠 bleibt bei Claude: neue `UCLASS`/`USTRUCT`/Interfaces, Specifier-Entscheidungen, Replikation/RPCs, `Build.cs`/Module, Speicher/GC/Lebensdauer, unbekannte Engine-APIs, 3+ verzahnte Dateien.

## Ablauf
1. `/plan <Aufgabe>` → `PLAN.md` im Root: je Schritt eine Datei, exakte Pfade, Signaturen, Prüfung, `- [ ]`. Erster C++-Schritt enthält ein kurzes Musterbeispiel.
2. Claude startet die lokale KI per Remote Control: `start "Lokale KI arbeitet" cmd /c Scripts\Tools\Lokal-Plan-Live.cmd [modell] [schritte]` (sichtbares Fenster, ein Schritt nach dem anderen, Protokoll `.lokal\live.txt`). Nach jedem C++-Schritt `Scripts\Tools\Build-Kurz.cmd` (nur Fehlerzeilen), max. 2 Reparaturen.
3. `/review` → `git diff` + `PLAN.md` + Build-Ergebnis, Fixes, committen. `/handoff` vor Sitzungsende.

## Lesen sparsam
- Am PC zuerst die Graphify-Karte fragen (Ordner `graphify-out/`, nur im Haupt-Klon; englische Code-Namen, keine deutschen Fragen). Fehlt sie (Cloud, Worktree): weiter mit `rg`.
- Erst `grep -n`/`rg`, dann gezielt Zeilenbereiche. Nie komplett: `GAME_PROMPT.md`, `docs/*_BIBLE.md`, `docs/GDD.md`, `docs/missions/`, `docs/regionen/`, `PROGRESS.md`, `TODO.md`.
- `docs/WEISEN_KATALOG.md` nie (erzeugt); Katalog: `Kernweisen.json` nur per `grep`/Python, Alltagsweisen je Heft in `Katalog/Alltag/NN_<heft>.json` (nur das nötige Heft öffnen).
- Wo was liegt, Kernbegriffe, Befehle: `docs/PROJEKT_KARTE.md` (abschnittsweise).

## Code-Regeln
- Komponenten + Interfaces, keine Monster-Klassen. Präfix `Ewigfels`. Kommentare Deutsch, knapp. Stil knapp, keine Füllwörter.
- UE5: UObject-Zeiger immer `UPROPERTY()`/`TObjectPtr` (GC), Forward Declarations im Header + IWYU, `PrimaryActorTick.bCanEverTick = false` als Standard. Bekannte Fallen: `docs/PITFALLS.md`, Entscheidungen: `docs/DECISIONS.md`.
- Datengetrieben: JSON in `Content/Data/**`, Texte über String Tables (DE + EN). Zaubersystem eigen (kein GAS), Dialoge SUDS.
- Koop-fähig: Werte nur mit `HasAuthority()`, Server-RPCs, `DOREPLIFETIME`/OnRep, Optik per Multicast, nie „Spieler 0“.
- Binär-Assets (`*.uasset`, `*.umap`, `art/`) nie in Git.

## Prüfen
- Daten: `python Scripts/Tools/validate_data.py`, `validate_combat.py`, `validate_spells.py --write-doc`.
- C++ in der Cloud nur schreiben, gebaut wird am PC. Build-Logs: nur `error`-Zeilen. Editor offen = kein Build.
- Am PC ist das Plugin Ponytail aktiv (lokale Hooks); seine Hinweise beachten.
- Commits: ein Feature pro Commit, Deutsch. `PROGRESS.md` nach jedem Feature kurz ergänzen.
