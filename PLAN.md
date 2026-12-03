# PLAN: Funkenstoß-Look kräftiger machen (Runde 2)
Ziel: Der neue Funkenstoß ist auf den Bildern zu klein und schwach, der Strahl ist unsichtbar, beim Laden sieht man nichts.  ·  Nicht anfassen: alles außer den genannten Dateien/Zeilen.

## Schritte
- [x] 1. 🧠 Claude (Remote Control) – Strahl unsichtbar + weiße eckige Karten an der Hand: Ursache finden. Tests im Editor: (a) `NS_funkenstoss` einmal ohne Anhängen per SpawnNiagaraAt spawnen, (b) Material der drei Beam-Emitter testweise auf `M_EwVfx_Trail` stellen, (c) Emitter `Flimmern` und `Spruehen` einzeln ausschalten, um die weißen Karten zuzuordnen. Ursache im Code beheben (`EwigfelsFxMaterials.cpp`, `EwigfelsSpellFxNeu.cpp` oder `EwigfelsSpellVisuals.cpp`), nicht nur im Asset.
- [x] 2. `Source/EwigfelsEditor/Private/EwigfelsSpellFxNeu.cpp` – Werte in der Funktion `Funkenstoss()` ändern, genau nach Tabelle unten (jede Zeile: alter Text → neuer Text, nur die Zahlen ändern sich). – Prüfung: `git diff` zeigt genau 18 geänderte Zeilen.
- [x] 3. `Content/Data/Spells/Grundweisen.json` – bei der Weise `funkenstoss` die Zeile `"cast_time": 0.12,` ersetzen durch `"cast_time": 0.2,` (nur bei funkenstoss, Zeile 21). – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
- [x] 4. 🧠 Claude (Remote Control) – Bauen, `Ewigfels.FX.Neu funkenstoss`, Tests, `Ewigfels.Test.Weisen funkenstoss bilder`, dabei EIN Schuss auf den Boden (Brandfleck/Rauch prüfen). Ehrliche Bildbeschreibung.

## Ergebnis Schritt 1 (Stand 2026-12-03)
- Gefunden + behoben: Neu gebaute Systeme starteten im Spiel nie (IsActive = 0). `Ewigfels.FX.Neu` leert vorhandene Systeme und füllt sie neu; die alte Kompilierung blieb hängen. Jetzt `RequestCompile(true)` + Prüfung in `EwigfelsVfxBuilder.cpp`.
- Strahl: Das Material ist in Ordnung, frei quer gespawnt ist er eine klare Zickzack-Linie (Bild `_9_frei`). Im Spiel zielt er von der Hand genau auf das Fadenkreuz, also fast in Blickrichtung. Man sieht ihn von vorn, zusammengeschoben zu weißen Zacken an der Hand: das sind die „eckigen Karten“. Offen: Darstellung dafür (z. B. weniger Zacken nahe der Kamera, Kamera seitlicher).

