# Lokalisierung: Deutsch + Englisch

Ziel: das ganze Spiel (UI, Dialoge, Quests, Siegel, Gegner, Läden) auf Deutsch **und** Englisch, umschaltbar im Spiel.
Ausgangssprache ist Deutsch. Zauberworte (Scintilux, Fulminor …) sind in beiden Sprachen gleich.

## 1. Eine Sprache für alles

`EwigfelsLanguage` (`Source/Ewigfels/Public/EwigfelsLanguage.h`) ist der einzige Schalter. Er setzt die UE-Kultur, und die gilt für alle drei Textquellen:

| Quelle | Wo | Wie übersetzt |
|---|---|---|
| C++-Oberfläche (HUD, Zauberbuch, Spiegel) | `LOCTEXT` im Code | Localization-Pipeline → `Content/Localization/Game/en/Game.po` |
| Dialoge | `Content/Data/Dialogues/**/*.sud` (SUDS) | SUDS legt je Skript eine String Table an → gleiche Pipeline, gleiche `Game.po` |
| Daten (Quests, Siegel, Gegner, Läden, Aussehen) | `Content/Data/**/*.json` | direkt im JSON: `{"de": "…", "en": "…"}` |

- JSON-Texte werden beim Laden zu **Polyglot-Texten** (`EwigfelsLanguage::TextFromJson`). Sie schalten beim Sprachwechsel sofort um, ohne Neuladen.
- Umschalten: Konsole `Ewigfels.Language en` / `de`, Startparameter `-EwigfelsLanguage=en`. Die Wahl wird in den Benutzereinstellungen gespeichert.
- Erster Start: Systemsprache Deutsch → Deutsch, Englisch → Englisch, jede andere Sprache → Englisch.
- Im Editor (PIE) schaltet der Befehl nur die Spieltexte um (Vorschau-Spielsprache), die Editor-Oberfläche bleibt.
- Fehlt ein englischer Text, erscheint der deutsche (nie ein leeres Feld).

## 2. Regeln für neue Texte

1. Jeder Spielertext in JSON ist `{"de": "…", "en": "…"}`. Ein einfacher String nur für Dinge, die nie angezeigt werden.
2. `incantation` bleibt ein einfacher String (gleich in beiden Sprachen). Steht ein Zauberwort im deutschen Satz, muss es auch im englischen stehen.
3. Platzhalter `{Name}`, `<tags>`, `\n` bleiben unverändert.
4. C++: jeder sichtbare Text über `LOCTEXT`/`NSLOCTEXT`, nie `FText::FromString(TEXT("…"))`. Log-/Entwicklermeldungen bleiben Deutsch ohne Übersetzung.
5. Feste Begriffe: `Scripts/Tools/glossar_en.json` (Runen-Thema). Neue Kernbegriffe dort eintragen.

## 3. Werkzeuge

| Werkzeug | Zweck |
|---|---|
| `python Scripts/Tools/lokalisierung.py check` | Lücken zählen (JSON + `Game.po`), Regeln prüfen. `--strict` = Fehlercode bei Lücken |
| `python Scripts/Tools/lokalisierung.py translate --scope json` | lokale KI (Ollama, `qwen3.5:9b`) füllt fehlende `en` in Paketen à 15. Prüft Zauberworte/Platzhalter, 1 Wiederholung, sonst bleibt die Lücke |
| `python Scripts/Tools/lokalisierung.py translate --scope po` | dasselbe für Dialoge/UI in `en/Game.po` |
| `python Scripts/Tools/lokalisierung.py po-fill` | fertige Dialog-/UI-Übersetzungen (`Dialoge_en`, `Ui_en.json`) in `en/Game.po` eintragen |
| `Scripts\Tools\Lokalisierung.cmd sammeln` | (PC, Editor zu) Texte aus C++ und SUDS sammeln, `.po` exportieren |
| `Scripts\Tools\Lokalisierung.cmd uebernehmen` | (PC, Editor zu) übersetzte `.po` importieren, `Game.locres` bauen |

Optionen von `translate`: `--files "Content/Data/Spells/Katalog/*"` (nur bestimmte Dateien), `--limit 30` (Probelauf).
Konfiguration der Pipeline: `Config/Localization/Game_{Gather,Export,Import,Compile}.ini`. Im Repo liegen `.po`, `.manifest`, `.archive`; `.locres` wird gebaut.

## 4. Stand (22.12.2026)

- **Alle JSON-Texte zweisprachig:** 2702 Texte (Quests, Siegel-Katalog, Lehrer, Gegner, Läden, Aussehen). Alte englische Texte mit Musik-Wörtern und deutschen Ortsnamen wurden dabei aufs Runen-Thema umgestellt.
- **Dialoge übersetzt:** alle 201 `.sud` (2827 Zeilen) in `Content/Localization/Dialoge_en/<Ordner>/<Skript>.json` (je Zeile `de` + `en`). Die `.sud` selbst bleiben deutsch.
- **C++-Oberfläche übersetzt:** 183 `LOCTEXT`-Texte in `Content/Localization/Ui_en.json`.
- Namen über alle Texte angeglichen; feste Liste in `glossar_en.json` (~780 Begriffe: Siegel, Gegner, Orte, Feste, Häuser).
- Übersetzt in der Cloud (Claude) statt lokaler KI – Nutzerwunsch 22.12. (Tempo).
- Offen: Sprachwahl im Menü; Dialog-/UI-Texte ins Spiel bringen (Schritte unten, am PC).

## 5. Ablauf

1. ✅ Gerüst (PR #37), ✅ Runen-Umbau, ✅ Übersetzung JSON/Dialoge/UI.
2. **PC, Editor zu:** `Lokalisierung.cmd sammeln` → `python Scripts/Tools/lokalisierung.py po-fill` (trägt Dialoge_en + Ui_en in `en/Game.po` ein, Zuordnung über den deutschen Text) → `Lokalisierung.cmd uebernehmen` → `.po/.archive/.manifest` committen.
3. Empfohlen vor Veröffentlichung: im Editor alle Dialog-Skripte → Rechtsklick → *Write Back String Keys* (feste `@xxxx@`-Schlüssel). Für `po-fill` nicht nötig, schützt aber Übersetzungen beim Umsortieren von Zeilen.
4. Neue/geänderte deutsche Texte: `lokalisierung.py check` zeigt sie (JSON ohne `en`, Dialogzeilen ohne Eintrag in Dialoge_en). Dann ergänzen (Claude oder `translate`).
5. Sprachwahl ins Menü: Start-Bildschirm + Optionen, Knopf „Deutsch | English“ ruft `EwigfelsLanguage::Set`.
6. Danach: `check --strict` in die Datenprüfung (`validate_data.py`), damit keine neuen Lücken entstehen.

**Deutsche Reste:** Einige deutsche Texte enthalten noch Musik-Wörter (z. B. „Notenmappe“, „Dirigentenwache“, Glocken-/Gesangs-Bilder in Dialogen, C++: „Reinklang“, „Glockenschild“, „Hammerton“). Englisch ist dort schon aufs Runen-Thema umgestellt; die deutschen Stellen gehören in den Runen-Umbau.

**Namen (Entscheidung 03.12.2026):** Orte mit Bedeutung werden englisch (Graumoor → Greymoor, Kesselbrunn → Kettlewell), Eigennamen-Teile (Ilse, Kael, Tiedmar) und alle Personennamen bleiben. Liste: `glossar_en.json`.
Später: englische Stimmen (Piper hat kommerziell nutzbare englische Stimmen), Untertitel kommen aus denselben Texten.
