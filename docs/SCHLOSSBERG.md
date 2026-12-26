# Schlossberg einbauen

Das Hochschloss steht auf einem durchgehenden Berg vom See (-40 m) bis zum Gipfel (119 m). Der Himmelsturm reicht bis rund 340 m über den Hof (vorher war bei etwa 140 m Schluss). In Unreal eingebaut und geprüft am 25.12.2026. Der See steht jetzt fest in der Karte (`gebaeude.see`, Material `M_Akad_See`). Bilder von festen Standorten: `Ewigfels.Test.Bilder`.

| Datei | Zweck |
|---|---|
| `Scripts/Blender/bergschloss_bauteile.py` | Berg, Uferweg, Wasserfälle, Himmelsturm, Krummturm, Kuppelturm, Viadukt, Runenring, Tannen; schreibt auch `berg_plaetze.json` |
| `Scripts/Blender/hochschloss_bauteile.py` | bisherige Teile (`Fels` entfällt, `Waldfels` neu) |
| `Scripts/Blender/schloss_schmuck.py` | Ausbau vom 26.12.: Bastionen, Freitreppen, Fachwerk-Erker, Efeu, Banner, Wimpel, Laternenspirale, Vögel, Findlinge, Bergkette |
| `Content/Data/World/Benchmark_Hof.json` → `gebaeude.schloss` | was wo steht (hier ändern). `dran` hängt Efeu, Banner und Wimpel an ein Teil, sie wandern mit: `[Teil, x, y, z, yaw]` im Maß und in der Drehung des Trägers |
| `Scripts/Python/build_akademie.py` | neue Materialien `Fels`, `Wasserfall`, `Nadel`, `RuneFern`; setzt alles in die Karte |
| `Scripts/Blender/schloss_vorschau.py` | Vorschaubilder ohne Unreal |
| `Scripts/Tools/test_schlossberg.py` | Test: kein Turm schwebt, Hof, Waldrand und Bootsfahrt bleiben frei |

## Reihenfolge am PC
1. `blender -b --factory-startup -P Scripts/Blender/hochschloss_bauteile.py -- Saved/Akademie Waldfels`
2. `blender -b --factory-startup -P Scripts/Blender/bergschloss_bauteile.py -- Saved/Akademie` (rund 30 s)
3. Im Editor: `py ".../build_akademie.py" material import schloss`. Log auf `[Ewigfels Akademie]` prüfen („fehlt“, Material-Fehler, vor allem `M_Akad_Stein` und `M_Akad_Wasserfall`). `import` liest den ganzen Ordner neu ein. Das alte `SM_Akad_Fels` danach löschen.
4. C++ ist unverändert, kein Build nötig.

## Prüfen
- **Vom Boot** (M101, Stufe `s3_laterne`): keine Lücke zwischen Berg und Wasser, kein Baukörper schwebt. Die Hilfsklötze und Zylinder unter dem Hof sind aus `M101.json` entfernt, der See ist größer (3 km).
- **Hof, Tor und Waldweg:** begehbar wie vorher, Gegner finden ihren Weg (Kulisse ist vom Wegnetz ausgenommen).
- **Startbildschirm:** Bildausschnitt prüfen, das Schloss ist viel höher.
- **Bildrate** (Ziel: See rund 140, Kampf im Hof 105). Falls sie fällt, zuerst Schatten der 650 Tannen abschalten, dann ihre Zahl in `plaetze()` senken.
- **Licht:** Abendsonne kommt von vorn. Morgens (etwa 7 bis 9 Uhr) steht sie hinter dem Berg, der Hof liegt dann im Schatten.
- **Nacht und Regen:** Runenring darf nicht überstrahlen (`RuneFern`, Wert `Glow`).

## Ausbau 26.12.2026 (in Unreal eingebaut am 26.12.)
Der Akademie-Hof ist innen unverändert; außen schließen `Giebel` und `Rueckwand` die offenen Enden und kahlen Rückseiten der Flügel. Einbau:
1. `blender -b --factory-startup -P Scripts/Blender/hochschloss_bauteile.py -- Saved/Akademie Waldfels,Rundturm,Schlankturm,Halle,Terrasse,Bruecke`
2. `blender -b --factory-startup -P Scripts/Blender/bergschloss_bauteile.py -- Saved/Akademie`
3. `blender -b --factory-startup -P Scripts/Blender/schloss_schmuck.py -- Saved/Akademie`
4. `SM_Akad_Baum_Bluete` und `SM_Akad_Gras_Busch` kommen aus `hof_bauteile.py` und müssen mit ihren Materialien (`Kirsche`, `Rinde`, `Busch`) schon da sein.
5. Im Editor: `build_akademie.py` mit `material import schloss`. Neue Materialien: `Fernberg`, `Vogel`, `LichtWarm`, `Banner`.

Prüfen: Schnee und Dunst auf der Bergkette (`Schnee` in cm; steht sie zu blass, den Nebel für sie abschwächen), Vögel kreisen, Banner und Efeu sitzen an der Wand, der See reicht bis an die Berge (jetzt 7 km). Fällt die Bildrate: zuerst Schatten der 420 Büsche, dann der Efeu-Teile abschalten.
