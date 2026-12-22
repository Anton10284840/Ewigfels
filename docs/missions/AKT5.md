# Akt 5 – Nachbild (Jahr 5, Herbst 816 bis Sommer 817)

Frage des Akts: **Was mache ich mit der Macht?** · Gefühl: Abschied, Mut, Zusammenhalt, und am Ende die Wahl, die allein der Spieler trifft.
Neue Region: **Das Nachbild** (eigene Ebene: entsättigt, Licht von unten, Ton läuft rückwärts, schwebende Trümmer). Rückkehr nach **Brandheim**.
Alle Verbündeten, die noch leben und dem Spieler vertrauen, tauchen auf. Wer fehlt, fehlt sichtbar (leerer Platz am Lagerfeuer).

| ID | Mission | Dauer | Ort | Kampf | Besonderheit |
|---|---|---|---|---|---|
| M501 | Rückkehr nach Brandheim | 50 min | Brandheim | Blasslinge | Lagerfeuer mit allen |
| M502 | In das Nachbild 🎬 | 50 min | Nachbild | Leerkreis | neue Gesetze |
| M503 | Die verlorenen Kael | 55 min | Nachbild, Echo-Vor-Kael | Prüfungen | Kael helfen |
| M504 | Das Haus, das es nicht gibt | 45 min | Nachbild-Brandheim | – | Eltern |
| M505 | Nymrael ⚖ | 45 min | Nyms Kammer | – | Entscheidung 6 |
| M506 | Die gefangenen Schüler | 55 min | schwebendes Brandheim | Stille Hand | Befreiung |
| M507 | Der Kreis der Stillen Hand | 60 min | Aurenburg + Brandheim | Großschlacht | Verbündete |
| M508 | Der Lichtlose | 60 min | Aurenburg-Glockenturm, Nachbild | Endboss | 3 Phasen |
| M509 | Die Grundrune 🎬 | 30 min | Nachbild | – | Ende wählen |
| M510 | Epilog: Das nächste Jahr | 40 min | Nocturna | – | Abschlussfeier |

---

## M501 – Rückkehr nach Brandheim

**Ziel:** Alle zusammenholen. Die letzte ruhige Nacht.

**Ablauf**
1. **Aufbruch:** Der Spieler wählt, wer mitkommt. Pflicht: niemand. Möglich (wenn am Leben und mit genug Beziehung): Lio, Mara (`E3_MaraRedeemed`), Aurelia, Fink (`E5_Uprising`), Edda (nicht bei `E5_Negotiate`, da verhaftet, dann kommt sie mit Ausbruch durch Aurelia), Quendel (`E2_KeyKeepers`), Nell, Corvin (`flag:Corvin_Spared`), Ambros (bleibt am Rand der Sperrzone).
2. **Brandheim** ist dunkler als in Akt 3. Die Farbe ist aus einem Kilometer Umkreis verschwunden. Die Stille Hand hat die Stadt zu einem Runenlichtkörper umgebaut (Bannleuchten aus Aurenburg, gestohlene Kollegiumsglocken, ggf. die Lichtkrone).
3. **Lager am Stadtrand:** Aufklärung mit Seelenecho, Blasslinge fernhalten.
4. **Die Lagerfeuer-Szene** (Herz der Mission): Alle Verbündeten sitzen am Feuer. Jeder bekommt ein letztes Gespräch (Liste unten). Lio spielt Mundharmonika, Ambros (falls da) Bandoneon, der Spieler kann mit dem Akkordeon-Motiv einsetzen. **Die Lieder aller Freunde verschmelzen zum Schlummerlicht.**
5. **Leere Plätze:** Wer tot ist, hat einen Stein am Feuer mit seinem Erinnerungsstück (Grells Handschuh, Saphiras Feder, Lios Netzknoten).

**Lagerfeuer-Gespräche:** Lio (Zukunft, Mara, „Wenn du bleibst, bleib ich auch“) · Mara (Schuld, die Fischer, „Ich habe ihn Vater genannt“) · Aurelia (wer sie ohne Namen ist) · Fink (Gedicht, schlecht, rührend) · Edda (Vergebung annehmen oder nicht) · Quendel (Kael-Lied, sie lehrt die erste Strophe für M503) · Nell (ihr Bruder, gefunden oder nicht) · Corvin (bereut, bittet um nichts).
**Gegner:** Blasslinge, Echohunde.
**Dialoge:** D_M501_Lagerfeuer (eine Datei, Verzweigungen pro Figur).
**Belohnung:** 800 EP, `flag:Ally_<Name>=1` pro Begleiter (bestimmt M507).

## M502 – In das Nachbild 🎬

**Ziel:** Eine neue Welt mit neuen Regeln. Schaurig schön.

