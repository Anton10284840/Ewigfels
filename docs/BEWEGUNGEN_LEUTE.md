# Bewegungen der Leute (Liste für den PC)

Erzeugt von `Scripts/Tools/ablauf.py`, dort ändern. Solange ein Clip fehlt, steht die Figur an der Stelle ruhig da, das Spiel läuft trotzdem.

- **Clips:** `/Game/Animations/Leute/A_Leute_<Name>`, Skelett der Spielfigur (UEFN Mannequin), ganzer Körper, Füße bleiben am Ursprung, keine Root-Bewegung. Schleifen beginnen und enden in derselben Pose.
- **Werkzeuge:** `/Game/Environment/Leute/SM_Hand_<Name>`, Ursprung am Handgelenk, Achsen wie der Knochen `hand_r` (Notizbuch: `hand_l`), aus `Scripts/Blender/leute_werkzeuge.py`.
- Reihenfolge nach Wirkung: erst Reden, Zuhoeren, Begruessen, Fegen, Auslegen, Sitzen, Unterrichten, Klatschen, dann der Rest.

| Name | Dauer | Werkzeug | Zu sehen | Wer |
|---|---|---|---|---|
| `Reden` | 6 s Schleife | – | Spricht mit beiden Händen, Gewicht wechselt von Bein zu Bein, kleine Kopfbewegungen | alle |
| `Zuhoeren` | 6 s Schleife | – | Hört zu: nickt, legt den Kopf schief, eine Hand am Ellbogen | alle |
| `Lachen` | 4 s Schleife | – | Lacht herzlich, Schultern beben, eine Hand am Bauch | Fenja, Greta, Gundo, Hanne, Hannes, Jonte, Jost, Lio, Mieke, Ollendorf, Toni |
| `Begruessen` | einmal | – | Winkt einmal freundlich auf Kopfhöhe und lässt den Arm sinken (2 s) | alle |
| `Winken` | 3 s Schleife | – | Winkt jemandem in der Ferne mit hochgerecktem Arm, wippt auf den Zehen | Barbier, Faehrmann, Fenja, Greta, Hanne, Hannes, Jonte, Lio, Obsthaendler, Pippa |
| `Staunen` | 5 s Schleife | – | Schaut nach oben, dreht langsam den Kopf, eine Hand am Mund | Bertil, Fenja, Ferun, Jorin, Jost, Lio, Mieke, Nele, Ollendorf, Orlo, Toni |
| `Spaehen` | 6 s Schleife | – | Hand über den Augen, sucht den Horizont ab, dreht den Oberkörper von links nach rechts | Edda, Faehrmann, Grell, Lio, Rurik, Varga |
| `Verschraenkt` | 6 s Schleife | – | Arme verschränkt, streng, tippt mit dem Fuß, prüft mit dem Blick | Aurelia, Barbier, Edda, Grell, Greta, Hanne, Rurik, Varga |
| `Gruebeln` | 6 s Schleife | – | Hand am Kinn, tritt von einem Fuß auf den anderen, kratzt sich am Kopf | Ambros, Bertil, Bo, Jonte, Lio, Ollendorf, Schneiderin, Selma |
| `Dehnen` | 5 s Schleife | – | Streckt den Rücken durch, Hände in den Hüften, rollt die Schultern | Faehrmann, Hannes, Janko, Jost, Kolb, Lio, Obsthaendler, Ture |
| `Sitzen` | 8 s Schleife | – | Sitzt auf einer Bank (Füße am Ursprung, Hüfte 45 cm hoch und 50 cm hinter den Füßen), schaut herum, schlägt ein Bein über | Jost, Marta, Wilm |
| `Sitzen_Lesen` | 8 s Schleife | Buch | Sitzt wie bei Sitzen und liest, blättert einmal um | Nele |
| `Fegen` | 4 s Schleife | Besen | Fegt mit langen Zügen, setzt den Besen um, ein kleiner Schritt auf der Stelle | Barbier, Kolb, Marta |
| `Kneten` | 4 s Schleife | – | Knetet Teig auf Hüfthöhe: Handballen drücken, falten, drehen | Hedda |
| `Ruehren` | 4 s Schleife | Kochloeffel | Rührt in einem Topf auf Hüfthöhe, kostet und nickt | Hanne, Orlo, Pippa |
| `Einraeumen` | 6 s Schleife | – | Räumt ein Regal ein: greift unten, streckt sich nach oben, rückt gerade | Gundo, Hedda, Obsthaendler, Pippa, Theres |
| `Auslegen` | 5 s Schleife | – | Ordnet Waren auf der Theke, nimmt eine hoch, prüft sie, legt sie zurück | Gundo, Hanne, Hedda, Jorin, Marta, Obsthaendler, Pippa, Schneiderin |
| `Wischen` | 4 s Schleife | Lappen | Wischt eine Theke auf Hüfthöhe in Kreisen, haucht und poliert nach | Ambros, Gundo, Hedda, Theres |
| `Naehen` | 5 s Schleife | Nadel | Näht im Stehen: linke Hand hält Stoff vor der Brust, rechte zieht den Faden lang | Schneiderin |
| `Schneiden` | 4 s Schleife | Schere | Schneidet mit der Schere auf Brusthöhe, tritt zurück, prüft das Werk | Barbier, Schneiderin |
| `Haemmern` | 3 s Schleife | Hammer | Hämmert mit kurzen Schlägen auf Hüfthöhe, dreht das Stück mit der linken Hand | Ambros, Jorin, Jost, Ture |
| `Schnitzen` | 5 s Schleife | Schnitzmesser | Schnitzt an einem kleinen Stück Holz, pustet Späne weg | Jorin, Jost, Ture |
| `Schuetteln` | 4 s Schleife | Flasche | Schüttelt eine Flasche, hält sie gegen das Licht, zuckt zurück, weil sie blubbert | Lio, Ollendorf, Orlo |
| `Eingiessen` | 5 s Schleife | Teekanne | Gießt mit hoch gehobener Kanne Tee ein, ohne hinzusehen | Theres |
| `Schoepfen` | 6 s Schleife | Eimer | Beugt sich über den Brunnenrand, zieht den Eimer hoch, setzt ihn ab | Hanne |
| `Giessen` | 5 s Schleife | Giesskanne | Gießt Blumen auf Kniehöhe, wandert mit der Kanne hin und her | Hanne, Kolb, Selma |
| `Anheften` | 5 s Schleife | Zettel | Heftet einen Zettel auf Kopfhöhe an ein Brett, streicht ihn glatt, liest nach | Selma |
| `Schreiben` | 6 s Schleife | Notizbuch | Schreibt im Stehen in ein Notizbuch, schaut hoch, denkt nach, schreibt weiter | Aurelia, Edda, Grell, Janko, Jonte, Orlo |
| `Lesen` | 7 s Schleife | Buch | Liest im Stehen, blättert um, murmelt mit | Ferun, Tilda, Wilm |
| `Laterne` | 5 s Schleife | Handlaterne | Nachtwache: hebt die Laterne, leuchtet nach links und rechts | Kolb, Rurik |
| `Rudern` | 3 s Schleife | Ruder | Stakt im Stehen ein Boot: Ruder eintauchen, durchziehen, zurückholen | Faehrmann |
| `Huepfen` | 3 s Schleife | – | Kind hüpft auf der Stelle, klatscht in die Hände | Mieke, Toni |
| `Haschen` | 3 s Schleife | – | Kind lauert geduckt, täuscht links und rechts an, will jemanden fangen | Mieke, Toni |
| `Unterrichten` | 7 s Schleife | – | Lehrkraft erklärt: zeigt zur Tafel hinter sich, zeichnet eine Rune in die Luft, blickt in die Runde | Edda |
| `Zauber_Ueben` | 5 s Schleife | – | Übt eine Fingergeste: Hand hoch, Kreis zeichnen, nichts passiert, schüttelt die Hand aus, noch mal | Aurelia, Bertil, Bo, Janko, Lio, Nele, Tilda |
| `Klatschen` | 3 s Schleife | – | Klatscht begeistert Beifall | Aurelia, Greta, Hannes, Jonte, Lio, Varga |
| `Anfeuern` | 3 s Schleife | – | Reckt die Faust, ruft durch die hohlen Hände, hüpft halb | Bertil, Fenja, Grell, Greta, Hannes, Jonte, Lio |
| `Ducken` | 4 s Schleife | – | Zieht den Kopf ein, Arme schützend über dem Kopf, lugt hervor | Bertil, Hanne, Lio |
| `Schuetzen` | 4 s Schleife | – | Stellt sich breitbeinig schützend vor jemanden, Arme ausgebreitet, weicht einen halben Schritt | Jost |
| `Abwehr` | 4 s Schleife | – | Magierin hält einen Schild: beide Hände vorgestreckt, Finger gespreizt, stemmt sich gegen Druck | Edda |

40 Clips, 16 Werkzeuge: Besen, Buch, Eimer, Flasche, Giesskanne, Hammer, Handlaterne, Kochloeffel, Lappen, Nadel, Notizbuch, Ruder, Schere, Schnitzmesser, Teekanne, Zettel.
