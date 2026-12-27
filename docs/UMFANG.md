# Umfang: 25 bis 30 Stunden

**Entscheidung des Nutzers vom 27.12.2026** (vorher ca. 100 Stunden). Dieser Plan geht vor, wo GDD, STORY_BIBLE oder `docs/missions/` noch 50 Missionen nennen. Maschinenlesbar: `Scripts/Tools/umfang.json`, `validate_data.py` rechnet die Zeit daraus aus.

| Teil | Menge | Zeit |
|---|---|---|
| Hauptmissionen | 29 statt 50 | 22,6 Std. |
| Nebenmissionen | 10 statt über 120 | 6,2 Std. |
| **Zusammen** | | **28,8 Std.** |

Freies Erkunden, Zauber sammeln und 12 Rätselschreine am Weg (statt 40) kommen für alle dazu, die wollen, und zählen nicht mit. Die Zeiten sind Planwerte, gemessen wird beim Durchspielen.

**Bleibt ganz:** fünf Akte, alle sechs großen Entscheidungen, alle fünf Akt-Bosse, vier Enden, alle Wendungen und roten Fäden aus [missions/README.md](missions/README.md). M101 bis M103 sind unverändert.

## Regeln

- Eine zusammengelegte Mission behält die Kennung der ersten, damit Spielstände, Musik und Verweise stimmen. Entfallene Kennungen nie neu vergeben.
- Zusammenlegen heißt: die stärksten Szenen beider Missionen, ein Höhepunkt. Wege, doppelte Gespräche und das zweite Rätsel fallen weg. Es gelten die Action-Regeln aus QUEST_FORMAT §8.
- **Nichts löschen.** Fertige Quests und Dialoge, die hier fehlen, bleiben im Repo und werden nur nicht in die Welt gebaut. Die alten Entwürfe in `docs/missions/` sind der Steinbruch dafür.
- Die Quest-Daten (`requires`, Etappen, Flags) werden erst umgestellt, wenn der jeweilige Akt gebaut wird. Bis dahin stehen in `Content/Data/Quests` noch die alten Einzelmissionen.

## Akt 1 – Ankunft (7 Missionen, 5,5 Std.)

| Mission | Min. | Enthält auch | Inhalt |
|---|---|---|---|
| **M101** Das Boot über den Ilsensee | 45 | – | unverändert |
| **M102** Die Turmwahl | 50 | – | unverändert |
| **M103** Die erste Rune | 50 | – | unverändert |
| **M104** Ringe und Raunwald | 45 | M105 | Markt und Ambros' erste Ringe, danach der Ausflug mit Saphira: Lio verschwindet im Wald, Pilzmutter als Höhepunkt |
| **M106** Ilsenlicht | 50 | M107 | Fest und Duell gegen Aurelia. Weil alle am See sind, brecht ihr in derselben Nacht in die Dunkle Kammer ein; Nyms Traum am Ende |
| **M108** Erwachen | 45 | – | Varn, der große Ausbruch der Kraft (Akt-Boss) |
| **M110** Die Doppelnacht | 45 | M109 | Gerüchte, Lios Kakao und die Spur mit dem Handschuh, dann Nym und Entscheidung 1 |

## Akt 2 – Schatten im Inneren (6 Missionen, 4,3 Std.)

| Mission | Min. | Enthält auch | Inhalt |
|---|---|---|---|
| **M201** Neue Gesichter | 45 | M202 | Corvin kommt, Grells Handschuh, Varns Hütte und Notizbuch: Spur ins Graumoor |
| **M203** Im Graumoor | 35 | – | Stelzenheim, Quendel, die kranke Ader |
| **M204** Ruinen von Altwacht | 50 | M205 | Festung, Kael-Schlüssel, erster Schritt ins Nachbild; am Ausgang warten Kollegium und Hüter: Entscheidung 2 |
| **M206** Wintersperre | 45 | M207 | Angriff auf Kesselbrunn, Hannes Tod; beim Rückzug fällt eine Maske: Lios Schwester Mara |
| **M208** Glastiefen | 50 | M209 | Verfolgung in die Höhlen, Kael-Mine, Kampf gegen Mara (Akt-Boss) |
| **M210** Masken | 35 | – | Inspektion, Aurelia schweigt für dich |

## Akt 3 – Die Reise (5 Missionen, 4,1 Std.)

| Mission | Min. | Enthält auch | Inhalt |
|---|---|---|---|
| **M301** Brandheim | 45 | – | Eddas Geständnis, die Werkstatt der Eltern |
| **M302** Salz und Nebel | 50 | M303 | Tiedmar mit Nell, noch in derselben Nacht Leuchtturm und Gefangenenschiff |
| **M305** Die Weißen Zinnen | 50 | M306 | Aufstieg, Lawine, Sturmschwinge zähmen, bei den Mönchen das Entzeichen lernen (eine Prüfung statt drei) |
| **M307** Der Wächter von Kael | 55 | M308 | Oase, Vor-Kael, Grab der Nymrael (Akt-Boss) |
| **M309** Die Wahrheit über die Ur-Rune | 45 | M310 | Nym zeigt alles; am Ausgang der Schlucht steht Mara: Entscheidung 3 |

## Akt 4 – Verrat (5 Missionen, 4,3 Std.)

