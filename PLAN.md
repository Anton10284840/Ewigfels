# PLAN: Datenreste zu den Kernsiegeln
Ziel: Lockruf wirkt auf Tiere, Quests erkennen die neuen Zauber, Seelenecho hat Erinnerungen.  ·  Nicht anfassen: `Source/`, IDs, andere Felder. Dateien nur mit Edit ändern, nie neu schreiben.

Prüfung nach jedem Schritt: `python Scripts/Tools/validate_combat.py` und `python Scripts/Tools/validate_data.py` melden 0 Fehler.

## Schritte
- [x] 1. `Content/Data/Creatures/Akt1_Gegner.json`: bei `Firnfuchs_Takt`, `Borkenbaer` und `Erzkriecher` direkt unter der Zeile `"faction": …` die Zeile `"animal": true,` einfügen.
- [x] 2. `Content/Data/Creatures/Akt2_Gegner.json`: dasselbe bei `Wildererhund`, `Moorlicht_Unke` und `Glasnatter`.
- [x] 3. `Content/Data/Quests/Akt1/M105.json`: `"target": "K_Wiegenlied"` → `"target": "K16"`, `"target": "K_Lockruf"` → `"target": "K44"`.
- [x] 4. `Content/Data/Quests/Akt1/M107.json`: `"target": "K_Klinkenlied"` → `"target": "K43"`.
- [x] 5. `Content/Data/World/Erinnerungen.json`: Erinnerung `M208_Stille_Hand` anhängen. Vorlage ist `Arena_Erste_Stunde`: 3 `lines` (de + en, je höchstens 60 Zeichen), 1–3 `figures`. Inhalt aus der Quest-Datei `Content/Data/Quests/Akt2/M208.json` (Ziel mit `"target": "K55"`), nichts dazuerfinden.
- [x] 6. Ebenso `N204_Faeden` aus `Content/Data/Quests/Akt2/Graumoor/N204.json`.
- [x] 7. Ebenso `N211_Schacht` aus `Content/Data/Quests/Akt2/Glastiefen/N211.json`.
- [x] 8. Ebenso `M301_Letzter_Abend_1`, `_2`, `_3` aus `Content/Data/Quests/Akt3/M301.json`.
- [x] 9. Ebenso `M302_Pier_9` aus `Content/Data/Quests/Akt3/M302.json`.
- [x] 10. Ebenso `N303_Glockengrund` aus `Content/Data/Quests/Akt3/Tiedmar/N303.json`.
- [x] 11. Ebenso `N322_Aelteste_Stimme` aus `Content/Data/Quests/Akt3/Kaelschlucht/N322.json`.

## Danach (Claude)
Paket 5: Schattenweber und Kristallwal (neue Bausteine, 🧠), siehe `_doc` in `Akt2_Gegner.json`.
