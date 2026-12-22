# Phase 4 – Grafik-Benchmark-Szene „Akademie-Innenhof + Waldrand“

Ziel: ein kleines Gebiet auf Cinematic-Niveau, einmal **goldene Stunde**, einmal **Regennacht**. Es ist der Maßstab für alles Weitere (ART_BIBLE §1, §3, §5). Stimmungs-Vorschau: https://claude.ai/artifact/WSNMPsCLYjXPR8nRhtbeMN

## 1. Gebiet (ca. 80 × 60 m Hof + 50 m Waldrand)

| Bereich | Inhalt | Lage (cm, Mitte = Brunnen) |
|---|---|---|
| Innenhof | Kopfsteinpflaster, Moos in Fugen, Kräuterkübel, Bank mit Büchern, Pfützen-Mulden | 0,0 · 80 × 60 m |
| Arkaden | Spitzbogen-Säulengang vor dem Nordflügel, Laternen, Efeu | Y 2700 |
| Glockenturm | Wahrzeichen, Kupferdach, warmes Fenster oben | −3600, 2600 |
| Runenbrunnen | schwebende Rune (Glimmerblau, hellstes Licht nachts) | 0,0 |
| Waldtor + Waldrand | 12 m Torlücke im Osten, dahinter Buchen, Farn, Felsen, Bodennebel | X 4200 → 9000 |

Blickachse Key-Shot: von Südwest (−3400, −2500) durch den Hof aufs Waldtor; Sonne bzw. Mond stehen hinter dem Wald.

## 2. Licht-Presets

Alle Zahlen in `Content/Data/World/Benchmark_Licht.json` (`gold`, `regen`). Kurzfassung:

| | Goldene Stunde | Regennacht |
|---|---|---|
| Hauptlicht | Sonne 6 lx, 3200 K, 6° hoch, Lichtstrahlen (Volumetric 2,5) | Mond Ilse 0,35 lx, 8000 K; Mond Morn 0,05 lx rostrot, ohne Schatten |
| Gegenfarbe | blaues Himmelslicht in den Schatten | Kerzenfenster 1900 K, 1400 lm |
| Nebel | dünn, warm, Volumetric Fog | dichter, kalt, bodennah |
| Wetter (MPC_Weather) | trocken, Wind 0,3 | Wetness 1, Puddles 0,7, Wind 0,6 |
| Belichtung | −1 … +2 EV | −4 … +0,5 EV, Bias −0,5 |
| Post | Bloom 0,35, Vignette 0,3, Grain 0,1 | Bloom 0,45, Vignette 0,4, kühler Weißabgleich |

## 3. Skript

`Scripts/Python/create_benchmark_scene.py` baut die Map `/Game/Maps/L_Benchmark_Hof` mit Grundform, komplettem Licht, `MPC_Weather`, Regen (falls ein Niagara-System mit „Rain“ im Namen da ist) und Kamera `KeyShot`. Aufruf im Output Log: `py ".../create_benchmark_scene.py" gold` bzw. `regen`, mit `licht` dahinter nur Licht umschalten. Vorher einmal `create_photoreal.py` laufen lassen, dann hat die Grundform schon echte Stein-Texturen.

## 4. Gratis-Assets (Liste für Schritt 34)

Alle kostenlos. Megascans ist seit November 2026 komplett gratis auf Fab (Fab Standard License, in UE kommerziell nutzbar). In Fab mit dem Suchwort suchen, Filter „Megascans“, „Zur Bibliothek hinzufügen“, dann im Editor über das Fab-Fenster ins Projekt holen nach `Content/Megascans/` (nicht in Git).

| # | Wofür | Quelle | Suchwort / Asset | Lizenz |
|---|---|---|---|---|
| 1 | Mauern, Bögen, Säulen | Fab · Megascans | „medieval“ / „castle“ / „gothic“ Modular-Sets (Mauer, Bogen, Säule, Treppe) | Fab Standard |
| 2 | Pflaster | Fab · Megascans Surface | „cobblestone“, „mossy cobblestone“ | Fab Standard |
| 3 | Dachziegel/Kupfer | Fab · Megascans Surface | „copper patina“, „roof tiles“ | Fab Standard |
| 4 | Bäume Waldrand | Fab · Megaplants | „European Beech“, „European Hornbeam“ | Fab Standard |
| 5 | Unterholz | Fab · Megascans 3D Plants | „fern“, „ivy“, „moss“, „grass clump“ | Fab Standard |
| 6 | Felsen, Wurzeln | Fab · Megascans 3D | „forest rock“, „root“, „boulder“ | Fab Standard |
| 7 | Requisiten | Fab · Megascans 3D | „wooden bench“, „barrel“, „old book“, „lantern“, „planter“ | Fab Standard |
| 8 | Pfützen/Nässe-Decals | Fab · Megascans Decals | „puddle“, „wet stain“, „leaks“ | Fab Standard |
| 9 | Ersatz-Texturen | ambientCG | lädt `create_photoreal.py` automatisch | CC0 |
| 10 | Ersatz-Modelle | Poly Haven | nur falls Fab etwas fehlt (Modelle, HDRIs) | CC0 |

