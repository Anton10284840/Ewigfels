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

## Alle übrigen Weisen im neuen Look (Nutzer 03.12.: „Bearbeite jetzt die anderen Zaubersprüche auch so“)
Baukasten in `EwigfelsSpellFxNeu.cpp` (FLook/KitBuild) ist fertig (🧠). Die lokale KI trägt nur noch Zeilen und Daten ein.

- [x] 11. `Source/EwigfelsEditor/Private/EwigfelsSpellFxNeu.cpp` – im Array `const FLook Looks[] = {` die eine vorhandene Zeile `{ TEXT("glutweise"), EKind::Projectile, 0, 100.f },` durch genau diese 31 Zeilen ersetzen (das Komma hinter jeder Zeile, auch der letzten, ist richtig):
```
		{ TEXT("glockenschild"), EKind::Shield, 3, 100.f },
		{ TEXT("reinklang_konter"), EKind::Projectile, 3, 100.f },
		{ TEXT("hammerton"), EKind::Cone, 1, 650.f },
		{ TEXT("glutweise"), EKind::Projectile, 0, 100.f },
		{ TEXT("frostweise"), EKind::Projectile, 2, 100.f },
		{ TEXT("paukenschlag"), EKind::Area, 1, 520.f },
		{ TEXT("haltelied"), EKind::Projectile, 2, 100.f },
		{ TEXT("ziehklang"), EKind::Beam, 1, 100.f },
		{ TEXT("sturmweise"), EKind::Beam, 0, 100.f },
		{ TEXT("splitterchor"), EKind::Cone, 0, 900.f },
		{ TEXT("bassbrecher"), EKind::Area, 1, 480.f },
		{ TEXT("wirbelschlag"), EKind::Area, 1, 420.f },
		{ TEXT("wiegenlied"), EKind::Cone, 2, 1100.f },
		{ TEXT("atemwende"), EKind::Self, 3, 100.f },
		{ TEXT("windstoss"), EKind::Cone, 1, 1200.f },
		{ TEXT("flutweise"), EKind::Cone, 1, 1000.f },
		{ TEXT("hagelchor"), EKind::Projectile, 0, 100.f },
		{ TEXT("donnerkeil"), EKind::Projectile, 0, 100.f },
		{ TEXT("wirbelflut"), EKind::Area, 1, 800.f },
		{ TEXT("felsfaust"), EKind::Projectile, 0, 100.f },
		{ TEXT("glutpeitsche"), EKind::Beam, 0, 100.f },
		{ TEXT("prellschlag"), EKind::Projectile, 1, 100.f },
		{ TEXT("pfeilnote"), EKind::Projectile, 0, 100.f },
		{ TEXT("trommelfeuer"), EKind::Projectile, 0, 100.f },
		{ TEXT("stosskadenz"), EKind::Cone, 1, 260.f },
		{ TEXT("spiegelklang"), EKind::Self, 3, 100.f },
		{ TEXT("gegenklang"), EKind::Projectile, 2, 100.f },
		{ TEXT("stillpunkt"), EKind::Area, 2, 400.f },
		{ TEXT("reifpfad"), EKind::Self, 2, 100.f },
		{ TEXT("funkenregen"), EKind::Ground, 0, 350.f },
		{ TEXT("erdweise"), EKind::Ground, 1, 180.f },
```
  – Prüfung: `git diff --stat` nur diese Datei; im Array stehen 31 Zeilen.

- [x] 12. `Content/Data/Spells/Grundweisen.json` – bei jeder der 5 Weisen unten das komplette `"vfx": { … }`-Objekt (vom `"vfx": {` bis zur zugehörigen `}`) durch das hier angegebene ersetzen. Gibt es kein `vfx`-Objekt, dieses direkt vor `"anim"` einfügen. Nichts anderes ändern. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
  - **glockenschild** (Schutz):
```json
"vfx": {
    "color": "#D6EDFF",
    "glow_color": "#146BFF",
    "spark_color": "#73B8FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_glockenschild.NS_glockenschild",
    "impact_niagara": "/Game/VFX/Neu/NS_glockenschild_Impact.NS_glockenschild_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_glockenschild_Charge.NS_glockenschild_Charge"
  }
```
  - **reinklang_konter** (Schutz):