**Ablauf**
1. **Der Übergang:** Quendel (oder Nym-Echo) singt den Weg frei, der Spieler spielt die Ur-Rune bewusst. Die Welt kippt: Licht kommt von unten, Schatten sind hell, Ton läuft rückwärts.
2. **Neue Gesetze (Tutorial ohne Text):**
   - Siegel leuchten rückwärts und wirken umgekehrt: *Funkenschnipp* macht kalt, *Runenschild* zieht an statt abzuwehren. Nur Glanz-Siegel und die Ur-Rune funktionieren normal.
   - Was man ungeschehen macht, kommt hier zurück: Zerstörte Brücken in der Welt sind hier heil.
   - Der Spieler sieht sein eigenes Nachbild-Schatten, der Bewegungen um eine Sekunde verzögert nachmacht (Rätsel: Schatten auf Platten stellen).
3. **Schwebende Trümmer:** Häuser aus Brandheim, Kael-Tempel, verlorene Schiffe, Ollendorfs Hut von 790.
4. **Leerkreis:** Schwarm aus verlorenen Stimmen, der Siegel verschluckt. Kampf nur mit Glanz-Siegel und Rückschein.

**Gegner:** Leerkreis, Blasslinge, Splitterwandler.
**Rätsel:** Schatten-Platten, rückwärts leuchtende Siegel nutzen.
**Cutscenes:** Übergang (60 s).
**Belohnung:** 800 EP, Nachbild-Karte.

## M503 – Die verlorenen Kael

**Ziel:** Die alte Zivilisation als Menschen kennenlernen. Hilfe verdienen.

**Ablauf**
1. **Echo-Vor-Kael:** Die Kael leben hier als Echos, wiederholen seit 2000 Jahren ihren letzten Tag.
2. **Drei Prüfungen** der Kael-Älteren (je ein Siegel der Kael: Kreis, Stille, Erinnerung):
   - **Kreis:** ein Koop-Siegel mit Verbündeten wirken (allein: mit Kael-Echos als Partner).
   - **Stille:** eine ganze Straße durchqueren, ohne einen Ton zu machen, während die Echos um Hilfe rufen.
   - **Erinnerung:** ein Kael-Kind findet seine Mutter nicht. Der Spieler hilft mit Seelenecho. (Spiegelt Nymraels Verlust.)
3. **Die Kael-Strophe:** Wer alle Prüfungen besteht und Quendels Strophe kennt (oder die Questreihe „Stimmen aus Stein“ abgeschlossen hat), lernt die **zweite Strophe der Grundrune**. Ohne sie ist Ende A nicht möglich.
4. Die Kael versprechen, im Finale zu singen.

**Gegner:** Prüfungs-Echos (nicht tödlich), Splitterwandler.
**Dialoge:** D_M503_KaelAeltester.
**Belohnung:** 800 EP, `flag:Kael_Song=1` (wenn bestanden), Kodex „Die Kael“ vollständig.

## M504 – Das Haus, das es nicht gibt

**Ziel:** Die emotionalste Szene des Spiels. Kein Kampf, nur Erinnerung.

**Ablauf**
1. **Nachbild-Brandheim:** Hier steht die Stadt in Farbe, am letzten Abend, eingefroren. Die Werkstatt aus M301 ist offen.
2. **Die Eltern:** Zwei Echos von Instrumentenbauern, **Jorin und Elise** (Nachname = vom Spieler im Editor wählbar, Standard „Harlander“). Sie bauen am Bandoneon. Sie sehen den Spieler nicht, sie sehen das Kind in der Wiege.
3. **Interaktion:** Der Spieler kann durch die Werkstatt gehen, Dinge berühren (jedes Ding = eine kurze Erinnerung: wie sie sich kennengelernt haben, Streit über den Namen des Kindes, das Lied).
4. **Das Schlummerlicht:** Die Mutter singt es, ganz, zum ersten Mal mit allen Strophen. Der Spieler kann mitsummen (Eingabe, kein Zwang).
5. **Der Moment:** Für einen Herzschlag sieht die Mutter auf, direkt zum Spieler, und lächelt. Niemand weiß, ob sie ihn sieht. Dann die Ur-Rune, die Farbe läuft aus.
6. Der Spieler steht mit dem fertigen Lied in der Werkstatt. Ambros' Brandheim-Quarz am Finger leuchtet in der Farbe seiner Magie.

**Gegner:** keine.
**Dialoge:** D_M504_Eltern (Echos, keine Wahl), D_M504_Begleiter (wer mitkommt, wartet draußen und sagt danach ein Wort).
**Belohnung:** 600 EP, Schlummerlicht komplett (wird zur Finale-Siegel *Grundrune*-Vorstufe), `flag:Heard_Lullaby=1`.

## M505 – Nymrael ⚖