Regeln: Nur Megascans-/CC0-Bausteine, **keine fertigen Umgebungen anderer Spiele**. Unser Look entsteht durch Anordnung, Licht und Farben (ART_BIBLE §2). Jedes geholte Paket bekommt eine Zeile in `CREDITS.md`.

## 5. Reihenfolge

1. 🤖 Plan, Presets, Skript (dieser Stand) ✓
2. 👤 Pakete aus §4 in Fab zur Bibliothek hinzufügen (Claude schickt die Links einzeln)
3. 🤝 Skript am PC laufen lassen (`gold`), Screenshot, Werte feinjustieren
4. 🤖 Grundform durch eigenen Baukasten + Megascans-Pflanzen ersetzt ✓ (§8)
5. 🤖 Master-Materialien mit Nässe und Pfützen aus `MPC_Weather` ✓
6. 🤖 Regen-Niagara (Tropfen + Spritzer auf Depth-Buffer), Flacker-Light-Function für Kerzen/Laternen, Rune als Niagara
7. 🤝 `regen` testen, Screenshots beider Stimmungen → Nutzer entscheidet (TODO 37)
8. 🤝 60-s-Trailer per Movie Render Queue (Shot-Liste in der Vorschau-Seite)

## 6. Leistung (RTX 5070, 1440p, High)

Ziel ≥ 60 FPS im Gameplay mit TSR. Nanite für alle statischen Meshes inkl. Megaplants, VSM, Lumen HW-RT. Schattenwerfende Punktlichter begrenzen (Skript: jedes dritte Fenster).

## 7. Trailer (60 s)

| Shot | Zeit | Stimmung | Bild |
|---|---|---|---|
| S1 | 0–12 s | Goldene Stunde | Langsamer Flug am Glockenturm vorbei, Sonne sinkt hinter den Wald |
| S2 | 12–24 s | Goldene Stunde | Hinab in den Hof durch die Lichtstrahlen, Staub glitzert |
| S3 | 24–32 s | Goldene Stunde | Nah an die Brunnenrune, sie leuchtet auf |
| S4 | 32–48 s | Regennacht | Regennacht: Tropfen in Pfützen, Kerzenfenster spiegeln sich, Monde über dem Wald |
| S5 | 48–60 s | Regennacht | Durchs Waldtor in den Nebel, ein Blitz, Titel |

Ablauf rendern  
1. Im Editor `py ".../create_benchmark_scene.py" gold` ausführen.  
2. `py ".../create_trailer_sequence.py"` ausführen (legt `LS_Trailer_S1` bis `S5` an).  
3. Movie Render Queue: S1, S2, S3 rendern (1440p, 30 fps, Anti-Aliasing 8 Samples).  
4. `py ".../create_benchmark_scene.py" regen licht` ausführen, dann S4 und S5 rendern.  
5. Die fünf Clips zusammenschneiden (Überblendung bei 32 s von Gold zu Regen), Texte einblenden.

## 8. Aufbau (Stand 22.12.2026)
Die Akademie ist ein eigener Baukasten: `Scripts/Blender/akademie_bauteile.py` baut 25 Teile aus einzelnen Steinen (Kreuzgang-Flügel, Glockenturm, Torhaus, Mauer, Brunnen, Laternen, Pflaster, Gras, Efeu, Laub, Waldboden, Regen). Bäume, Farn, Felsen und Bänke sind Megascans/Fab (`docs/benchmark_assets.txt`, Plugin **Procedural Vegetation Editor**).

1. `blender -b --factory-startup -P Scripts/Blender/akademie_bauteile.py -- Saved/Akademie` (15 s)
2. Im Editor: `py ".../create_benchmark_scene.py" gold`, dann `py ".../build_akademie.py"` (Import, Materialien, Hof)
3. Stimmung wechseln: `create_benchmark_scene.py regen licht` bzw. `gold licht`
4. Bilder ohne Handarbeit: `Scripts/Python/benchmark_bilder.py` (Kameras in `Benchmark_Kameras.json`)

Orte und Mengen stehen in `Content/Data/World/Benchmark_Hof.json`. Nässe, Pfützen und Regenspuren steckt das Steinmaterial `M_Akad_Stein` aus `MPC_Weather` ein. Steht der Hof in der Karte, nutzt die Testarena ihn als Kulisse (`AEwigfelsTestArena::IsAcademyYard`): Wellen, Puppen und Zauberkampf laufen im Hof.

Gemessen 22.12.2026, 2560 × 1440, RTX 5070: im Mittel 9,8 ms je Bild (rund 100 FPS).

Offen: Vier Community-Assets brauchen vor einer Veröffentlichung eine Lizenzprüfung (CREDITS ⚠️).