## Tabelle Schritt 2 (alter Text → neuer Text)
| alt | neu |
|---|---|
| `TEXT("Sog"), 90.f, 1.f, 2.f, 0.14f, 0.22f, -120.f, -70.f, 0.f, S::Hdr(TEXT("User.SparkColor"), 22.f, 1.f), 16.f)` | `TEXT("Sog"), 180.f, 1.5f, 3.f, 0.14f, 0.22f, -180.f, -110.f, 0.f, S::Hdr(TEXT("User.SparkColor"), 30.f, 1.f), 28.f)` |
| `Stretch(V, Sog, 0.8f, 5.f);` | `Stretch(V, Sog, 1.2f, 9.f);` |
| `TEXT("Kern"), 5.f, S::Hdr(TEXT("User.Color"), 30.f, 1.f)` | `TEXT("Kern"), 12.f, S::Hdr(TEXT("User.Color"), 40.f, 1.f)` |
| `TEXT("Halo"), 20.f, S::Hdr(TEXT("User.GlowColor"), 4.f, 0.6f)` | `TEXT("Halo"), 50.f, S::Hdr(TEXT("User.GlowColor"), 6.f, 0.7f)` |
| `TEXT("Rune"), 14.f, S::Hdr(TEXT("User.GlowColor"), 6.f, 0.7f)` | `TEXT("Rune"), 32.f, S::Hdr(TEXT("User.GlowColor"), 10.f, 0.9f)` |
| `TEXT("Blitz"), 26.f, 0.06f, S::Hdr(TEXT("User.Color"), 30.f, 1.f)` | `TEXT("Blitz"), 70.f, 0.08f, S::Hdr(TEXT("User.Color"), 40.f, 1.f)` |
| `TEXT("Rune"), 34.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.9f)` | `TEXT("Rune"), 70.f, 0.18f, S::Hdr(TEXT("User.GlowColor"), 12.f, 1.f)` |
| `TEXT("Spruehen"), 14, 300.f, 750.f, 1.f,` | `TEXT("Spruehen"), 26, 400.f, 1000.f, 1.f,` |
| `Stretch(V, Spray, 0.7f, 7.f);` | `Stretch(V, Spray, 1.2f, 12.f);` |
| `TEXT("Saum"), 14, 16.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 14.f, 0.7f)` | `TEXT("Saum"), 14, 34.f, 0.16f, S::Hdr(TEXT("User.GlowColor"), 18.f, 0.8f)` |
| `TEXT("Kern"), 20, 3.f, 0.14f, S::Hdr(TEXT("User.Color"), 80.f, 1.f)` | `TEXT("Kern"), 20, 7.f, 0.16f, S::Hdr(TEXT("User.Color"), 90.f, 1.f)` |
| `TEXT("Aeste"), 12, 1.5f, 0.09f, S::Hdr(TEXT("User.SparkColor"), 40.f, 1.f)` | `TEXT("Aeste"), 12, 3.f, 0.1f, S::Hdr(TEXT("User.SparkColor"), 50.f, 1.f)` |
| `TEXT("Blitz"), 110.f, 0.08f, S::Hdr(TEXT("User.Color"), 25.f, 1.f)` | `TEXT("Blitz"), 240.f, 0.1f, S::Hdr(TEXT("User.Color"), 35.f, 1.f)` |
| `TEXT("Ring"), 70.f, 0.2f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.9f)` | `TEXT("Ring"), 180.f, 0.25f, S::Hdr(TEXT("User.GlowColor"), 12.f, 1.f)` |
| `TEXT("Funken"), 55, 400.f, 1300.f, 1.f,` | `TEXT("Funken"), 90, 500.f, 1600.f, 1.f,` |
| `Stretch(V, Funken, 0.9f, 10.f);` | `Stretch(V, Funken, 1.5f, 18.f);` |
| `TEXT("Glut"), 18, 8.f, S::Hdr(TEXT("User.SparkColor"), 10.f, 1.f)` | `TEXT("Glut"), 30, 20.f, S::Hdr(TEXT("User.SparkColor"), 14.f, 1.f)` |
| `TEXT("Rauch"), 6, 40.f, 90.f, 0.9f, 1.6f, 20.f, 80.f, 40.f, Soot)` | `TEXT("Rauch"), 8, 70.f, 150.f, 1.0f, 1.8f, 30.f, 110.f, 40.f, Soot)` |

## Fallen
- Nur die Zahlen in diesen 18 Zeilen ändern, sonst nichts. Zwei Zeilen heißen `TEXT("Rune")` und zwei `TEXT("Blitz")`/`TEXT("Kern")`: jeweils am alten Zahlenwert unterscheiden.
- Zahlen mit `f` am Ende lassen (z. B. `34.f`).

## Fertig, wenn
- Build grün, Tests grün, Bilder: Laden an der Hand sichtbar, Strahl als Linie sichtbar, Einschlag mit Funken/Rauch, Brandfleck am Boden.