**Ziel:** Die letzte große Entscheidung vor dem Finale. Mitleid gegen Sicherheit.

**Ablauf**
1. **Nyms Kammer:** Ein umgedrehter Turm, in dem Nym seit 2000 Jahren gefangen ist. Ihre Fesseln sind Runen, die sie selbst gezeichnet hat.
2. **Nym ohne Maske:** Sie gibt alles zu, ohne Ausreden. Sie hat Brandheim nicht verursacht, aber das Zeichen zum Kind gelenkt. Sie will zurück in die Welt, alt werden, sterben dürfen.
3. **Die Wahl hängt am Finale:** Wird sie befreit, bleibt das Nachbild offen (sie ist der Riegel). Wird sie gebunden, wird sie zum Schloss, mit dem man das Nachbild verschließen kann, und verlischt dabei.
4. **Entscheidung 6:**
   - `E6_FreeNym`: Der Spieler löst die Runen. Nym fällt zum ersten Mal auf den Boden, statt zu schweben, und lacht. Sie kämpft im Finale mit. Ende D möglich, Ende A schwieriger (braucht hohe Nym-Beziehung).
   - `E6_BindNym`: Der Spieler prägt ihre Runen zu einem Schloss. Nym nickt. „Das ist gerecht.“ Sie verlischt langsam bis M509. Ende A leichter möglich.

**Dialoge:** D_M505_Nym (lang, ruhig).
**Belohnung:** 600 EP, Flags E6.

## M506 – Die gefangenen Schüler

**Ziel:** Rettungsmission mit Zeitdruck. Für die Kinder, die man kennt.

**Ablauf**
1. **Schwebendes Brandheim:** Die Stille Hand hat Teile der Stadt zwischen Welt und Nachbild gehoben. Plattformen, Ketten, Glocken.
2. **Zwölf Schüler** in Pulsstein-Käfigen auf verschiedenen Inseln. Jeder Käfig ein kleines Rätsel (Pulsstein im richtigen Moment zerschlagen, Ketten mit Leichtschein lösen, Wachen synchron ausschalten).
3. Wer gerettet ist, hilft: Wim baut mit *Wachsschein* Brücken, Panki repariert mit Bastelsiegeln eine Gondel, Mirela findet mit Lichtspurenn versteckte Wege.
4. **Zeitdruck:** Die Glocken der Stillen Hand prägen sich ein (Zeichen wird heller). Wer zu langsam ist, rettet nicht alle (fehlende Schüler kommen im Epilog nicht vor, aber niemand stirbt: Sie werden in M508 befreit, wenn der Lichtlose fällt).

**Gegner:** Novizen, Löscher, Dirigentenwachen, Splitterwandler.
**Rätsel:** 12 Käfige.
**Belohnung:** 900 EP, `flag:Students_Saved` (Anzahl 0–12).

## M507 – Der Kreis der Stillen Hand

**Ziel:** Die große Schlacht. Jede Entscheidung des Spiels zahlt sich aus.

**Ablauf**
1. **Zwei Schauplätze gleichzeitig:** Die Stille Hand marschiert auf Aurenburg (der Lichtlose will die Bannleuchten der Hauptstadt als zweiten Runenlichtkörper), während der Spieler in Brandheim die Haupt-Runenlichtglocke angreift.
2. **Verbündete erscheinen** (je nach Flags): Hüter über das Moor (`E2_KeyKeepers`), Ediktwachen unter Aurelia (`E5_Negotiate`) oder Graue Finken (`E5_Uprising`), Zünfte mit Nell, Mara mit abtrünnigen Novizen (`E3_MaraRedeemed`), die Stillen Wächter aus Nocturna, Kreaturen aus dem Schutzgebiet (Questreihe „Arche“), Kael-Echos (`flag:Kael_Song`), Nym (`E6_FreeNym`).
3. **Spielerisch:** Zwischen drei Fronten wechseln (Sturmschwinge), jede Front braucht Hilfe. Mehr Verbündete = mehr Fronten halten sich allein.
4. **Schatten-Kreis:** Hundert Schatten der Stillen Hand zeichnen gemeinsam ein Verstummen-Feld, das langsam alle Siegel löscht. Der Spieler muss die vier Kreisführer ausschalten.
5. **Ende:** Die Runenlichtglocke in Brandheim zerbricht. Aber der Lichtlose ist schon in Aurenburg, auf dem Glockenturm.

**Gegner:** alle Stille-Hand-Typen, Leerkreis.
**Belohnung:** 1000 EP.

## M508 – Der Lichtlose

**Ziel:** Endboss. Ein Kampf gegen einen Menschen, der in vielem recht hat.

