# Steuerung (Controller und Maus/Tastatur gleichwertig)

Die Anzeige wechselt die Tasten-Symbole automatisch auf das zuletzt benutzte Gerät
(`AEwigfelsCharacter::IsUsingGamepad`, erkannt über jede Taste, Maus-Bewegung und Sticks).

| Aktion | Controller | Maus/Tastatur |
|---|---|---|
| Laufen / Sprinten | linker Stick / L3 | WASD / Shift |
| Springen / Ausweichen | A / B | Leertaste / C (Alt) |
| Funkenstoß (Basis, 3er-Kette) | RT | linke Maus |
| Schild (kurz vor Treffer = Reinschein-Konter) | LT halten | rechte Maus halten |
| **Siegel 1–6 des aktiven Sets** | RB halten + Y / B / A / X / RT / LT | 1 / 2 / 3 / 4 / 5 / 6 |
| **Zauber-Set wechseln** (4 Sets) | Steuerkreuz oben / rechts / unten / links = Set 1–4 | F1–F4 oder Mausrad |
| **Zauberbuch** (4 Sets aus allen gelernten belegen) | Menü-Taste | B |
| Ziel aufschalten | R3 | Tab oder Mausrad-Klick |
| Ziel wechseln (aufgeschaltet) | LB oder rechten Stick zur Seite schnippen | Maus ruckartig zur Seite |
| Sprechen / Dialog weiter | X | E |
| **Reisebuch** (Aufträge und Karte, hält das Spiel an) | View | J = Aufträge, M = Karte |
| Steuerung anzeigen | View, dann Y | H |
| Pausenmenü (Einstellungen, Startbildschirm, Beenden) | View, dann Menü-Taste | Esc |

Raute unten: Plätze 1–6 um den Mittelpunkt (1 oben, 2 rechts, 3 unten, 4 links, 5 über RT, 6 über LT) – genau wie Y/B/A/X/RT/LT und das Steuerkreuz.
Abklingzeit = leuchtender Ring um die Kugel, der sich bis „bereit“ füllt. Die sechs Perlen in der Mitte zeigen das aktive Set.
Am Controller leuchtet die Raute, solange RB gehalten wird; dann wirken Y/B/A/X/RT/LT statt Springen/Ausweichen/Sprechen.

## Warnsymbol
Holt ein Gegner gegen dich aus, erscheint über deinem Kopf ein Symbol mit Ring, der sich bis zum Schlag füllt.
- **Orange „!“** = blockbar → Schild (darunter die passende Taste).
- **Rot „!!“** = nicht blockbar → ausweichen.
- Mehrere Angriffe gleichzeitig: „x2“ daneben und kurze Zeitlupe (nur Einzelspiel).
Schild und Ausweichen gehen immer, auch mitten im Zaubern (das Siegel wird abgebrochen).
Der Schild ist ein blaues Licht-Sechseck vor dir, gespannt aus der linken Hand; er blitzt bei jedem Block auf, bei der Parade hell.
Ausweichen: immer eine Rolle in Laufrichtung (ohne Richtung: nach vorn), Figur dreht sich dafür hin. Animation: `/Game/Animations/Combat/AM_Rolle_Vor`; fehlt sie, dreht sich der Körper selbst.

Kamera kreist frei um die Figur, sie dreht sich nur beim Laufen, Zaubern und mit Schild. Soll sie sich beim Umsehen immer mitdrehen: `bTurnWithCamera` an der Figur. Zauber mit Ziel treffen immer: Geschosse biegen ein, Strahl und Kegel reichen bis zum Ziel.

## Kombo und Finisher
Rechts zählt die Kombo jeden Treffer. Wirst du ungeblockt getroffen oder triffst 3 Sekunden nichts, endet sie.
Ab 10 / 25 / 50 Treffern steigt die Stufe (Wirbel x1,5 / Sturm x2 / Entfesselt x3) und die Finisher-Leiste lädt schneller.
Die Leiste sind 3 Bogen-Segmente oben am Lebens-Amulett; Treffer, Siege und perfekte Paraden laden sie.

Finisher: **G** / Controller **Y**, sobald ein Segment voll ist (verbraucht alle vollen Segmente). Zauber-Kombo: Gegner, den ein anderes Siegel hochhält, nimmt ×1,5 Schaden, Gegner in der Luft ×1,25.

