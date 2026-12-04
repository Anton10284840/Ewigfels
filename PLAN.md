# PLAN: 60-Sekunden-Trailer der Benchmark-Szene (Daten + Texte)
Ziel: Die Kamerafahrten und Texte für den Trailer als Daten anlegen. Das Skript `Scripts/Python/create_trailer_sequence.py` (fertig, nicht ändern) baut daraus die Sequenzen.  ·  Nicht anfassen: alles außer den genannten Dateien.

## Schritte
- [ ] 1. `Content/Data/World/Trailer_Shots.json` – neue Datei. Inhalt aus der Tabelle „Shots“ unten, genau in diesem Format (Muster für Shot S1, die anderen genauso):
```
{
  "_info": "Trailer der Benchmark-Szene (TODO 38). Gelesen von Scripts/Python/create_trailer_sequence.py. Orte in cm, Drehung [pitch, yaw, roll] in Grad, t in Sekunden ab Shot-Beginn.",
  "fps": 30,
  "map": "/Game/Maps/L_Benchmark_Hof",
  "shots": [
    {"id": "S1", "start": 0, "end": 12, "preset": "gold", "focal": 24, "fstop": 4.0, "focus": 8000,
     "keys": [
       {"t": 0,  "loc": [-7000, 4500, 5200], "rot": [-12, -20, 0]},
       {"t": 12, "loc": [-1500, 1500, 3800], "rot": [-18, 0, 0]}
     ],
     "text": {"de": "", "en": ""}}
  ]
}
```
  – Prüfung: `python -c "import json;d=json.load(open('Content/Data/World/Trailer_Shots.json',encoding='utf-8'));print(len(d['shots']))"` gibt `5` aus.
- [ ] 2. `Content/Data/World/Trailer_Shots.json` – bei jedem Shot `"text"` füllen: genau die Texte aus der Tabelle „Texte“ (DE und EN), nichts erfinden. – Prüfung: wie Schritt 1, und `grep -c '"de": ""' Content/Data/World/Trailer_Shots.json` gibt `0`.
- [ ] 3. `docs/BENCHMARK_SZENE.md` – am Dateiende neuen Abschnitt `## 7. Trailer (60 s)` anhängen: (a) eine Tabelle mit Spalten `Shot | Zeit | Stimmung | Bild` mit den 5 Shots aus der Tabelle „Shots“ (Spalte „Bild“ = Spalte „Was man sieht“), (b) darunter genau die Liste „Ablauf rendern“ unten wörtlich übernehmen.
- [ ] 4. 🧠 Claude (Remote Control) – Szene bauen (`create_benchmark_scene.py gold`), dann `create_trailer_sequence.py`, Sequenzen ansehen, Kamerawege korrigieren.

## Shots (Zeit = Gesamtzeit im Trailer; t = Sekunden ab Shot-Beginn)
| id | start | end | preset | focal | fstop | focus | Key t | loc | rot | Was man sieht |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 0 | 12 | gold | 24 | 4.0 | 8000 | 0 | -7000, 4500, 5200 | -12, -20, 0 | Langsamer Flug am Glockenturm vorbei, Sonne sinkt hinter den Wald |
| | | | | | | | 12 | -1500, 1500, 3800 | -18, 0, 0 | |
| S2 | 12 | 24 | gold | 28 | 4.0 | 3000 | 0 | -1500, 1500, 3000 | -35, -10, 0 | Hinab in den Hof durch die Lichtstrahlen, Staub glitzert |
| | | | | | | | 12 | -900, -600, 350 | -3, 10, 0 | |
| S3 | 24 | 32 | gold | 50 | 1.8 | 300 | 0 | -900, -400, 330 | 0, 25, 0 | Nah an die Brunnenrune, sie leuchtet auf |
| | | | | | | | 8 | -260, -120, 320 | 0, 25, 0 | |
| S4 | 32 | 48 | regen | 35 | 2.0 | 1500 | 0 | 2000, -2600, 60 | -2, 120, 0 | Regennacht: Tropfen in Pfützen, Kerzenfenster spiegeln sich, Monde über dem Wald |
| | | | | | | | 16 | 500, -2200, 120 | 2, 100, 0 | |
| S5 | 48 | 60 | regen | 24 | 2.8 | 5000 | 0 | 2500, 0, 200 | 0, 0, 0 | Durchs Waldtor in den Nebel, ein Blitz, Titel |
| | | | | | | | 12 | 7500, 0, 260 | 2, 0, 0 | |

## Texte
| id | de | en |
|---|---|---|
| S1 | Hoch über dem Ilsensee … | High above Lake Ilsen … |
| S2 | … steht eine Akademie, älter als jede Karte. | … stands an academy older than any map. |
| S3 | Hier lernst du, Licht zu formen. | Here you learn to shape light. |
| S4 | Doch wenn es dunkel wird … | But when darkness falls … |
| S5 | NOCTURNA | NOCTURNA |

## Ablauf rendern
1. Im Editor `py ".../create_benchmark_scene.py" gold` ausführen.
2. `py ".../create_trailer_sequence.py"` ausführen (legt `LS_Trailer_S1` bis `S5` an).
3. Movie Render Queue: S1, S2, S3 rendern (1440p, 30 fps, Anti-Aliasing 8 Samples).
4. `py ".../create_benchmark_scene.py" regen licht` ausführen, dann S4 und S5 rendern.
5. Die fünf Clips zusammenschneiden (Überblendung bei 32 s von Gold zu Regen), Texte einblenden.

## Fallen
- JSON: Zahlen ohne Anführungszeichen, `"preset"` klein geschrieben, keine Kommas nach dem letzten Eintrag.
- Die Tabelle „Shots“ hat pro Shot zwei Zeilen: die zweite Zeile ist der zweite Key desselben Shots.
- Umlaute in den Texten normal schreiben (Datei ist UTF-8).

## Fertig, wenn
- JSON hat 5 Shots mit je 2 Keys und gefüllten Texten, `docs/BENCHMARK_SZENE.md` hat Abschnitt 7.