| Mission | Min. | Enthält auch | Inhalt |
|---|---|---|---|
| **M402** Kollegium | 50 | M401, M403 | Empfang beim Kanzler, nachts mit Fink in die Senke. Flug auf der Sturmschwinge als Auftakt; das Gebiet Treibende Inseln entfällt |
| **M404** Archiv der Asche | 45 | – | Einbruch, Brandheim-Akte, dazu die Aderkarte (bisher M401, nötig für Ende A) |
| **M406** Die Nacht der Glocken | 60 | M405 | Der Abend mit Corvin und Grells Belebung, dann der Großangriff: Entscheidung 4 |
| **M407** Corvin | 50 | M408 | Kampf und Geständnis (Akt-Boss), danach Laternen für die Toten und Ambros' Brandheim-Quarz |
| **M409** Aufstand in Aurenburg | 55 | M410 | Fink und Aurelia, Entscheidung 5; mitten im Sieg spricht der Lichtlose |

## Akt 5 – Nachbild (6 Missionen, 4,3 Std.)

| Mission | Min. | Enthält auch | Inhalt |
|---|---|---|---|
| **M501** Rückkehr nach Brandheim | 50 | M502 | Lagerfeuer mit allen, die noch da sind, dann der Schritt ins Nachbild |
| **M503** Die verlorenen Kael | 35 | – | Prüfungen und die Kael-Strophe (nötig für Ende A) |
| **M504** Das Haus, das es nicht gibt | 45 | M505 | Die Eltern, dann Nym in ihrer Kammer: Entscheidung 6 |
| **M506** Der Kreis der Stillen Hand | 50 | M507 | Schüler befreien, während die Verbündeten die Fronten halten; vier Kreisführer |
| **M508** Der Lichtlose | 60 | M509 | Endkampf in drei Phasen, danach die Wahl des Endes |
| **M510** Epilog: Das nächste Jahr | 20 | – | Abschlussfeier, Bilder je nach Entscheidungen |

## Nebenmissionen im Spiel

Alle sind schon geschrieben (DE + EN). Ausgewählt: Orte, die die Hauptgeschichte ohnehin braucht, viel Action, wichtig für Figuren oder Enden.

| Mission | Min. | Ab | Warum |
|---|---|---|---|
| **S106** Krumme Linien | 35 | M106 | Streiche in einer Nacht, Klinkenzauber |
| **S111** Lichtspuren | 35 | M106 | erste Spur nach Brandheim |
| **S114** Jupps Melodie | 30 | M104 | Auftritt mit dem Akkordeon |
| **N114** Krähenhain | 50 | M104 | das eine große Gruseldorf in Akt 1 |
| **N202** Die Wilderer am Birkenhain | 35 | M203 | Kampf und Ruf bei den Hütern |
| **N205** Die Moorkönigin | 45 | M204 | großer Boss in Stelzenheim |
| **M304** Turnier von Nocturna | 40 | M302 | freiwillig statt Pflicht, Finale gegen Aurelia |
| **N305** Die Salzmutter | 45 | M302 | großer Boss im Hafen |
| **N306** Ein Knoten für jeden | 20 | M302 | Lios Familie, vor der Entscheidung über Mara |
| **N321** Der verlorene Dünenschreiter | 40 | M307 | zweites Reittier |

## Gebiete

- **Im Spiel (9):** Nocturna und Ilsensee, Raunwald, Kesselbrunn, Graumoor, Glastiefen, Tiedmar, Weiße Zinnen, Kaelschlucht, Aurenburg. Dazu Brandheim und das Nachbild als eigene Schauplätze.
- **Dörfer:** Kesselbrunn, Pilzhausen, Krähenhain, Stelzenheim, Funkelgrund, Möwenkai, Firnhütten, Oase Sela, Gauklergasse und Senke.
- **Später:** Treibende Inseln mit Windnest und Leerfall sowie die Dörfer Uferlicht, Stillwasser, Russgrube, Moorwinkel, Hohlstollen, Ebbgrund, Frostwacht und Sandgrab.
- Gebaut werden zuerst die Orte, an denen Missionen spielen. Die Wildnis dazwischen bleibt schmal, damit Wege kurz sind.

## Aufgehoben für die Erweiterung

- **Fertig geschrieben:** 57 Nebenmissionen (15 Schulleben, 42 aus den Regionen), rund 32 Stunden. Kennungen: alle S- und N-Quests, die oben nicht stehen.
- **Nur als Idee:** die sechs langen Questreihen, die drei Fraktions-Linien, die Nebenmissionen der Akte 4 und 5, 28 weitere Schreine, Flugrennen, Perlsegler. Was die Geschichte davon braucht, steckt in den Hauptmissionen (Lio und Mara, Fink und Aurelia, Kael-Strophe von Quendel).
- Reittiere im Spiel: Sturmschwinge und Dünenschreiter, die übrigen später.

## Beim Umsetzen beachten

- **Ende A** braucht `Has_AderMap` (jetzt M404), `Kael_Song` (M503) und zwei Fraktionen ab Ruf 20. Aus den geschriebenen Missionen sind bei den Zünften bis zu 40 Punkte erreichbar, bei den Hütern bis zu 65, Ende A bleibt also möglich. Beziehungswerte (Lio, Aurelia, Nym) und Nachbild-Belastung kommen aus weniger Missionen: Schwellen nach dem Umbau der Akte 2 und 3 nachrechnen.
- `M305` setzt heute `M304` voraus, `M201` setzt `M110` voraus. Beim Zusammenlegen jede Kette prüfen, `validate_data.py` meldet Lücken.
- M203 spielt auf Herrn Quaak (S108) an. Der Satz muss auch ohne S108 stimmen.
- **Offen durch den neuen Anfang:** Akt 2 bis 4 sprechen noch vom Waisenhaus und von Hanne als dessen Leiterin. Seit dem 27.12. ist Hanne die Ziehmutter, bei der die Spielfigur als Kind lebte. M206 und die Sätze dazu beim Umbau von Akt 2 anpassen.
