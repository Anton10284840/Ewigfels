# Nocturna (Repo/Präfix `Ewigfels`) – UE 5.8, C++
Open-World-Zauberer-RPG, eigenständig (keine fremden Marken). Budget 0 €, nur Gratis-/CC0-/kommerziell nutzbare Lizenzen, alles Externe in `CREDITS.md`.
Antworten auf Deutsch, kurz, einfach (Nutzer ist Laie). Keine PowerShell-Befehle an den Nutzer: Bauen/Testen läuft per Remote Control.

## Arbeitsablauf (Plan-First, Token sparen)
1. Claude (Abo) plant: `/plan <Aufgabe>` schreibt `PLAN.md` mit kleinen, abhakbaren Schritten (Datei + was + Prüfung).
2. Lokales Modell (Ollama: `Scripts/Tools/Lokal-Plan-Abarbeiten.cmd` ohne Fenster, per Remote Control; oder `Claude-Lokal.cmd`) arbeitet `PLAN.md` Schritt für Schritt ab, hakt `[x]` ab. Nur Dateien aus dem Plan, `🧠 Claude`-Schritte überspringen.
3. Claude prüft: `/review` liest nur `git diff` + `PLAN.md`, nicht das ganze Repo.

## Lesen sparsam
- Erst `grep -n`/`rg`, dann gezielt Zeilenbereiche lesen. Große Dateien nie komplett: `GAME_PROMPT.md`, `docs/*_BIBLE.md`, `docs/GDD.md`, `docs/missions/`, `docs/regionen/`, `PROGRESS.md`, `TODO.md`.
- Nie lesen/ändern: `docs/WEISEN_KATALOG.md` (erzeugt), `Content/Data/Spells/Katalog/*.json` nur per `grep`/Python-Abfrage.
- Wo was liegt + Kernbegriffe + Befehle: `docs/PROJEKT_KARTE.md` (bei Bedarf abschnittsweise).

## Code-Regeln
- Komponenten + Interfaces, keine Monster-Klassen. Präfix `Ewigfels`. Kommentare Deutsch, knapp.
- Datengetrieben: JSON in `Content/Data/**`, Texte über String Tables (DE + EN). Zaubersystem eigen (kein GAS), Dialoge SUDS.
- Koop-fähig: Werte nur mit `HasAuthority()` ändern, Server-RPCs, `DOREPLIFETIME`/OnRep, Optik per Multicast, nie „Spieler 0“.
- Binär-Assets (`*.uasset`, `*.umap`, `art/`) nie in Git.

## Prüfen
- Daten: `python Scripts/Tools/validate_data.py`, `validate_combat.py`, `validate_spells.py --write-doc` (laufen auch in der Cloud).
- C++ in der Cloud nur schreiben, nicht bauen. Build-Logs: nur `error`-Zeilen auswerten.
- Commits: ein Feature pro Commit, Nachricht Deutsch. `PROGRESS.md` nach jedem Feature kurz ergänzen.
