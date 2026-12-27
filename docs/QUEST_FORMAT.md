# Quests, Dialoge, Entscheidungen, Speichern – Format und Regeln (Phase 2)

Neue Quests sind **nur Daten**: eine JSON-Datei + optional SUDS-Dialoge. Kein C++, kein Blueprint.
Nach jeder Änderung: `.\Scripts\Tools\Validate-Data.ps1` (prüft alles und zeigt die Spielzeit).

## 1. Weltstatus (Entscheidungen und Konsequenzen)

`UEwigfelsWorldStateSubsystem` merkt sich drei Arten von Werten (alle Ganzzahlen):

| Bereich | Beispiel | Bereich | Bedeutung |
|---|---|---|---|
| `flag:` | `flag:E1_TrustEdda` | beliebig, 0 = nicht gesetzt | globale Schalter und Zähler (z. B. `NachhallLoad`) |
| `rel:` | `rel:Lio` | −100 … +100 | Beziehung zu einer Figur |
| `rep:` | `rep:Kollegium` | −100 … +100 | Ruf bei einer Fraktion |
| `quest:` | `quest:M101` | nur lesen | Quest-Status: 0 offen, 1 aktiv, 2 fertig, 3 gescheitert |

Ruf-Stufen (GDD §7.1): **Feind** ≤ −60 · **Misstrauisch** −59 … −20 · **Neutral** −19 … 19 · **Geschätzt** 20 … 59 · **Verbündet** ≥ 60.

Alle erlaubten Schlüssel stehen in [`Content/Data/World/WorldState.json`](../Content/Data/World/WorldState.json). Neues Flag = dort eine Zeile eintragen, sonst meldet das Prüfskript einen Tippfehler.

**Bedingungen** (Text): `flag:X` (gesetzt) · `!flag:X` (nicht gesetzt) · `rel:Lio>=30` · `rep:Kollegium>=Geschaetzt` · `quest:M101` (fertig) · `!quest:M101` · `quest:M101=active`. Vergleiche: `>= <= == != > < =`.
**Effekte** (Text): `flag:X=1` (setzen) · `flag:NachhallLoad+5` · `rel:Lio+10` · `rep:Zuenfte-15`.

## 2. Quest-Datei

Ort: `Content/Data/Quests/Akt<N>/<ID>.json`, Dateiname = ID. Beispiele: [M101](../Content/Data/Quests/Akt1/M101.json) (linear), [M110](../Content/Data/Quests/Akt1/M110.json) (Entscheidung mit Verzweigung).

```jsonc
{
  "id": "M110",                    // Pflicht, eindeutig
  "type": "main",                  // main | series | faction | side
  "act": 1, "region": "Nocturna", "giver": "Edda",
  "duration_min": 55,              // Pflicht, für den Spielzeit-Rechner
  "auto_start": true,              // startet von selbst, sobald "requires" passt
  "requires": ["quest:M109"],      // Bedingungen, alle müssen passen
  "title":   { "de": "…", "en": "…" },   // jeder Text braucht de + en
  "summary": { "de": "…", "en": "…" },
  "dialogues": ["D_M110_Edda"],    // .sud-Dateien, die dazugehören (wird geprüft)
  "start_stage": "s1_traum",       // optional, sonst die erste Etappe
  "stages": [
    {
      "id": "s1_traum",
      "text": { "de": "…", "en": "…" },          // steht im Questlog
      "objectives": [
        { "id": "o_schlafen", "kind": "interact", "target": "Bett_Turmzimmer",
          "count": 1, "marker": "Turmzimmer_Bett", "optional": false,
          "text": { "de": "Leg dich schlafen", "en": "Go to sleep" } }
      ],
      "on_complete": ["flag:Nym_Spoke=1"],       // Effekte, wenn alle Pflicht-Ziele erledigt sind
      "next": [                                  // erste passende Regel gewinnt
        { "if": ["flag:E1_TrustEdda"], "stage": "s3a_vertrauen" },
        { "stage": "s3b_verbergen" }             // Regel ohne "if" = Rückfall
      ]                                          // statt "stage": "end": "completed" | "failed"
    }
  ],
  "rewards": { "xp": 400, "gold": 50, "items": ["Ring_Doppelnacht"], "effects": ["rep:Hueter+5"] }
}
```

