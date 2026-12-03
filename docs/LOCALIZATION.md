# Lokalisierung: Deutsch + Englisch

Ziel: das ganze Spiel (UI, Dialoge, Quests, Siegel, Gegner, Läden) auf Deutsch **und** Englisch, umschaltbar im Spiel.
Ausgangssprache ist Deutsch. Zauberworte (Scintivox, Fulminor …) sind in beiden Sprachen gleich.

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
| `Scripts\Tools\Lokalisierung.cmd sammeln` | (PC, Editor zu) Texte aus C++ und SUDS sammeln, `.po` exportieren |
| `Scripts\Tools\Lokalisierung.cmd uebernehmen` | (PC, Editor zu) übersetzte `.po` importieren, `Game.locres` bauen |

Optionen von `translate`: `--files "Content/Data/Spells/Katalog/*"` (nur bestimmte Dateien), `--limit 30` (Probelauf).
Konfiguration der Pipeline: `Config/Localization/Game_{Gather,Export,Import,Compile}.ini`. Im Repo liegen `.po`, `.manifest`, `.archive`; `.locres` wird gebaut.

## 4. Stand (03.12.2026)

- Quests Akt 1–3, Aussehen/Läden, Gegner: komplett zweisprachig.
- Siegel-Katalog: ~500 Texte (meist Beschreibungen) ohne Englisch, 54 Lehrer-Einträge nur Deutsch.
- Dialoge (201 `.sud`) und C++-Oberfläche: noch nicht gesammelt, noch keine `Game.po`.
- Sprachwahl im Menü: fehlt noch (Spiegel/Charakter-Editor wird gerade in PR #19 umgebaut, danach).

## 5. Reihenfolge (Konflikte mit dem Runen-Umbau vermeiden)

Der Runen-Umbau (Musik → Runen, `WOERTERBUCH.md`) ändert sehr viele deutsche Texte. Übersetzt wird **erst danach**, sonst doppelte Arbeit.

1. ✅ Gerüst: Sprachschalter, Polyglot-JSON, Pipeline-Konfiguration, Prüf-/Übersetzungswerkzeug, Glossar (dieser PR).
2. PC (einmalig, wenn frei): bauen, Test `Ewigfels.Language`, `Lokalisierung.cmd sammeln` als Probe (prüft die `.ini`).
3. Runen-Umbau fertig.
4. **SUDS-Schlüssel festnageln:** im Editor alle Dialog-Skripte markieren → Rechtsklick → *Write Back String Keys*. Danach trägt jede Zeile ein `@xxxx@` am Ende; Texte bleiben beim späteren Ändern ihrer Übersetzung zugeordnet. Vorher nicht übersetzen!
5. Lokale KI: `translate --scope json` (Siegel, Lehrer), dann `Lokalisierung.cmd sammeln` → `translate --scope po` → `Lokalisierung.cmd uebernehmen`.
6. Claude prüft: `check --strict` grün + Stichprobe (je Datei 5 Texte, alle Zaubernamen, alle Questtitel).
7. Sprachwahl ins Menü: Start-Bildschirm + Optionen, Knopf „Deutsch | English“ ruft `EwigfelsLanguage::Set`.
8. Danach: `check --strict` in die Datenprüfung (`validate_data.py`), damit keine neuen Lücken entstehen.

**Namen (Entscheidung 03.12.2026):** Orte mit Bedeutung werden englisch (Graumoor → Greymoor, Kesselbrunn → Kettlewell), Eigennamen-Teile (Ilse, Kael, Tiedmar) und alle Personennamen bleiben. Liste: `glossar_en.json`.
Später: englische Stimmen (Piper hat kommerziell nutzbare englische Stimmen), Untertitel kommen aus denselben Texten.