```json
"vfx": {
    "color": "#D6EDFF",
    "glow_color": "#146BFF",
    "spark_color": "#73B8FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_reinklang_konter.NS_reinklang_konter",
    "impact_niagara": "/Game/VFX/Neu/NS_reinklang_konter_Impact.NS_reinklang_konter_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_reinklang_konter_Charge.NS_reinklang_konter_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_reinklang_konter_Release.NS_reinklang_konter_Release"
  }
```
  - **hammerton** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_hammerton.NS_hammerton",
    "impact_niagara": "/Game/VFX/Neu/NS_hammerton_Impact.NS_hammerton_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_hammerton_Charge.NS_hammerton_Charge"
  }
```
  - **glutweise** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_glutweise.NS_glutweise",
    "impact_niagara": "/Game/VFX/Neu/NS_glutweise_Impact.NS_glutweise_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_glutweise_Charge.NS_glutweise_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_glutweise_Release.NS_glutweise_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **frostweise** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_frostweise.NS_frostweise",
    "impact_niagara": "/Game/VFX/Neu/NS_frostweise_Impact.NS_frostweise_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_frostweise_Charge.NS_frostweise_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_frostweise_Release.NS_frostweise_Release"
  }
```
- [x] 13. `Content/Data/Spells/Kampfweisen.json` – bei jeder der 4 Weisen unten das komplette `"vfx": { … }`-Objekt (vom `"vfx": {` bis zur zugehörigen `}`) durch das hier angegebene ersetzen. Gibt es kein `vfx`-Objekt, dieses direkt vor `"anim"` einfügen. Nichts anderes ändern. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
  - **paukenschlag** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_paukenschlag.NS_paukenschlag",
    "impact_niagara": "/Game/VFX/Neu/NS_paukenschlag_Impact.NS_paukenschlag_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_paukenschlag_Charge.NS_paukenschlag_Charge"
  }
```
  - **haltelied** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_haltelied.NS_haltelied",
    "impact_niagara": "/Game/VFX/Neu/NS_haltelied_Impact.NS_haltelied_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_haltelied_Charge.NS_haltelied_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_haltelied_Release.NS_haltelied_Release"
  }
```
  - **ziehklang** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "duration": 0.25,
    "beam_style": "tether",
    "niagara": "/Game/VFX/Neu/NS_ziehklang.NS_ziehklang",
    "impact_niagara": "/Game/VFX/Neu/NS_ziehklang_Impact.NS_ziehklang_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_ziehklang_Charge.NS_ziehklang_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_ziehklang_Release.NS_ziehklang_Release",
    "tracer_niagara": "/Game/VFX/Neu/NS_ziehklang_Tracer.NS_ziehklang_Tracer"
  }
```
  - **sturmweise** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "duration": 0.25,
    "niagara": "/Game/VFX/Neu/NS_sturmweise.NS_sturmweise",
    "impact_niagara": "/Game/VFX/Neu/NS_sturmweise_Impact.NS_sturmweise_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_sturmweise_Charge.NS_sturmweise_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_sturmweise_Release.NS_sturmweise_Release",
    "tracer_niagara": "/Game/VFX/Neu/NS_sturmweise_Tracer.NS_sturmweise_Tracer",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
- [x] 14. `Content/Data/Spells/Kampfweisen2.json` – bei jeder der 12 Weisen unten das komplette `"vfx": { … }`-Objekt (vom `"vfx": {` bis zur zugehörigen `}`) durch das hier angegebene ersetzen. Gibt es kein `vfx`-Objekt, dieses direkt vor `"anim"` einfügen. Nichts anderes ändern. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
  - **splitterchor** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_splitterchor.NS_splitterchor",
    "impact_niagara": "/Game/VFX/Neu/NS_splitterchor_Impact.NS_splitterchor_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_splitterchor_Charge.NS_splitterchor_Charge"
  }
```
  - **bassbrecher** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_bassbrecher.NS_bassbrecher",
    "impact_niagara": "/Game/VFX/Neu/NS_bassbrecher_Impact.NS_bassbrecher_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_bassbrecher_Charge.NS_bassbrecher_Charge"
  }
