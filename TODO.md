# TO-DO – Nocturna (die Reihenfolge bis zum fertigen Spiel)

Stand: 22.12.2026, 14:10 Uhr

## 👉 Dein nächster Schritt

> **Spieler-MetaHuman und Lippen-Test** (Schritt 22): Zusammen mit Claude die Spielfigur als MetaHuman einsetzen und prüfen, ob die Lippen zur Sprache passen.

Sobald du dran bist, sagt Claude dir Bescheid, immer nur ein Schritt pro Nachricht.

---

**Legende**
- 🤖 = Claude macht das allein (Text, Code, Daten, geht ohne dich)
- 👤 = du (entscheiden, etwas herunterladen, anspielen, Rückmeldung geben)
- 🤝 = zusammen am PC (Claude steuert per Remote Control, du schaust und sagst, ob es passt)
- `[x]` fertig · `[ ]` offen · 🟨 läuft gerade

Die Nummern sind die Reihenfolge. Wir arbeiten von oben nach unten und haken ab. Was keine Nummer vor sich warten lässt, kann Claude nebenbei schon vorziehen.

---

## A · Einrichtung und Grundlagen ✅

- [x] 1. 🤖 Hardware erfasst, Tools ausgewählt, Lizenzen geprüft
- [x] 2. 👤 Tools installiert, GitHub-Repo angelegt, OneDrive-Backup
- [x] 3. 🤝 Erster Build auf dem PC, Plugins installiert
- [x] 4. 🤖 Bibeln: Spielidee, Story, Figuren, Grafik, Animation
- [x] 5. 🤖 430 Weisen (Zauber) als Daten, zauberhafter Schulstart in Akt 1
- [x] 6. 🤖 Kernsysteme: Quests, Dialoge (SUDS), Entscheidungen, Speichern (9/9 Tests grün)
- [x] 7. 👤 Pixel 10 Pro für Gesichtsaufnahmen: Anleitung übernommen (PR #2)

## B · Spielfigur, Zaubern, Kampf 🟨

- [x] 8. 🤖 Code: Spielfigur, Zaubersystem, Kampf, 2 Gegnertypen, Dialogkamera, Testarena (PR #10)
- [x] 9. 🤝 Bauen und testen am PC (15/15 Tests grün)
- [x] 10. 🤖 Game Animation Sample eingebaut: echte Laufbewegung (PR #14)
- [x] 11. 👤 „Paragon: Gideon“ aus Fab hinzugefügt (Fingergesten, Gegnerkörper)
- [x] 11a. 🤖 Zauberworte für die ersten Weisen (Scintivox, Campanimur …)
- [x] 12. 👤 Pixel 10 Pro eingerichtet (statt Webcam): Live Link Face, gleiches WLAN, Kamera 4K/60 FPS
- [x] 12a. 🤝 Handy per Live Link mit Unreal verbinden: Gesicht kommt live an (Pixel per USB als Webcam + Live-Link-Quelle „MetaHuman (Video)“)
- [ ] 13. 🟨 🤝 Blitz aus den Fingern, Zauber mit eigener Wirkung, magische Landung, Foto-Look (PR #15, am PC grün gebaut)
  - [x] 🤖 Fingergesten aus Gideon (9 Gesten), Zauberrad mit 6 Plätzen, Zauberbuch zum Wählen, bunte Kampf-Anzeige (Controller + Maus)
  - [x] 🤖 Rolle, Ausweichschritte, Schild-Haltepose, Grundangriff rechts/links im Wechsel (22.12.)
  - [ ] 🤝 Am PC bauen und Zauberrad/Zauberbuch anschauen
- [x] 14. 👤 PR #26 übernehmen (= PR #15 ohne Konflikte)
- [ ] 15. 👤 Testarena anspielen: Laufen, Zaubern, Kampf. Fühlt es sich gut an? Kurz sagen, was stört
- [ ] 16. 🤖 Nachbessern nach deiner Rückmeldung
- [ ] 17. 🟨 🤖 Weitere Weisen wirkbar machen, jede mit eigener Geste, Farbe, Wirkung und Zauberwort (Ziel: alle ~430). Stand 22.12.: alle 60 Kernweisen wirkbar, als Nächstes Lehrer-, Koop- und Alltagsweisen

## C · Charakter-Editor 🟨

- [x] 18. 🤖 Code für Charakter-Editor und Läden (PR #11)
- [x] 19. 👤 Neu entschieden: einfacher und bunter, 12 fertige Köpfe statt Regler, Kleiderschrank-Stil, Controller + Maus
- [x] 19a. 🤖 Charakter-Editor umgebaut (PR #19, Prüfung 0 Fehler)
- [x] 20. 🤖 PR #19 am PC gebaut und getestet (22.12.: 22/22 Tests, Bildtest `Ewigfels.Test.Editor`). Köpfe fehlen noch
- [x] 20a. 👤 PR #19 übernommen (22.12.)
- [ ] 21. 👤 Eigene Figur im Editor zusammenstellen und sagen, ob es gefällt
- [ ] 22. 🤝 Spieler-MetaHuman und Lippen-Test ← **jetzt dran**

## D · Story, Dialoge, Regionen für Akt 1 (Text und Daten) 🟨

- [x] 23. 🤖 Alle 50 Missionen, Bosse, Wendungen (`docs/missions/`)
- [x] 24. 🤖 Akt 1: 10 Haupt- und 30 Nebenquests, 69 Dialoge, Stimmen-Leitfaden (PR #13)
- [x] 25. 🤖 Gegner, Bosse und 6 Reittiere (`docs/BESTIARIUM.md`)
- [x] 26. 🤖 Regionen Ilsensee und Raunwald
- [x] 27. 🤖 Region Kesselbrunn + Russgrube: Nebenquests N121–N126 und 15 Dialoge (PR #16)
- [x] 28. 👤 PR #16 übernommen
- [x] 29. 🤖 Kampfwerte der Akt-1-Gegner: 16 Gegner und Bosse mit je zwei eigenen Angriffen (22.12.)
  - [ ] 🤝 Am PC anspielen und Werte nachstellen (Boss-Phasen und Aufgeben sind seit 22.12. im Code)

## E · Bilder und Grundsatzfragen

- [ ] 30. 🤝 Concept-Bilder mit ComfyUI erzeugen (läuft ca. 1 Std. allein am PC)
- [ ] 31. 👤 Die schönsten Bilder auswählen
- [ ] 32. 👤 Grundsatzentscheidungen E2–E5 bestätigen (Claude stellt sie dir einzeln als Frage)

## F · Grafik-Maßstab: eine wunderschöne Szene

- [x] 33. 🤖 Plan und Liste der Gratis-Assets (Fab, Megascans, Poly Haven) → `docs/BENCHMARK_SZENE.md`, Licht-Presets + Aufbau-Skript
- [x] 34. 👤 Gratis-Assets aus Fab zur Bibliothek hinzugefügt und ins Projekt geholt (04.12.)
- [ ] 35. 🤝 Akademie-Innenhof und Waldrand bauen, goldene Stunde und Regennacht
- [ ] 36. 🤖 Baukasten für Architektur (Wände, Bögen, Fenster, Dächer)
- [ ] 37. 👤 Anschauen: Ist das der Maßstab? Sonst sagen, was fehlt
- [ ] 38. 🤝 60-Sekunden-Trailer-Shot rendern

## G · Akt 1 spielbar machen (ca. 5–6 Std. Hauptgeschichte)

Umfang des Spiels: 25 bis 30 Stunden, Auswahl und Zusammenlegungen in [docs/UMFANG.md](docs/UMFANG.md).

- [ ] 38a. 🤖 M104 bis M110 zu vier Missionen zusammenlegen (M104, M106, M108, M110) und als Action-Missionen in die Welt setzen

Systeme:
- [ ] 39. 🟨 🤖 Questlog, HUD, Karte, Kompass, Inventar, Läden (22.12.: Reisebuch mit Aufträgen und Karte, Kompass, Geldbeutel, Tasche, fünf Läden in Kesselbrunn, Wegweiser zwischen Schloss und Dorf; 25.12.: Nebel auf der Karte und Schnellreise; fehlt Einkaufen für Koop-Mitspieler)
- [x] 40. 🤖 Tag-Nacht-Zyklus und Wetter (`AEwigfelsSky`, Werte in `Content/Data/World/Himmel.json`)
- [x] 41. 🤖 Begleiter Lio mit eigener Kampf-KI und Sprüchen (im Übungshof, abschaltbar in den Einstellungen; in Missionen ab M102 mit `AEwigfelsCompanion::Join`)
- [ ] 42. 🤖 Unterrichts-Minispiele, Glockenball, Probier-Modus für Weisen

Welt bauen:
- [ ] 43. 🤝 Landschaft 4 × 4 km um die Akademie, Wald und Felsen automatisch (PCG)
- [ ] 44. 🤝 Akademie: Große Halle, 4 Türme, Bibliothek, Klassenräume, Geheimgänge
- [ ] 45. 🤝 Dörfer: Kesselbrunn, Pilzhausen, Krähenhain (Uferlicht, Stillwasser, Russgrube später)
- [ ] 46. 🤝 Figuren als MetaHumans (Edda, Lio, Aurelia, Lehrkräfte …)
- [ ] 47. 🤝 Gruselige Gegner mit echten Körpern und Animationen

Leben einhauchen:
- [ ] 48. 👤 Stimmen: selbst aufnehmen oder Computerstimme (Piper/Thorsten) wählen
- [ ] 49. 🤝 Zwischensequenzen M101, M106, M108
- [ ] 50. 👤 Akkordeon-Leitmotiv einspielen (Handy-Aufnahme reicht)
- [ ] 51. 🟨 🤖 Musik und Geräusche einbauen (geschrieben 26.12.: 15 Stücke, 210 Geräusche, `UEwigfelsMusicSubsystem`, `Content/Data/World/Musik.json`; am PC bauen, importieren, anhören. Eigene Akkordeon-Aufnahme aus 50 kann das Leitmotiv später ersetzen)

Testen:
- [ ] 52. 👤 Akt 1 komplett durchspielen, alles aufschreiben, was stört
- [ ] 53. 🤖 Fehler beheben und polieren

## H · Akte 2 bis 5

Pro Akt gleiche Reihenfolge: 🤖 Missionen nach [docs/UMFANG.md](docs/UMFANG.md) zusammenlegen → 🤖 Quests, Dialoge, Gegner als Daten → 🤝 Regionen und Zwischensequenzen bauen → 👤 durchspielen → 🤖 polieren.

- [ ] 54. Akt 2: Graumoor, Glastiefen · Boss Mara · 6 Missionen
  - [x] 🤖 Hauptmissionen M201–M210 als Quest-JSON + 29 Dialoge (PR #18)
  - [x] 🤖 Kampfwerte: 19 Gegner und Bosse (22.12.). Fehlen: Schattenweber und Kristallwal (brauchen eigenen Code)
  - [x] 🤖 Regionen Graumoor + Glastiefen: N201–N216 + 23 Dialoge, Glutdachs-Zähmquest N216 (PR #18)
- [ ] 55. Akt 3: Tiedmar, Weiße Zinnen, Kaelschlucht · Boss Wächter von Kael · Sturmschwinge + Dünenschreiter · 5 Missionen
  - [x] 🤖 Hauptmissionen M301–M310 als Quest-JSON + 26 Dialoge (PR #20)
  - [x] 🤖 Regionen Tiedmar, Weiße Zinnen, Kaelschlucht: N301–N326 + 37 Dialoge, Dünenschreiter-Zähmquest N321 (`docs/regionen/`)
- [ ] 56. Akt 4: Aurenburg · Boss Corvin · Akademie zerstört · 5 Missionen
- [ ] 57. Akt 5: Nachhall (Schattenreich) · Endboss Dirigent · 4 Enden · 6 Missionen
- [ ] 58. 🤖 Die 10 ausgewählten Nebenmissionen in die Welt setzen, 12 Rätselschreine
- [ ] 59. 🤖 Sammelobjekte, Kreaturen zähmen, Turmzimmer, Tränke und Basteln
- [ ] 60. 🤖 Arena-Herausforderungen (Flugrennen später)

## I · Finale 🎉

- [ ] 61. 🤖 Leistung optimieren (flüssig auf deiner RTX 5070)
- [ ] 62. 🟨 🤖 Balancing und Schwierigkeitsstufen (22.12.: vier Stufen und zwei Regler; 25.12.: eigener Boss-Angriff je Boss auf „Meister“; fehlt nur Feinschliff nach echtem Spielen)
- [ ] 63. 🤖 Englische Übersetzung (Texte fertig 22.12.; am PC noch po-fill, docs/LOCALIZATION.md §5)
- [x] 64. 🤖 Optionen: Grafik, Ton, Steuerung, Untertitel, Barrierefreiheit (22.12.: vier Seiten im Menü; 25.12.: freie Tastenbelegung für Maus und Tastatur, Farbanpassung bei Farbschwäche)
- [ ] 65. 🤝 Koop für 2–4 Spieler einschalten und testen
- [ ] 66. 👤 Komplett durchspielen (25 bis 30 Std.)
- [ ] 67. 🤖 Lizenzen in CREDITS.md final prüfen
- [ ] 68. 🤝 Spiel als .exe packen

## J · Später: Erweiterung

Nichts davon wird gelöscht, es ist nicht Teil des ersten Spiels ([docs/UMFANG.md](docs/UMFANG.md)).

- [ ] 69. 57 fertig geschriebene Nebenmissionen, dazu ihre Dörfer und Reittiere
- [ ] 70. Treibende Inseln, Questreihen, Fraktions-Linien, weitere Schreine, Flugrennen

---

**So pflegen wir die Liste:** Wer einen Schritt fertig macht, setzt den Haken und schiebt den Pfeil „← jetzt dran“ und den Kasten „Dein nächster Schritt“ ganz oben auf den nächsten 👤- oder 🤝-Schritt. Details stehen in [PROGRESS.md](PROGRESS.md).
