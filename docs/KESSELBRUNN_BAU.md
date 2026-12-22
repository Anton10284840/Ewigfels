# Kesselbrunn bauen (Kern: Marktplatz)

Karte `/Game/Maps/L_Kesselbrunn`: Marktplatz, vier Gassen, 22 Häuser, Talkessel mit Wald. Kein Kampf (keine Testarena). Beschreibung: [regionen/KESSELBRUNN.md](regionen/KESSELBRUNN.md).

| Datei | Zweck |
|---|---|
| `Content/Data/World/Kesselbrunn_Dorf.json` | Haustypen, Orte, Licht, Kameras (hier ändern) |
| `Scripts/Python/kesselbrunn_plan.py` | rechnet daraus aus, was wo steht (ohne Unreal, ohne Blender) |
| `Scripts/Blender/kesselbrunn_bauteile.py` | baut die 48 Teile als FBX |
| `Scripts/Python/build_kesselbrunn.py` | Materialien, Import, Karte |
| `Scripts/Blender/kesselbrunn_vorschau.py` | Vorschaubild ohne Unreal |
| `Scripts/Tools/test_kesselbrunn_plan.py` | Test: Häuser überlappen nicht, Gassen und Türen frei |

## Reihenfolge am PC
Voraussetzung: Akademie-Hof ist importiert (`/Game/Environment/Academy`, `MI_Akad_*`).

1. `blender -b --factory-startup -P Scripts/Blender/akademie_bauteile.py -- Saved/Akademie Laterne,Efeu,Laub,Gras,Fass,Kiste` nur, falls diese Teile fehlen
2. `blender -b --factory-startup -P Scripts/Blender/kesselbrunn_bauteile.py -- Saved/Kesselbrunn` (rund 45 s)
3. Im Editor: `py ".../build_kesselbrunn.py"` (Material, Import, Karte, Abendlicht). Log auf `[Ewigfels Kesselbrunn]`, „fehlt“ und Material-Fehler prüfen
4. Bilder: `benchmark_bilder.py` mit `EWIGFELS_BILD_MAP=/Game/Maps/L_Kesselbrunn`, `EWIGFELS_BILD_KAMERAS=<Projekt>/Saved/Kesselbrunn_Kameras.json`, `EWIGFELS_BILD_NAME=abend`
5. Nacht: `py ".../build_kesselbrunn.py" licht nacht`, Bilder mit `EWIGFELS_BILD_NAME=nacht`, danach `licht abend`

Kameras: `markt`, `zunfthaus`, `gasse`, `werkstatt`, `luft`.

Achtung: `MPC_Weather` gilt für alle Karten. Nach `licht nacht` ist auch der Akademie-Hof leicht nass, bis dort oder hier das Licht neu gesetzt wird.

## Offen
In Unreal noch nicht gelaufen. Quellbad, Innenräume, Bewohner und Russgrube folgen später.
