# Drei Wälder bauen

| Wald | Ort | Stimmung | Blickfang | Bäume und Boden |
|---|---|---|---|---|
| **Magisch** | Waldweg zum Tor der Akademie (`L_Benchmark_Hof`, erste Mission M101) | Dämmerlicht, türkises Leuchten, schwebende Lichter und Laternen | Wurzelbogen mit Runensteinen, dahinter das Schloss; Wichtelhaus, Mondquelle | verdrehte Raunbäume mit Licht in den Spalten, Leuchtpilze, Glockenblumen, Mondfarn |
| **Fröhlich** | Birkenhain bei Kesselbrunn (`L_Wald_Froehlich`) | Sonne, bunte Blüten, Schmetterlinge | Schaukelbaum mit Laternen und Wimpeln, Wichtelhäuser | Birken und Buchen, Blumenwiesen, Fliegenpilze, Bach mit Holzbrücke |
| **Düster** | Dornpfad im Raunwald, Richtung Krähenhain (`L_Wald_Duester`, [RAUNWALD §3](regionen/RAUNWALD.md)) | grauer Nebel, kaum Farbe | zwei Dornbäume, die über dem Weg zusammenwachsen, darin Puppen | tote Dornbäume mit Bartflechten, kahle Fichten, Dornengestrüpp |

| Datei | Zweck |
|---|---|
| `Content/Data/World/Waelder.json` | alles zum Einstellen: Orte, Mengen, Farben, Licht, Nebel, Kameras |
| `Scripts/Python/wald_plan.py` | rechnet daraus aus, was wo steht (ohne Unreal, ohne Blender) |
| `Scripts/Blender/wald_bauteile.py` | baut die Modelle als FBX (eigene Arbeit, keine Fremdteile) |
| `Scripts/Python/build_waelder.py` | Materialien, Import, Karten |
| `Scripts/Blender/wald_vorschau.py` | Vorschaubild ohne Unreal |
| `Scripts/Tools/test_wald_plan.py` | Test: Weg frei, Orte der Mission M101 frei, alle Teile vorhanden |

## Reihenfolge am PC
Voraussetzung: Akademie-Hof fertig gebaut (`build_akademie.py`, danach `build_hof.py`), `Saved/Akademie/waldhoehe.json` vorhanden.

1. C++ bauen (kleine Änderung in `EwigfelsSky`: Nebel mit dem Tag `Stimmung` behält seine Farbe zu jeder Tageszeit)
2. `blender -b --factory-startup --python-exit-code 1 -P Scripts/Blender/wald_bauteile.py -- Saved/Waelder` (rund 1 Minute)
3. Im Editor: `py ".../build_waelder.py" material import`, Log auf `[Ewigfels Waelder]`, „fehlt“ und Material-Fehler prüfen
4. `py ".../build_waelder.py" Magisch`, dann `Froehlich`, dann `Duester`
5. Bilder: `benchmark_bilder.py` mit `EWIGFELS_BILD_MAP=<Karte>`, `EWIGFELS_BILD_KAMERAS=<Projekt>/Saved/Wald_<Name>_Kameras.json`
6. Bildrate im Waldweg vorher und nachher messen (Ziel wie bisher, zuletzt 81 Bilder/s bei 1280x720)

## Beim ersten Lauf ansehen
- Leuchten zu hell oder zu dunkel: eine Zahl, `GLUT` in `build_waelder.py`, danach nur `material`
- M101 einmal spielen: Lio läuft unter dem Wurzelbogen durch, beide Pilzbrut und die drei Laternen sind erreichbar
- Wurzelbogen: Kamera und Figur bleiben nicht an den Wurzeln hängen
- Wegweiser: Hof nach Raunwald, Kesselbrunn nach Birkenhain, jeweils zurück
- Schwebelaternen schaukeln sanft und verbiegen sich dabei nicht (Regler `Schweb` in `Waelder.json`)
- Wichtelhaus, Mondquelle und Wegweiser im Hof stehen nicht in vorhandenen Requisiten
- Zu langsam: zuerst `anzahl` der Gruppen Teppich, Wegrand, Mondgras, Wiese oder Duerrgras senken, dann `WEIT` in `build_waelder.py`

Wird der Akademie-Hof neu gebaut (`build_akademie.py hof`), danach auch `build_waelder.py Magisch` laufen lassen: Es nimmt die vorhandenen Bäume weg, die den großen Raunbäumen im Weg stehen.

Musik und Geräusche: Jeder Wald setzt einen unsichtbaren Quader mit dem Tag `Klang.Wald_<Name>`.