**Ablauf**
1. **Aurenburg-Glockenturm, Doppelnacht.** Unter dem Turm kämpfen die Verbündeten.
2. **Story-Boss: Der Lichtlose** (Details: [BOSSE.md](BOSSE.md#5-der-dirigent-theodric-vaal-akt-5)). Phase 1 und 2 auf dem Turm. Am Ende von Phase 2 spielt er die Ur-Rune mit allen Bannleuchten. Der Turm, die Stadt, der Himmel werden farblos.
3. **Phase 3 im Nachbild:** Spieler und Lichtlose fallen ins Nachbild, auf eine Insel aus Brandheim. Hier spielt er nicht mehr gegen den Spieler, sondern um ihn herum: Er versucht, den Spieler als Saite zu benutzen.
4. **Gegengefüge:** Das Schlummerlicht (Brandheim-Quarz) gegen die Ur-Rune des Lichtlosen. Jeder Verbündete, der am Lagerfeuer war, gibt eine Stimme dazu (sichtbar: ihre Farben in der Zeichenfolge).
5. **Der Lichtlose bricht:** Sein Glasquarz zerspringt. Die Stimmen seiner Familie sind frei, sie leuchten einen Moment über dem Nachbild. Er sitzt still.
6. **Wahl in Dialog:** Den Lichtlosen verschonen (`flag:Vaal_Spared`) oder nicht. Nur verschonen öffnet die Szene, in der er im Ende A in Stille lebt.

**Belohnung:** 2000 EP.

## M509 – Die Grundrune 🎬

**Ziel:** Das Ende wählen. Spielerisch, nicht als Menü.

**Ablauf**
1. Der Spieler steht im Zentrum des Nachbilds, die Ur-Rune liegt in seinen Händen. Alle sieben großen Aderknoten (Aderkarte aus M401) sind hörbar.
2. **Die Wahl ist ein Siegel:** Der Spieler wählt, **was er spielt**. Verfügbar ist nur, was die Bedingungen erlauben (siehe STORY_BIBLE §9):

| Ende | Was der Spieler spielt | Bedingungen |
|---|---|---|
| **A: Neue Prägung** | Ur-Rune + Schlummerlicht + Kael-Siegel an allen Aderknoten | NachbildLoad < 50, mind. 2 Fraktionen ≥ Geschätzt, `Has_AderMap`, `Kael_Song`, und `E6_BindNym` oder `rel:Nym>=60` |
| **B: Die Stille** | Den Ur-Rune des Lichtlosen zu Ende | immer möglich (Dialogoption „Er hatte recht“), automatisch wenn zu wenige Verbündete (< 2 Ally-Flags) |
| **C: Die Erste Rune** | Ur-Rune für sich selbst, die Welt nach eigenem Willen | NachbildLoad > 75 |
| **D: Das Opfer** | Ur-Rune nach innen, im Nachbild bleiben und von innen verschließen | `E6_FreeNym` und (`rel:Lio>=60` oder `rel:Aurelia>=60`); bei Werten ≥ 80 bietet sich Lio/Aurelia an, an Stelle des Spielers zu bleiben (wählbar) |

3. **Cutscene je Ende** (90–120 s), dann Epilog.

## M510 – Epilog: Das nächste Jahr

**Ziel:** Abschied, Lohn, Ausblick. Der Spieler soll lächeln oder weinen, am besten beides.

**Ablauf**
1. **Rückkehr nach Nocturna** (in Ende D: die Freunde kehren zurück, der Spieler sieht es als Echo).
2. **Abschlussfeier** in der Großen Halle (Zustand je nach E4 und Ende): Zeugnisse, Varga oder Edda oder Ollendorf hält die Rede, Kessel Klaus pfeift die Hymne, die Lichtkrone läutet von selbst (wenn vorhanden). Ambros spielt das Schlummerlicht auf dem fertigen Bandoneon der Eltern.
3. **Freies Spiel:** Der Spieler kann durch die Akademie gehen und mit allen reden, jeder hat einen Abschiedssatz.
4. **Epilog-Bausteine** (STORY_BIBLE §9), je 20–40 s Standbild + Erzählerstimme. Reihenfolge: Nocturna → Lio & Mara → Aurelia → Edda → Graumoor → Aurenburg → Hüter → Zünfte → Schutzgebiet → Turnier → Tiedmar → Kael.
5. **Letztes Bild:** Ein neues Boot im Nebel über den Ilsensee. Ein Kind sitzt darin. Der Spieler (in A, B, C) steht als Lehrkraft auf dem Steg und sagt: „Du bist spät. Wie immer.“ (Spiegel zu M101.)
6. **Nach dem Abspann:** Freie Welt bleibt spielbar (außer Ende B: Magie bleibt aus, man kann nur noch spazieren, schwimmen, reiten).

**Belohnung:** Titel nach Ende, Neues Spiel+ (Siegel und Kosmetik bleiben).