## Farbschilde, Turmschild, Jonglieren, Werfen
Jedes Siegel hat eine Art, zu sehen am Rand der Kugel: **gelb = Kontrolle**, **violett = Kraft**, **rot = Schaden**. Der Konter und der Finisher brechen alles.
- **Farbschild:** leuchtende Hülle um den Gegner. Nur ein Siegel derselben Farbe bricht sie, alles andere prallt ab („Braucht Kraft!“). Bricht sie, taumelt er kurz.
- **Turmschild (Schildträger):** schützt nur nach vorn. Kraft reißt ihn weg, nach 7 Sekunden hat er ihn wieder. Oder von hinten treffen; beim Ausholen ist die Deckung offen.
- **Jonglieren:** Gegner in die Luft bringen, dann mit Grundangriffen und Schadenssiegel oben halten (bis zu 9 Treffer). Kraft schleudert ihn weg; gegen Wände und andere Gegner tut es extra weh.
- **Werfen:** Zugstrahl auf ein Fass oder eine Kiste: schwebt neben dir, der nächste Angriff wirft es. Windstoß, Hammerglanz und andere Kraftsiegel schleudern es sofort. Zählt als Kraft.
Daten: `"category"` in `Content/Data/Spells`, `guard`/`ward` in `Content/Data/Creatures`, `Content/Data/World/Wurfobjekte.json`, Wellen mit Farbschild als `"Novize@kraft"` in der Testarena. Bildtest: `Ewigfels.Test.Kampf`.

## Zauberbuch
Ganz oben 4 Set-Reiter (wechseln: LB/RB, Q/E, F1–F4 oder anklicken), darunter die 6 Plätze des Sets,
unten alle gelernten Siegel als große Karten (Karussell, Mausrad blättert).
Platz wählen (A / Klick), dann Karte wählen (A / Klick) = Siegel liegt auf dem Platz; liegt sie im selben Set schon woanders,
tauschen die Plätze. Dieselbe Siegel darf in mehreren Sets liegen. Tastatur: über einer Karte 1–6 drücken. Zurück: B / Esc / rechte Maus.
Solange das Buch offen ist, schluckt ein eigener Eingabe-Kontext (Priorität 100) alle Spieltasten.

## Reisebuch und Kompass
**Aufträge:** links aktive und erledigte, rechts Beschreibung, Ziele und Belohnung. Enter / A verfolgt den gewählten Auftrag.
**Karte:** entsteht beim Öffnen aus der echten Umgebung (Aufnahme von oben, als Tinte auf Pergament gezeichnet, 240 × 240 m um die Figur). Ziehen oder linker Stick verschiebt,
Mausrad oder LT/RT zoomt, Klick oder A setzt eine eigene Markierung (türkis), Rechtsklick oder X löscht sie. Gold = Ziele des verfolgten Auftrags.
**Kompass** oben: Norden = -Y, Osten = +X. Abschaltbar unter Einstellungen → Lesen und Sehen. Code: `UI/EwigfelsJournal.*`, `UI/SEwigfelsJournalWidget.*`, Bildtest: `Ewigfels.Test.Reisebuch quit`.

## Tasche, Geld und Läden
`I` öffnet die Tasche (dritte Seite im Reisebuch, Controller: View und dann RB). Kronen gibt es für Aufträge und besiegte Gegner. In Kesselbrunn `E` bei einem Händler: Hedda (Gebäck), Bruno (Obst), Frieda (Schneiderei), Ambros (Ringe), Konrad (Haare). Enter oder A kauft, verkauft und isst.
Hin und zurück geht es am Wegweiser, aber nicht mitten in einer Mission und noch nicht im Koop. Waren und Orte: `Content/Data/World/Laeden.json`, Gegenstände: `Content/Data/Items/Gegenstaende.json`. Zum Testen: `Ewigfels.Tasche.Geld 100`, `Ewigfels.Tasche.Gib Apfel 3`, `Ewigfels.Test.Laden quit` (Karte L_Kesselbrunn).

## Schwierigkeit
Einstellungen → Schwierigkeit: Geschichte, Normal, Schwer, Meister, dazu zwei Regler (Schaden der Gegner, Zeit zum Kontern). Werte: `Content/Data/World/Schwierigkeit.json`, Code: `FEwigfelsDifficulty`.
Schaden, Tempo und Konter ändern sich sofort, das Leben gilt für neu erscheinende Gegner. Im Koop zählt die Stufe des Gastgebers. Zum Testen: `Ewigfels.Schwierigkeit 0–3`, danach `Ewigfels.Test.Gefecht quit`.

## Code
- Aktionen und Tasten: `Character/EwigfelsInputSetup.cpp`
- Sets, Zauber-Ebene (RB), Zielwechsel per Ruck, Geräte-Erkennung: `Character/EwigfelsCharacter.cpp` (`SelectSet`, `InputSpellLayer*`, `InputLook*Extra`, `InputAnyKey`)
- Zauberbuch-Menü: `UI/EwigfelsSpellbookComponent.cpp`
- Zeichnen (Amulett, Zauber-Raute, Warnsymbol, Buch, Tasten-Symbole): `UI/EwigfelsHUD.cpp`
- Belegung ändern: `UEwigfelsSpellCasterComponent::RequestSetSlot(Set, Platz, Weise)` / `RequestSelectSet` → Server-RPC

Grundangriff: Die Kette wechselt rechts–links–rechts (`AM_Geste_flick`, `AM_Geste_flick_L`). Beim Schild bleibt die linke Hand vorn (`AM_Schild_Halten`). Beide baut `Scripts/Python/create_left_gestures.py`. Bildtest: `Ewigfels.Test.Ausweichen`, `Ewigfels.Test.Schild`, `Ewigfels.Test.Weisen funkenstoss bilder`.
