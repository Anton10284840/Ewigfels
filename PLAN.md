# PLAN: Benchmark-Szene – Lizenzliste und Doku für die Megascans-Teile
Ziel: Alle heute importierten Fab-Pakete in CREDITS.md eintragen und die Doku ergänzen.  ·  Nicht anfassen: alles außer den genannten Dateien.

## Schritte
- [x] 1. `CREDITS.md` – In der Tabelle, in der die Zeile `| Megascans (Quixel, Epic Games): Bauteile, ...` steht, direkt unter dieser Zeile die 11 Zeilen aus der Tabelle „Credits“ unten einfügen, wörtlich, in derselben Reihenfolge. – Prüfung: `grep -c "Benchmark-Szene (Phase 4)" CREDITS.md` gibt `11`.
- [x] 2. `docs/BENCHMARK_SZENE.md` – Am Dateiende neuen Abschnitt `## 8. Echte Teile (Megascans/Fab)` anhängen. Inhalt genau: der Text aus „Doku §8“ unten, wörtlich.
- [x] 3. 🧠 Claude (Remote Control) – `dress_benchmark_scene.py` im Editor ausführen, Screenshots gold3/regen3, prüfen.

## Credits (Zeilen wörtlich einfügen)
| Megaplants: European Beech (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_European_Beech` |
| Megaplants: European Beech Saplings (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_European_Beech/Tree_European_Beech_Saplings_01` |
| Megaplants: European Hornbeam (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_Hornbeam` |
| Megascans: Mossy Castle Wall (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Mossy_Castle_Wall_sdCbm` |
| Megascans: Mossy Castle Wall Structure (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Mossy_Castle_Wall_Structure_sdxbd` |
| Megascans: Medieval Modular Wall (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Medieval_Modular_Wall_uewibagdw` |
| Megascans: Mossy Rock Formation, Old Wooden Bench (2×), Lady Fern, Mossy Cobblestone Path (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/` |
| Old Stone Arch (Community-Asset, nicht Megascans) | Fab | ⚠️ Lizenz noch prüfen (Fab-Seite, Feld „Lizenz“) | Benchmark-Szene (Phase 4), `Content/Fab/Old_Stone_Arch` |
| Stone Arch Pillars – Ruins (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Stone_Arch_Pillars_-_Ruins` |
| Mossy Beach Boulder Photoscan (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Mossy_Beach_Boulder_Photoscan` |
| Rocky Stone Path Scan (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Rocky_Stone_Path_Scan` |

## Doku §8 (wörtlich)
Importiert am 04.12.2026 über das Fab-Fenster im Editor (Asset-Pfade: `docs/benchmark_assets.txt`). Die Megaplants-Bäume brauchen das Plugin **Procedural Vegetation Editor** (in `Ewigfels.uproject` aktiv).

`Scripts/Python/dress_benchmark_scene.py` setzt die Teile nach `Content/Data/World/Benchmark_Ausstattung.json` in die Map: Mauern entlang der Fassaden, Arkadenbögen, Torbogen, Buchen und Hainbuchen mit Setzlingen und Farn am Waldrand, Felsen, Steinpfad durchs Tor, zwei Bänke, Pflaster-Texturen im weltbezogenen Material. Ersetzte Grundform-Teile werden entfernt. Reihenfolge: erst `create_benchmark_scene.py gold`, dann `dress_benchmark_scene.py`.

Noch offen: Village-Paket und drei Megascans-Downloads sind beim Import gescheitert (erneut holen). Vier Community-Assets brauchen vor einer Veröffentlichung eine Lizenzprüfung (CREDITS ⚠️).

## Fallen
- Tabellenzeilen genau so einfügen, mit `|` am Anfang und Ende. Keine Leerzeile zwischen den Zeilen.

## Fertig, wenn
- CREDITS hat 11 neue Zeilen, Doku hat Abschnitt 8.