## Runde 3 (Claude hat Code geschrieben, nur bauen + prüfen)
- [x] 5. 🧠 Claude (Remote Control) – Bauen, `Ewigfels.FX.Neu funkenstoss` (neu: NS_funkenstoss_Tracer), Tests, Bildertest mit Bodenschuss. Prüfen: Leuchtkopf mit Spur fliegt sichtbar von der Hand zum Ziel, keine weißen Zacken-Karten mehr an der Hand, Rauch sichtbar, kein Leuchtball mehr nach dem letzten Schlag. – Ergebnis 2026-12-03: Build grün, 22/22. Leuchtball weg; Leuchtkopf nur als kurzer Streifen direkt vor der Hand (Bild _4), kein Flug zum Ziel erkennbar; beim Bodenschuss noch große weiße Zacken an der Hand; statt Rauch ein heller Leuchtpuff über dem Brandfleck.

## Spiel mit einem Klick starten
- [x] 6. `Scripts/Tools/Spiel-Starten.cmd` – neue Datei anlegen, Inhalt genau so (Zeilen zwischen den ``` ):
```
@echo off
rem Startet Nocturna direkt als Spiel (ohne Editor-Fenster). Desktop-Verknuepfung "Nocturna spielen" zeigt hierher.
rem Engine-Pfad aendern: Umgebungsvariable EWIGFELS_ENGINE setzen.
setlocal
set "ENGINE=%EWIGFELS_ENGINE%"
if "%ENGINE%"=="" set "ENGINE=C:\Program Files\Epic Games\UE_5.8"
cd /d "%~dp0..\.."
start "" "%ENGINE%\Engine\Binaries\Win64\UnrealEditor.exe" "%CD%\Ewigfels.uproject" -game -windowed -ResX=1920 -ResY=1080
endlocal
```
  – Prüfung: Datei existiert, `git diff --stat` zeigt nur diese neue Datei.
- [x] 7. 🧠 Claude (Remote Control) – Prüfen, dass `-game` in der Test-Arena startet (sonst Kartenpfad als erstes Argument nach der .uproject ergänzen). Desktop-Verknüpfung „Nocturna spielen“ auf `Scripts\Tools\Spiel-Starten.cmd` anlegen (Symbol: Ewigfels-Icon oder UnrealEditor.exe), einmal starten und wieder schließen.

## Runde 4: Funkenstoß weniger grell, klarer, futuristischer (Nutzer: Blitz viel zu hell, Helligkeit wie im Genre-Vorbild)
- [x] 8. `Source/EwigfelsEditor/Private/EwigfelsSpellFxNeu.cpp` – in `Funkenstoss()` die 20 Textstellen nach Tabelle A ersetzen (jede kommt genau einmal vor; nur Zahlen ändern sich). – Prüfung: `git diff --stat` zeigt nur diese Datei, 20 geänderte Zeilen.
- [x] 9. `Source/EwigfelsEditor/Private/EwigfelsFxMaterials.cpp` – weißer Kern schwächer: `lum * core * 0.6` ersetzen durch `lum * core * 0.3` und `lum * core * 0.7` ersetzen durch `lum * core * 0.35`. – Prüfung: `git diff` zeigt genau 2 geänderte Zeilen.
- [x] 10. 🧠 Claude (Remote Control) – bauen, `Ewigfels.FX.Neu funkenstoss materialien`, Tests, Bildertest, kurz beschreiben (Helligkeit, Rune gut lesbar?).

### Tabelle A (alter Text → neuer Text)
| alt | neu |
|---|---|
| `S::Hdr(TEXT("User.SparkColor"), 30.f, 1.f), 28.f)` | `S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f), 28.f)` |
| `TEXT("Kern"), 12.f, S::Hdr(TEXT("User.Color"), 40.f, 1.f)` | `TEXT("Kern"), 10.f, S::Hdr(TEXT("User.Color"), 18.f, 1.f)` |
| `TEXT("Halo"), 50.f, S::Hdr(TEXT("User.GlowColor"), 6.f, 0.7f)` | `TEXT("Halo"), 40.f, S::Hdr(TEXT("User.GlowColor"), 3.f, 0.5f)` |
| `Light(V, Halo, 6.f);` | `Light(V, Halo, 4.f);` |
| `TEXT("Rune"), 32.f, S::Hdr(TEXT("User.GlowColor"), 10.f, 0.9f)` | `TEXT("Rune"), 40.f, S::Hdr(TEXT("User.GlowColor"), 8.f, 1.f)` |
| `TEXT("Blitz"), 70.f, 0.08f, S::Hdr(TEXT("User.Color"), 40.f, 1.f)` | `TEXT("Blitz"), 40.f, 0.06f, S::Hdr(TEXT("User.Color"), 14.f, 1.f)` |
| `Light(V, Blitz, 10.f);` | `Light(V, Blitz, 5.f);` |
| `TEXT("Rune"), 70.f, 0.18f, S::Hdr(TEXT("User.GlowColor"), 12.f, 1.f)` | `TEXT("Rune"), 80.f, 0.22f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)` |
| `S::Hdr(TEXT("User.SparkColor"), 25.f, 1.f)), TEXT("Streak"));` | `S::Hdr(TEXT("User.SparkColor"), 14.f, 1.f)), TEXT("Streak"));` |
| `TEXT("Saum"), 14, 34.f, 0.16f, S::Hdr(TEXT("User.GlowColor"), 18.f, 0.8f)` | `TEXT("Saum"), 14, 26.f, 0.16f, S::Hdr(TEXT("User.GlowColor"), 8.f, 0.6f)` |
| `TEXT("Kern"), 20, 7.f, 0.16f, S::Hdr(TEXT("User.Color"), 90.f, 1.f)` | `TEXT("Kern"), 20, 5.f, 0.16f, S::Hdr(TEXT("User.Color"), 30.f, 1.f)` |
| `TEXT("Aeste"), 12, 3.f, 0.1f, S::Hdr(TEXT("User.SparkColor"), 50.f, 1.f)` | `TEXT("Aeste"), 12, 2.f, 0.1f, S::Hdr(TEXT("User.SparkColor"), 20.f, 1.f)` |
| `TEXT("Kopf"), 30.f, S::Hdr(TEXT("User.Color"), 40.f, 1.f)` | `TEXT("Kopf"), 20.f, S::Hdr(TEXT("User.Color"), 16.f, 1.f)` |
| `TEXT("Spur"), 900.f, 14.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 20.f, 0.9f)` | `TEXT("Spur"), 900.f, 12.f, 0.14f, S::Hdr(TEXT("User.GlowColor"), 9.f, 0.8f)` |
| `TEXT("Spurkern"), 900.f, 4.f, 0.1f, S::Hdr(TEXT("User.Color"), 60.f, 1.f)` | `TEXT("Spurkern"), 900.f, 3.f, 0.1f, S::Hdr(TEXT("User.Color"), 24.f, 1.f)` |
| `TEXT("Blitz"), 240.f, 0.1f, S::Hdr(TEXT("User.Color"), 35.f, 1.f)` | `TEXT("Blitz"), 120.f, 0.08f, S::Hdr(TEXT("User.Color"), 12.f, 1.f)` |
| `Light(V, Blitz, 6.f);` | `Light(V, Blitz, 4.f);` |
| `TEXT("Ring"), 180.f, 0.25f, S::Hdr(TEXT("User.GlowColor"), 12.f, 1.f)` | `TEXT("Ring"), 200.f, 0.35f, S::Hdr(TEXT("User.GlowColor"), 9.f, 1.f)` |
| `S::Hdr(TEXT("User.SparkColor"), 30.f, 1.f)), TEXT("Streak"));` | `S::Hdr(TEXT("User.SparkColor"), 16.f, 1.f)), TEXT("Streak"));` |
| `TEXT("Glut"), 30, 20.f, S::Hdr(TEXT("User.SparkColor"), 14.f, 1.f)` | `TEXT("Glut"), 30, 20.f, S::Hdr(TEXT("User.SparkColor"), 8.f, 1.f)` |