Ohne `next` endet die Quest nach der Etappe erfolgreich.

**Ziel-Arten (`kind`)** und wer sie meldet:

| kind | target | gemeldet von |
|---|---|---|
| `talk` | NPC-ID (`Edda`) | NPC-Interaktion: `ReportEvent("talk", "Edda")` |
| `dialogue` | Dialog-Name (`D_M101_Lio`) | automatisch, wenn der SUDS-Dialog endet |
| `reach` | Marker-ID | Trigger-Volumen in der Welt |
| `collect` / `defeat` / `interact` / `cast` | Item-, Gegner-, Objekt-, Siegel-ID | Inventar, Kampf, Interaktion, Magie |
| `custom` | frei | eigener Code / Konsole |
| `condition` | Bedingung (`flag:E1_Decided`) | erledigt sich selbst, sobald der Weltstatus passt |

`marker` = Wegpunkt für Kompass und Karte (auf der Karte im Reisebuch und im Kompass zu sehen).

## 3. Dialoge (SUDS)

Ort: `Content/Data/Dialogues/Akt<N>/<Name>.sud` (Text, im Repo). Im Editor importiert SUDS die Datei automatisch als Asset daneben (das Asset bleibt lokal). Sprache des Skripts: Deutsch; Englisch über den Localization Dashboard (SUDS legt dafür eine String Table an).
Grundsyntax: [SUDS-Doku](https://github.com/sinbad/SUDS/blob/master/docs/ScriptReference.md). Beispiele: [D_M101_Lio](../Content/Data/Dialogues/Akt1/D_M101_Lio.sud), [D_M110_Edda](../Content/Data/Dialogues/Akt1/D_M110_Edda.sud).

Verbindung zum Weltstatus (`UEwigfelsDialogueBridge`, hängt automatisch an jedem Dialog, der über `UEwigfelsDialogueBridge::StartDialogue` läuft):

| Im Skript | Wirkung |
|---|---|
| `[if {rel.Lio} >= 30]` · `[if {flag.E1_TrustEdda} > 0]` · `[if {quest.M101} == 2]` | liest den Weltstatus (Flags mit `> 0` prüfen) |
| `[set flag.E1_TrustEdda true]` · `[set rel.Lio {rel.Lio} + 10]` | schreibt in den Weltstatus |
| `[event state `rep:Kollegium+5`]` | Effekt, gleiche Syntax wie im Quest-JSON |
| `[event quest.start `M102`]` · `[event quest.report `talk`, `Edda`]` | Quest starten / Fortschritt melden |
| `[event quest.objective `M101`, `o_lio`]` · `[event quest.stage `M101`, `s2`]` · `[event quest.fail `M101`]` | Ziel abhaken / Etappe setzen / scheitern |
| `[event emotion `angry`]` · `[event camera `closeup`]` | geht an `OnCue` (Mimik, Dialogkamera: Phase 3) |
| `[set global.X …]` | SUDS-eigene globale Variable, wird mitgespeichert |

**Freie Gespräche** (NPC einfach ansprechen, ohne Quest) heißen `D_Schule_<NPC>`, `D_Dorf_<NPC>` oder `D_Welt_<NPC>` und brauchen keine Quest. Aufbau: Begrüßung je nach Fortschritt, dann ein Themen-Menü (`:themen` + `[goto themen]`). Themen, die erst später passen, stehen in einem `[if …]`-Block um die Auswahl (`[if {quest.M108} == 2]` / `* Text` / `[endif]`).

Sprecher-Anzeigenamen im Kopf setzen: `[set SpeakerName.Edda "Magistra Vornholt"]`.

## 4. Speichern und Laden

`UEwigfelsSaveSubsystem` speichert: Weltstatus, Quests (Status, Etappe, Ziel-Fortschritt, verfolgte Quest), globale Dialog-Variablen, Level, Spielerposition und alle Actors mit **`EwigfelsSaveable`**-Komponente.

- Slots: `Slot_1` … (manuell), `Auto_0` … `Auto_2` (Autosave alle 5 min, rotierend), `Quick`. Das Menü liest die Liste aus `GetSlots()`.
- Autosave sperren: `BlockAutosave("Kampf")` … `UnblockAutosave("Kampf")` (Kampf, Dialog, Cutscene).
- Actor speicherbar machen: Komponente **EwigfelsSaveable** hinzufügen, Variablen im Blueprint mit Häkchen **SaveGame** (Details > Advanced). Eingesammelt/zerstört: `DestroyPersistently()`. Optik nach dem Laden anpassen: Event `OnRestored`.
- World Partition: Entladene Actors behalten ihren Zustand, beim Wiedereinladen wird er hergestellt.
- Format-Version: `EwigfelsSave::CurrentVersion`. Bei Änderungen erhöhen und in `Migrate()` nachziehen, damit alte Spielstände weiter laden.

## 5. Konsolenbefehle zum Testen (im Spiel `~`)

```
Ewigfels.State.Dump                      Weltstatus anzeigen
Ewigfels.State.Apply rel:Lio+10          Wert ändern
Ewigfels.State.Check rep:Kollegium>=Geschaetzt
Ewigfels.Quest.List                      alle Quests mit Status
Ewigfels.Quest.Start M110                Quest erzwingen
Ewigfels.Quest.Report talk Edda          Fortschritt melden
Ewigfels.Quest.Reload                    JSONs neu einlesen (ohne Neustart)
Ewigfels.Save Slot_1 / Ewigfels.Load Slot_1 / Ewigfels.Save.List / Ewigfels.Autosave
```

## 6. Noch offen (spätere Phasen)

- XP wird gezählt (`Player_XP`), Stufen gibt es noch nicht. Kronen und Gegenstände landen in der Tasche (`UEwigfelsInventorySubsystem`); jede Id aus `rewards.items` braucht einen Eintrag in `Content/Data/Items/Gegenstaende.json` (prüft `validate_data.py`).
- Dialog-Kamera und Mimik über `OnCue` (Phase 3).
- Quest-Texte kommen zurzeit direkt aus dem JSON (Sprache beim Laden). Später per Python-Skript in String Tables überführen, damit der Sprachwechsel im laufenden Spiel klappt.

## 7. Missions-Welten (`Content/Data/World/Missionen/<ID>.json`)

Die Quest sagt WAS, diese Datei sagt WO. Der Server baut je Etappe auf, was in `stages` steht (fehlt `stages`: immer). Orte in cm, Drehung `rot` = [Pitch, Yaw, Roll]. `validate_data.py` prüft, ob jedes Ziel in seiner Etappe erfüllbar ist.
M101 schreibt `anfang_welt.py` (nur Steg und Bootsfahrt: `prolog_welt.py`), **M102 und M103 ganz `schule_welt.py`: dort ändern, nicht in der JSON.** Vorschau ohne Unreal: `Scripts/Blender/mission_vorschau.py`.

| Liste | Felder |
|---|---|
| `stages` | `id`, `spawn` + `yaw` (setzt die Spieler hierhin), `say`, `checkpoint` (spawn gilt nur nach Niederlage oder Laden), `hour` (Licht dieser Uhrzeit aus `Himmel.json`, fehlt = Licht der Karte), `figure` (`Kind` = Kinderfigur, `Wald` = Teenager in Waldkleidung, fehlt = eigene), `magic` (`false` = eigene Zauber gesperrt, nur Risse), `delay` (s Nachwirken der Etappe davor), `fog`, `rescue_z`, `ground` |
| `npcs` | `id` (Wegpunkt `NPC_<id>`), `name`, `dialogue`, `after`, `loc`, `yaw`, `height`, `look` oder `mesh` + `motion` (Figur aus einem Modell), `path` + `walk_speed` (führt den Spieler, mit `loop: true` spaziert sie im Kreis), `role` + `voice` (§9), `routine` (§11) |
| `props` | `id`, `kind`, `report` + `target` (Quest-Ziel), `marker`, `prompt`, `spots`, `steps`, `says`, `mesh`, `yaw`, `flame_height`, `strokes` (vorher Rune mit so vielen Strichen nachzeichnen), `after`, `puzzle` + `links` + `lit` |
| `puzzles` | `id`, `report` + `target`, `seconds` (Zeit ab dem ersten Licht), `fail`, `solved`, `hint` (nach zwei Fehlversuchen). Zählt als EIN Ziel, wenn alle Dinge mit diesem `puzzle` zugleich brennen |
| `zones` | `target`, `loc`, `radius` für `reach`-Ziele, `after` |
| `enemies` | `creature`, `loc`, `wave` (0, 1, 2 …: nächste Welle, wenn die vorige besiegt ist), `after`, `until` + `respawn` (kommt nach so vielen Sekunden wieder, bis das Ziel `until` geschafft ist), `ward` (farbiger Schild: `kraft` violett, `kontrolle` gelb, `schaden` rot; nur ein Zauber dieser Farbe bricht ihn) |
| `scenery` | `mesh` oder `shape`, `loc`, `rot`, `scale`, `collision`, `shadow`; Bewegung: `circle` [Radius x, Radius y, Sekunden], `phase` 0–1, `bob` cm, `spin` Grad/s |
| `lights` | `loc`, `color`, `lumens`, `radius`, `rot` + `cone` (Strahler), `shadow`, `haze` |

- **`if`** in allen Listen außer `stages`: Bedingung wie in §1, z. B. `flag:Tower_Moosgrund`. Geprüft beim Betreten der Etappe.
- **Arten von `props`:** `moth` (flattert von spot zu spot), `lantern` (anschnippen, brennt), `item` (mitnehmen, verschwindet), `runes` (Platten `spots` in Reihenfolge ablaufen, `wrong` = falsche, `plates` = Zeichen je Platte), `runner` (läuft mit `speed` durch die `spots`, fliegt gefangen nach `home`).
- **`after`:** erscheint erst, wenn dieses Ziel derselben Etappe geschafft ist (bei `npcs`: erst dann ansprechbar).
- **`links`:** Lichter, die beim Berühren mit umschalten; `lit`: brennt am Anfang. Ob es lösbar ist, rechnet `validate_data.py` nach.
- **`runes`:** `beat` = Sekunden je gezeigtem Zeichen (kleiner = schwerer), `fakes` = falsche Platten zucken rot.
- **`rift`:** Riss, den nur die Spielfigur sieht. Berühren wirkt `spell` (`ur_riss`), danach `recharge` Sekunden Pause. Die ersten `fizzles` Griffe versagen (der Riss flackert hart). `says[n]` gehört zum n-ten Griff.
- Perfekte Parade des Spielers meldet `custom Reinklang_Erfolg`.

## 8. Regeln für jede Mission (Entscheidung des Nutzers, 27.12.2026: „Es soll ein Actionspiel sein“)

Gilt für alle Haupt- und Nebenmissionen, auch für schon geschriebene, sobald sie eine Missions-Welt bekommen.

1. **Alle zwei bis drei Minuten passiert etwas:** Kampf, Flucht, Hinterhalt oder Zeitdruck. Ruhige Etappen sind Pausen dazwischen, nie zwei hintereinander.
2. **Nie nur einsammeln.** Lichter, Kräuter, Briefe nur mit Zeitdruck, Gegnern oder einer Fähigkeit. „Geh hin, drück E, dreimal“ ist verboten.
3. **Rätsel sind kurz (unter zwei Minuten) und laufen unter Druck.** Nach zwei Fehlversuchen kommt ein Tipp.
4. **Kämpfe mischen:** mindestens zwei Gegnerarten mit verschiedenem Verhalten (Nahkampf, Werfer, Beschwörer) und mindestens zwei Wellen oder eine Bedingung (Schalen anzünden, jemanden schützen, entkommen).
5. **Jede Hauptmission endet mit einem Höhepunkt:** Endgegner mit Phasen, Flucht oder Entscheidung. Nebenmissionen dürfen kleiner enden, aber nicht mit einem Gespräch allein.
6. **Kraft und Kontrolle:** Der Riss kommt in jeder Hauptmission höchstens zwei- bis dreimal vor. Ob er versagt, steht fest und ist am Flackern zu sehen, nie Zufall.
7. **Fair bleiben:** Vor jedem Endgegner ein `checkpoint`, Angriffe sind sichtbar angekündigt, Zeitlimits lassen beim zweiten Versuch Luft.
8. **Gespräche höchstens zehn Zeilen am Stück** und immer mit einem Witz, einer Entscheidung oder einer neuen Gefahr.
9. **Eigenständig:** nichts, was nach einer fremden Zauberschule klingt (kein Hut, der auswählt, kein Auserwählter mit Narbe, kein Stab). Hier wählt der Spieler, und Magie kommt aus den Fingern.
10. **Ein Zauber reicht nie:** Jeder größere Kampf hat Gegner mit mindestens zwei Schildfarben (`ward`) oder einen Schildträger. Endgegner wechseln die Farbe je Phase. Nur Farben, für die man schon einen Zauber gelernt hat (§10).
11. **Mehrere Ziele zugleich:** Mindestens eine Etappe je Hauptmission verlangt zwei Dinge gleichzeitig (kämpfen und Lichter halten).
12. **Freiwillig und schwer:** Jede Hauptmission hat ein bis drei Ziele mit `"optional": true` und `gold` (Kronen, sofort beim Schaffen). Sie laufen parallel und verfallen am Ende der Etappe. Freiwillige Gegner in die letzte Welle legen, sonst halten sie die nächste auf.
13. **Alte Spielstände:** Etappen-Kennungen nie löschen oder umbenennen, nur neue dazwischensetzen. Ändert ein Ziel seine Bedeutung, bekommt es eine neue `id`.
14. **Niemand steht herum:** Jede Figur bekommt einen `routine` (§11), auch Zuschauer im Kampf.

## 9. Kurze Sätze und Stimmen (`Content/Data/World/Gerede.json`)

Jede Figur ist ansprechbar. Hat sie kein offenes Gespräch (`dialogue`), grüßt die Spielfigur, die Person bleibt stehen, dreht sich um und sagt einen kurzen Satz: erst Tipps zur Aufgabe, dann Geplauder, nichts doppelt, bis alles dran war. Neue Figur ohne Satz: `validate_data.py` warnt.

| Feld | Bedeutung |
|---|---|
| `id` | feste Kennung, **nie ändern**: so heißt die Tonaufnahme |
| `kind` | Leute: `tip`, `talk`, `bump` (angerempelt), `shop` (am Stand), `scene` (§11). Spielfigur: `hero_greet`, `hero_stage` (Etappe beginnt), `hero_done` (Ziel `objective` geschafft), `hero_fight`, `hero_kill`, `hero_won`, `hero_low` (wenig Leben), `hero_rift`, `hero_fizzle` |
| `who` | Figuren-ID oder Rolle (`buerger`, `kind`, `wache`, `schueler`, `hausmeister`; Feld `role` der Figur) |
| `where` | Karte (`L_Kesselbrunn`), Mission (`M101`) oder Etappe (`M101/s4_tor`). Fehlt = überall. Bei Rufen der Spielfigur schlägt der genauere Ort den allgemeinen |
| `objective` | `tip`: nur solange dieses Ziel offen ist |
| `time` | `day` oder `night` |
| `text`, `hero` | Satz und wahlweise Antwort der Spielfigur, DE + EN, höchstens 80 Zeichen |

- Bewohner von Kesselbrunn und Hof: `Scripts/Tools/bewohner_welt.py` (schreibt `Laeden.json`, dort ändern).
- **Stimmen:** Eine Aufnahme `/Game/Audio/Stimmen/<de|en>/<Kennung>` wird von selbst abgespielt, fehlt sie, bleibt der Untertitel. Zusatz `_f`, `_m`, `_kind` für verschiedene Stimmen desselben Satzes. Antwort der Spielfigur: `<id>_A`. Dialogzeilen: `<Sprecher>_<8 Stellen MD5 des deutschen Satzes>`; wird ein Satz geändert, braucht er eine neue Aufnahme. Liste aller Sätze: `python Scripts/Tools/stimmen_liste.py [--nur M101 M102 M103]`.
- In Gesprächen spricht die Spielfigur gewählte Antworten aus (Antworten in Klammern bleiben stumm) und hat eigene Zeilen (`Player: …`, Kopf `[set SpeakerName.Player "Du"]`).
- Anrempeln: `AEwigfelsStoryNPC::Say("bump", Spieler)` auf dem Server aufrufen, die Figur hält kurz an und beschwert sich.

## 10. Zauber lernen (`Content/Data/World/Zauber_Lernen.json`)

Je Zauber ein Eintrag: `spell`, `quest`, `stage` (kann ihn ab dieser Etappe, fehlt = nach Abschluss der Quest), `who` („von Lio“, steht in der Einblendung). Die Reihenfolge ist die Reihenfolge der Plätze in der Leiste.

- Was die Figur kann, folgt aus dem Stand der Quests und wird nicht gespeichert (`EwigfelsSpellLessons`), alte Spielstände brauchen darum nichts. Eine spätere Hauptmission schließt alle früheren ein.
- Ohne Geschichte (Übungshof, Werkzeug-Läufe) sind alle Zauber frei.
- Neuer spielbarer Zauber = neuer Eintrag hier. `validate_data.py` meldet fehlende und jeden Gegner, dessen Schildfarbe (auch in Phasen und bei gerufenen Helfern) noch keiner brechen kann.
- Schildträger brauchen keinen Kraftzauber, sie lassen sich umlaufen.

## 11. Tagesablauf (`routine`)

Liste von Aufgaben bei jeder Figur (Missionen und `Laeden.json`). Sie arbeitet sie der Reihe nach ab und fängt dann von vorn an; `path` in der Figur selbst (führen) kommt vorher.

| Feld | Bedeutung |
|---|---|
| `do` | Tätigkeit aus `Taetigkeiten.json`, oder `Zuhause`: verschwindet im Haus, bis die Tageszeit vorbei ist (nie vor den Augen des Spielers) |
| `path` | Weg dorthin ab der vorigen Aufgabe, letzter Punkt = Platz. Fehlt = bleibt stehen, wo sie ist |
| `yaw`, `seconds` | Blick dort, Dauer [von, bis] |
| `time` | `day` oder `night`, sonst geht sie hier nur vorbei |
| `with` | trifft sich hier mit dieser Person (höchstens 350 cm entfernt), wartet bis 45 s auf sie |
| `scene` | kleines Gespräch mit `with`: Sätze aus `Gerede.json` mit `kind: "scene"` und derselben `scene`, je Satz eine Person in `who`. Läuft, wenn der Spieler in Hörweite ist, höchstens alle vier Minuten |

- Schreiben: Dorf und Hof `bewohner_welt.py` (sucht die Wege selbst), Schule `schule_welt.py` (`arbeit=`), M101 `anfang_welt.py`.
- **Neue Tätigkeit:** Zeile in `Scripts/Tools/ablauf.py`, dann `python Scripts/Tools/ablauf.py`. Das schreibt `Taetigkeiten.json` und die Bestellliste für Animationen `docs/BEWEGUNGEN_LEUTE.md`. Fehlt der Clip noch, steht die Figur dort ruhig.
- Händler lassen die Arbeit ruhen, wenn jemand an den Stand kommt; wer ein offenes Gespräch hat, wartet auf den Spieler.
