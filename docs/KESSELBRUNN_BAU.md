# Kesselbrunn bauen

Karte `/Game/Maps/L_Kesselbrunn`: Marktplatz, Kesselplatz, Ring aus Laternengasse (Nord), Tintengasse (West) und Glimmgasse (Ost), 59 Häuser, davon 38 mit eigenem Ladenschild und 31 mit gefülltem Schaufenster, Talkessel mit Wald. Kein Kampf (keine Testarena). Beschreibung: [regionen/KESSELBRUNN.md](regionen/KESSELBRUNN.md).

| Datei | Zweck |
|---|---|
| `Content/Data/World/Kesselbrunn_Dorf.json` | Haustypen, Orte, Licht, Kameras (hier ändern) |
| `Scripts/Python/kesselbrunn_plan.py` | rechnet daraus aus, was wo steht (ohne Unreal, ohne Blender) |
| `Scripts/Blender/kesselbrunn_bauteile.py` | baut die 115 Teile als FBX |
| `Scripts/Blender/kesselbrunn_laeden.py` | Schaufenster, Waren, Ladenschilder, Magie (wird von `kesselbrunn_bauteile.py` mitgebaut) |
| `Source/Ewigfels/…/World/EwigfelsMagicProp` | bewegt Schilder, Lampions, Löffel, Besen, Bücher, Papiervögel, Windräder |
| `Scripts/Python/build_kesselbrunn.py` | Materialien, Import, Karte |
| `Scripts/Blender/kesselbrunn_vorschau.py` | Vorschaubild ohne Unreal |
| `Scripts/Tools/test_kesselbrunn_plan.py` | Test: Häuser überlappen nicht, Gassen und Türen frei |

## Reihenfolge am PC
Voraussetzung: Akademie-Hof ist importiert (`/Game/Environment/Academy`, `MI_Akad_*`).

1. `blender -b --factory-startup -P Scripts/Blender/akademie_bauteile.py -- Saved/Akademie Laterne,Efeu,Laub,Gras,Fass,Kiste` nur, falls diese Teile fehlen
2. `blender -b --factory-startup -P Scripts/Blender/kesselbrunn_bauteile.py -- Saved/Kesselbrunn` (rund 2 min)
3. C++ bauen (neue Klasse `AEwigfelsMagicProp`); ohne sie stehen die magischen Dinge still
4. Im Editor: `py ".../build_kesselbrunn.py"` (Material, Import, Karte, Abendlicht). Log auf `[Ewigfels Kesselbrunn]`, „fehlt“ und Material-Fehler prüfen
5. Bilder: `benchmark_bilder.py` mit `EWIGFELS_BILD_MAP=/Game/Maps/L_Kesselbrunn`, `EWIGFELS_BILD_KAMERAS=<Projekt>/Saved/Kesselbrunn_Kameras.json`, `EWIGFELS_BILD_NAME=abend`
6. Nacht: `py ".../build_kesselbrunn.py" licht nacht`, Bilder mit `EWIGFELS_BILD_NAME=nacht`, danach `licht abend`

Kameras: `markt`, `zunfthaus`, `gasse`, `werkstatt`, `luft`, `luftnord`, `laternengasse`, `kesselplatz`, `tintengasse`, `glimmgasse`, `schaufenster`.

Achtung: `MPC_Weather` gilt für alle Karten. Nach `licht nacht` ist auch der Akademie-Hof leicht nass, bis dort oder hier das Licht neu gesetzt wird.

## Neuen Laden anlegen
1. In `haeuser` ein Haus mit einem `Laden_*`-Typ setzen, `schild` und `ware` angeben (trank, buch, suess, hut, uhr, pflanze, laterne, spielzeug, kristall, kaese, tee, feder, kessel), auf Wunsch `rauch` (Rosa, Gruen, Blau, Gold, Lila).
2. Händler und Preise: `Content/Data/World/Laeden.json` und `Content/Data/Items/Gegenstaende.json`.
3. `python Scripts/Tools/test_kesselbrunn_plan.py` prüft Abstände, Türen, Waren und Standplätze.

Bewegung: `BEWEGUNG` in `kesselbrunn_plan.py` (Art, Weite, Tempo, Radius). Lichter: Standlaternen und Markt mit Schatten (`lampen`), übrige Wandlaternen, Schaufenster und jeder vierte Lampion ohne (`kleinlichter`).

## Runde 2 (26.12.2026, Wünsche des Nutzers)
- **Mauersteine:** jeder Stein ist einzeln geformt und um Türen und Fenster gelegt. Je Haustyp `mauer`: `bruch`, `fluss`, `quader` oder `ziegel`, mit kleinen Zwickelsteinen in den Fugen.
- **Dächer:** Schindeln je Haustyp (`schindel`: `schiefer`, `biber`, `spitz`, `schuppe`).
- **Fachwerk:** behauene Balken mit Holznägeln, Putz mit Kellenspuren, Schadstellen und Stuckfiguren.
- **Schiefe Häuser:** `schief` (Neigung quer, längs, Drehung), `beule` (bauchige Wände), `knick` (Dachspitze zur Seite).
- **Girlanden:** hängen an keiner Schnur, sondern fliegen (`girlanden` im JSON: `art` = `wimpel` oder `licht`, dazu `von` + `nach` oder `radius`). Im Spiel bewegt sie `AEwigfelsMagicGarland`; die Bahn ist dieselbe wie `Plan.girlande_ort` (bei Änderungen immer beide anpassen). Der Test prüft, dass keine ein Haus streift.

Am PC: C++ bauen, **alle** FBX neu erzeugen und einlesen (Häuser und `Girlande_*`), dann `build_kesselbrunn.py`. Ein Haus hat jetzt 200 000 bis 840 000 Dreiecke, darum Nanite an und die Bildrate vorher und nachher messen. Stand ohne Runde 2: Commit `c09ab3a`.

## Offen
Ausbau (Ring, Läden, Magie) in Unreal noch nicht gelaufen: Bildrate vorher und nachher messen. Quellbad, Innenräume, weitere Bewohner und Russgrube folgen später.