```
  - **wirbelschlag** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_wirbelschlag.NS_wirbelschlag",
    "impact_niagara": "/Game/VFX/Neu/NS_wirbelschlag_Impact.NS_wirbelschlag_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_wirbelschlag_Charge.NS_wirbelschlag_Charge"
  }
```
  - **wiegenlied** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_wiegenlied.NS_wiegenlied",
    "impact_niagara": "/Game/VFX/Neu/NS_wiegenlied_Impact.NS_wiegenlied_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_wiegenlied_Charge.NS_wiegenlied_Charge"
  }
```
  - **atemwende** (Schutz):
```json
"vfx": {
    "color": "#D6EDFF",
    "glow_color": "#146BFF",
    "spark_color": "#73B8FF",
    "scale": 1.0,
    "duration": 1.5,
    "niagara": "/Game/VFX/Neu/NS_atemwende.NS_atemwende",
    "impact_niagara": "/Game/VFX/Neu/NS_atemwende_Impact.NS_atemwende_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_atemwende_Charge.NS_atemwende_Charge"
  }
```
  - **windstoss** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_windstoss.NS_windstoss",
    "impact_niagara": "/Game/VFX/Neu/NS_windstoss_Impact.NS_windstoss_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_windstoss_Charge.NS_windstoss_Charge"
  }
```
  - **flutweise** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_flutweise.NS_flutweise",
    "impact_niagara": "/Game/VFX/Neu/NS_flutweise_Impact.NS_flutweise_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_flutweise_Charge.NS_flutweise_Charge"
  }
```
  - **hagelchor** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_hagelchor.NS_hagelchor",
    "impact_niagara": "/Game/VFX/Neu/NS_hagelchor_Impact.NS_hagelchor_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_hagelchor_Charge.NS_hagelchor_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_hagelchor_Release.NS_hagelchor_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **donnerkeil** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_donnerkeil.NS_donnerkeil",
    "impact_niagara": "/Game/VFX/Neu/NS_donnerkeil_Impact.NS_donnerkeil_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_donnerkeil_Charge.NS_donnerkeil_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_donnerkeil_Release.NS_donnerkeil_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **wirbelflut** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_wirbelflut.NS_wirbelflut",
    "impact_niagara": "/Game/VFX/Neu/NS_wirbelflut_Impact.NS_wirbelflut_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_wirbelflut_Charge.NS_wirbelflut_Charge"
  }
```
  - **felsfaust** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_felsfaust.NS_felsfaust",
    "impact_niagara": "/Game/VFX/Neu/NS_felsfaust_Impact.NS_felsfaust_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_felsfaust_Charge.NS_felsfaust_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_felsfaust_Release.NS_felsfaust_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **glutpeitsche** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "duration": 0.25,
    "beam_style": "tether",
    "niagara": "/Game/VFX/Neu/NS_glutpeitsche.NS_glutpeitsche",
    "impact_niagara": "/Game/VFX/Neu/NS_glutpeitsche_Impact.NS_glutpeitsche_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_glutpeitsche_Charge.NS_glutpeitsche_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_glutpeitsche_Release.NS_glutpeitsche_Release",
    "tracer_niagara": "/Game/VFX/Neu/NS_glutpeitsche_Tracer.NS_glutpeitsche_Tracer",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
- [x] 15. `Content/Data/Spells/Kampfweisen3.json` – bei jeder der 10 Weisen unten das komplette `"vfx": { … }`-Objekt (vom `"vfx": {` bis zur zugehörigen `}`) durch das hier angegebene ersetzen. Gibt es kein `vfx`-Objekt, dieses direkt vor `"anim"` einfügen. Nichts anderes ändern. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
  - **prellschlag** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_prellschlag.NS_prellschlag",
    "impact_niagara": "/Game/VFX/Neu/NS_prellschlag_Impact.NS_prellschlag_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_prellschlag_Charge.NS_prellschlag_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_prellschlag_Release.NS_prellschlag_Release"
  }
```
  - **pfeilnote** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_pfeilnote.NS_pfeilnote",
    "impact_niagara": "/Game/VFX/Neu/NS_pfeilnote_Impact.NS_pfeilnote_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_pfeilnote_Charge.NS_pfeilnote_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_pfeilnote_Release.NS_pfeilnote_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **trommelfeuer** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 0.7,
    "niagara": "/Game/VFX/Neu/NS_trommelfeuer.NS_trommelfeuer",
    "impact_niagara": "/Game/VFX/Neu/NS_trommelfeuer_Impact.NS_trommelfeuer_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_trommelfeuer_Charge.NS_trommelfeuer_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_trommelfeuer_Release.NS_trommelfeuer_Release",
    "decal": "/Game/VFX/Neu/Materials/M_EwFx_Scorch.M_EwFx_Scorch",
    "decal_size": 45
  }
```
  - **stosskadenz** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_stosskadenz.NS_stosskadenz",
    "impact_niagara": "/Game/VFX/Neu/NS_stosskadenz_Impact.NS_stosskadenz_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_stosskadenz_Charge.NS_stosskadenz_Charge"
  }
```
  - **spiegelklang** (Schutz):
```json
"vfx": {
    "color": "#D6EDFF",
    "glow_color": "#146BFF",
    "spark_color": "#73B8FF",
    "scale": 1.0,
    "duration": 2.0,
    "niagara": "/Game/VFX/Neu/NS_spiegelklang.NS_spiegelklang",
    "impact_niagara": "/Game/VFX/Neu/NS_spiegelklang_Impact.NS_spiegelklang_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_spiegelklang_Charge.NS_spiegelklang_Charge"
  }
```
  - **gegenklang** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "niagara": "/Game/VFX/Neu/NS_gegenklang.NS_gegenklang",
    "impact_niagara": "/Game/VFX/Neu/NS_gegenklang_Impact.NS_gegenklang_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_gegenklang_Charge.NS_gegenklang_Charge",
    "release_niagara": "/Game/VFX/Neu/NS_gegenklang_Release.NS_gegenklang_Release"
  }
```
  - **stillpunkt** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "duration": 3.0,
    "niagara": "/Game/VFX/Neu/NS_stillpunkt.NS_stillpunkt",
    "impact_niagara": "/Game/VFX/Neu/NS_stillpunkt_Impact.NS_stillpunkt_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_stillpunkt_Charge.NS_stillpunkt_Charge"
  }
```
  - **reifpfad** (Kontrolle):
```json
"vfx": {
    "color": "#FFF5C7",
    "glow_color": "#FFB80F",
    "spark_color": "#FFE066",
    "scale": 1.0,
    "duration": 3.0,
    "niagara": "/Game/VFX/Neu/NS_reifpfad.NS_reifpfad",
    "impact_niagara": "/Game/VFX/Neu/NS_reifpfad_Impact.NS_reifpfad_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_reifpfad_Charge.NS_reifpfad_Charge"
  }
```
  - **funkenregen** (Schaden):
```json
"vfx": {
    "color": "#FFD19A",
    "glow_color": "#FF4209",
    "spark_color": "#FF8C26",
    "scale": 1.0,
    "duration": 2.6,
    "niagara": "/Game/VFX/Neu/NS_funkenregen.NS_funkenregen",
    "impact_niagara": "/Game/VFX/Neu/NS_funkenregen_Impact.NS_funkenregen_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_funkenregen_Charge.NS_funkenregen_Charge"
  }
```
  - **erdweise** (Kraft):
```json
"vfx": {
    "color": "#EBD6FF",
    "glow_color": "#731AFF",
    "spark_color": "#BF80FF",
    "scale": 1.0,
    "duration": 1.0,
    "niagara": "/Game/VFX/Neu/NS_erdweise.NS_erdweise",
    "impact_niagara": "/Game/VFX/Neu/NS_erdweise_Impact.NS_erdweise_Impact",
    "charge_niagara": "/Game/VFX/Neu/NS_erdweise_Charge.NS_erdweise_Charge"
  }
```
- [x] 16. 🧠 Claude (Remote Control) – bauen, `Ewigfels.FX.Neu` (ohne id = alle), Tests, Bildertest für 4 Stichproben (glutweise, hammerton, paukenschlag, atemwende), kurz beschreiben.

### Fallen
- Pfade exakt kopieren, Zahlen ohne Anführungszeichen, JSON gültig halten (Komma nach dem vfx-Objekt, wenn danach noch ein Feld kommt).
- `beam_style` nur dort, wo er in der Vorgabe steht.
