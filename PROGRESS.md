# PROGRESS – Ewigfels

Stand: 27.11.2026 · Aktuelle Phase: **3 – Charakter, Zauber, Kampf** (Code fertig, Build auf dem PC offen) · Engine: UE 5.8

Legende: ⬜ offen · 🟨 in Arbeit · ✅ fertig · ❌ blockiert

## Phasen

| Phase | Inhalt | Status |
|---|---|---|
| 0 | Setup, Tools, Testprojekt | 🟨 Dateien fertig, Installation + erster Build beim Nutzer offen |
| 1 | Bibeln + Moodboards | 🟨 Bibeln + ComfyUI-Pipeline fertig, Bilder generieren + Grundsatzentscheidungen E1–E4 bestätigen beim Nutzer |
| 2 | Kernsysteme (Quest, Dialog, Entscheidung, Save) | ✅ Build + 9/9 Automation-Tests grün auf dem PC (26.11.2026). Offen: Test im Level (Phase 3/5). Entscheidung: SUDS + eigenes JSON (docs/PLUGINS.md §3) |
| 3 | Charakter & Animation | 🟨 C++ komplett (Figur, 5 Weisen, Kampf, 2 Gegnertypen, Dialogkamera, HUD, Testarena), Koop-fähig gebaut (GDD E11). Offen: Build + Tests auf dem PC, Game Animation Sample einbinden, Niagara-Effekte (docs/PHASE3_EDITOR.md) |
| 4 | Grafik-Benchmark-Szene | 🟨 Akademie-Hof aus eigenem Blender-Baukasten, Gold und Regennacht, rund 100 FPS bei 1440p, Kämpfe laufen im Hof (22.12.2026, docs/BENCHMARK_SZENE.md §8). Offen: Abnahme durch den Nutzer, Trailer |
| 5 | Vertical Slice Akt 1 | ⬜ |
| 6–10 | Akte 2–5 | ⬜ |
| 11 | Finale | ⬜ |

## Phase 0 im Detail

| Aufgabe | Status | Notiz |
|---|---|---|
| Hardware erfasst | ✅ | Ryzen 7 9700X, RTX 5070 12 GB, 32 GB DDR5, Win 11 |
| Freier Speicher | ✅ | 2 TB SSD |
| Webcam / Android-Modell | 🟨 | Pixel 10 Pro (kein Echtzeit-Tracking in Live Link Face, Nutzung als USB-Webcam für Mono-Video, siehe SETUP 8a). Webcam-Modell offen |
| Lizenzprüfung KI-Tools | ✅ | Hunyuan3D raus (EU-Ausschluss), TRELLIS raus (VRAM + nvdiffrast), Cascadeur Free nicht kommerziell → TripoSG, Control Rig |
| Installationsanleitung | ✅ | docs/SETUP_WINDOWS.md |
| .gitignore / .gitattributes | ✅ | Content-Binärdateien nicht in Git, Backup per OneDrive |
| C++-Testprojekt | ✅ | erster Build beim Nutzer erfolgreich (26.11.2026) |
| GitHub-Repo | ⬜ | Nutzer legt `koelleprime-afk/ewigfels` (privat) an |
| OneDrive-Backup-Skript | ✅ | Scripts/Tools/Backup-ToOneDrive.ps1 |
| Plugins ausgewählt | ✅ | docs/PLUGINS.md (Runde 2: PCGEx, SUDS, Engine-Plugins für KI/UI/Wasser/Motion Matching); Installation per Install-Plugins.ps1 beim Nutzer offen |
| Unreal MCP + CLAUDE.md | 🟨 | in .uproject/.mcp.json eingerichtet, Verbindung beim Nutzer noch nicht getestet |

## Phase 1 im Detail

| Aufgabe | Status | Notiz |
|---|---|---|
| docs/GDD.md | ✅ | E1 entschieden: Akademie + Spieltitel **Nocturna**; E2–E5 mit Optionen (Empfehlung umgesetzt), 430 Weisen (E10), 25 Gegnertypen, 15 Bosse, Systeme, Steuerung |
| docs/STORY_BIBLE.md | ✅ | Welt Velmark, Zeitlinie, Magie „Resonanz“, Fraktionen, 50 Missionen (Liste), 6 Entscheidungen, 4 Enden, 6 Questreihen |
| docs/CHARACTER_BIBLE.md | ✅ | Pipeline, MetaHuman-Anleitung, 4 Türme, 15 Figurenblätter, NPC-Plan, 20 Kreaturen |
| docs/ART_BIBLE.md | ✅ | Paletten pro Region, Rendering, Post Process, Master-Materialien, Licht-Rigs, VFX, Presets, Budgets |
| Content/Data/Art/RegionLooks.json | ✅ | Look-Werte pro Region für Phase 4 |
| docs/ANIMATION_BIBLE.md | ✅ | AnimBP-Struktur, Checklisten aller Sets, FreeMoCap-Anleitung, Lip-Sync, Emotions-Tags, Reittier, Cutscene-Vorlage |
| ComfyUI-Workflows + Batch-Skript | ✅ | `run_comfy.py` gegen Test-Server geprüft, in echtem ComfyUI **noch nicht** gelaufen |
| Prompt-Listen | ✅ | 110 Moodboard-, 128 Figuren-, 48 Kreaturen-, 12 Turm-Bilder |
| Nutzer-Wünsche 26.11. | ✅ | Ton verspielt + gruselige Gegner, Magie aus den Fingern (kein Stab), Personalisierung über Läden (GDD §13), 6 eigene Reittiere, fröhliche/gruselige Dörfer + Missklinger. Weltgröße: Option A, ca. 64 km² mit dichten Kernen (GDD E9) |
| E10 Hunderte Weisen (Option C) + Akt-1-Schulvibe | ✅ | 430 Weisen (60 Kern, 358 Alltag, 12 Koop) in `Content/Data/Spells/Katalog/`, docs/WEISEN.md, docs/WEISEN_KATALOG.md, docs/AKT1_SCHULLEBEN.md (Tagesablauf, lebendige Akademie, 15 Geheimgänge, Feste, Glockenball, 18 Schulleben-Quests S101–S118), Akt-1-Missionen in STORY_BIBLE §8.1 überarbeitet, Prüfskript validate_spells.py. Offen Phase 5: M101/M110-JSON an die neue Beschreibung anpassen, S101–S118 als JSON |
| Bilder generiert | ⬜ | beim Nutzer (ca. 40–60 min), danach Key-Frames wählen |
| Missionsdesign-Dokumente | ✅ | alle 50 Missionen + 5 Story-Bosse in docs/missions/ (27.11.2026); Akt 1 komplett als JSON + SUDS, Stimmen-Leitfaden docs/DIALOG_STIMMEN.md |

## 22.12.2026: Zielen, Startbildschirm, Hochschloss, Kesselbrunn

- Zielhilfe (Maus und Controller), eigene Schulterkamera und Umsehen nach Hogwarts Legacy (Tempo, Abstand, Glättung geschätzt; Regler in den Einstellungen). Spielgefühl noch von Hand testen.
- Startbildschirm und Pausenmenü (Esc), ruhigerer Charakter-Editor mit echten Vorschaubildern (`Ewigfels.Test.Katalog`, dann `vorschaubilder.py` normal und im Editor).
- Hochschloss auf Burgfelsen: `hochschloss_bauteile.py`, dann `build_akademie.py import schloss`; `felsen` senkt schwebende Felsplatten im Wald.
- Bildrate: Megaplant-Bäume sind Skelett-Meshes und tickten alle (30 ms). `UEwigfelsScenerySubsystem` legt sie still. 1280x720: See 28 -> 140, Waldtor 46 -> 81, Kampf im Hof 126, Kesselbrunn 118 Bilder/s. Übrige Hänger im Kampftest sind nur dessen Screenshots.
- Kesselbrunn in Unreal gebaut (Karte L_Kesselbrunn, Licht abend); Nachtbilder offen.
- Offen: realistische Köpfe (Epic-Anmeldung), Mission einmal von Hand durchspielen.
- Assets liegen nur lokal und lassen sich mit den Skripten neu erzeugen.

## Systeme

| System | Geschrieben | Umgesetzt | Getestet |
|---|---|---|---|
| Weltstatus: Flags, Beziehungen, Ruf (`WorldState/`) | ✅ | ✅ | ✅ Automation-Tests |
| Quests aus JSON (`Quest/`) | ✅ | ✅ | ✅ Automation-Tests |
| Dialoge: SUDS-Brücke (`Dialogue/`) | ✅ | ✅ | ✅ Automation-Test · ⬜ Dialog im Editor abspielen |
| Speichern/Laden, Autosave, Saveable-Komponente (`Save/`) | ✅ | ✅ | ✅ Automation-Test · ⬜ PIE mit Level |
| Prüfskript Quests/Dialoge + Spielzeit (`Scripts/Tools/validate_data.py`) | ✅ | ✅ | ✅ 9 Selbsttests (Cloud) |
| Weisen-Katalog + Prüfskript (`Scripts/Tools/validate_spells.py`) | ✅ | 🟨 Kernweisen K01/K02/K13/K25/K26 spielbar (eigenes System, E5); Alltagsweisen + `IEwigfelsWeiseTarget` Phase 5 | ✅ 0 Fehler (Cloud) |
| Zaubersystem, eigenes (E5): Caster, Projektil, Strahl/Blitz, Effekte, Status (`Magic/`) | ✅ | 🟨 Bau grün bis Blitz-Umbau · ⬜ Bau Wirkungs-Baukasten | ⬜ Automation-Tests geschrieben |
| Individuelle Weisen: Heben/Schmettern, Kettenblitz, Klangband, Aufprall (`on_land`), Status-Looks, Akkord-Farben, Gesten, Zauberworte (9 Weisen im Spiel) | ✅ | ⬜ Build | ⬜ Test `Ewigfels.Magic.IndividualSpells` geschrieben |
| Kampf: Leben, Schaden, Status, Taumeln, Kampf-Regie (`Combat/`) | ✅ | ⬜ Build | ⬜ Automation-Test geschrieben |
| Spielfigur: Laufen, Sprint, Ausweichen, Zielaufschaltung, Platzhalter-Körper, AnimInstance (`Character/`) | ✅ | ⬜ Build · ⬜ Game Animation Sample | ⬜ |
| Gegner-KI Novize (Nahkampf) + Fluchsänger (Fernkampf) + Übungspuppe (`AI/`, `Content/Data/Creatures/`) | ✅ | ⬜ Build | ⬜ |
| Dialogkamera (Totale/Schulter/Close-up, 180°-Regel) (`Camera/`) | ✅ | ⬜ Build | ⬜ Automation-Test geschrieben |
| HUD Phase 3 (Leisten, Zauberleiste, Trefferzahlen, F1-Hilfe) + Testarena + Test-NPC Lio (`UI/`, `World/`) | ✅ | ⬜ Build | ⬜ |
| ~~Zauberrad (6 Plätze)~~ → ersetzt durch 4 Sets × 4 (Kampf Teil 2); Zauberbuch, rundes HUD mit Auto-Tastensymbolen (`docs/STEUERUNG.md`) | ✅ | ✅ PC 27.11. | ✅ im Spiel geprüft |
| Kampfweisen Gruppe 2: 12 weitere (Splitterchor … Glutpeitsche), Status Schlaf | ✅ | ⬜ Build | ⬜ |
| Kampfweisen Gruppe 3: 10 weitere (Prellschlag … Erdweise), Bausteine Abpraller, Salve, Boden, Unterbrechen, Spiegeln; Daten von der lokalen KI | ✅ | ✅ 21/21 Tests | ⬜ Effekte |
| Charakter-Editor + Laden-Spiegel: Aussehen-Katalog, Regeln, Vorschau-Kamera, Slate-Fenster, Spielstand v2 (`Appearance/`, `UI/EwigfelsCharacterCreator`, `World/EwigfelsMirror`, docs/CHARACTER_CREATOR.md). Umbau 27.11.: 12 fertige Köpfe statt Regler, Kleiderschrank-Kacheln, bunt/magisch, Controller + Maus, geführte Erstellung | ✅ | ✅ Build v1 (PR #11) · ✅ Build Umbau (PC 28.11.) · ⬜ Assets (12 Köpfe, Vorschaubilder, Kleidung) Phase 5 | ✅ 19/19 Tests v1 · ✅ Ewigfels.Look.* 5/5 Umbau · ✅ validate_appearance.py 0 Fehler (Cloud) |
| Spielfigur: 3 Staturen, 12 Köpfe, 15 Frisuren, 5 Bärte, 5 Brauen, 29 Kleidungsteile aus Blender statt Platzhalter (`Scripts/Blender/figur_*.py`, `Scripts/Python/build_figur.py`); am Spiegel sicher vor Gegnern | ✅ | ✅ (offen: Stimmring-Mesh, Male, Stoffphysik) | ✅ 27/27 Tests, jedes Teil im Bild (`Ewigfels.Test.Katalog`) |
| Mehrspieler-Vorbereitung (server-autoritativ, repliziert, GDD E11) | ✅ | ⬜ | ⬜ PIE mit 2 Spielern |
| Prüfskript Weisen/Status/Gegner (`Scripts/Tools/validate_combat.py`, Format docs/SPELL_FORMAT.md) | ✅ | ✅ | ✅ 7 Selbsttests (Cloud) |
| Kampf-Basis Teil 1: Schild und Ausweichen brechen jede Weise ab (Animation Canceling), Warnsymbol über dem Kopf (orange blockbar / rot ausweichen), unblockbare Gegnerangriffe, Warn-Zeitlupe bei 2+ Angriffen (nur Einzelspiel) | ✅ | ⬜ Build | ⬜ Test `Ewigfels.Combat.Unblockable` geschrieben |
| Kampf Teil 2: 4 Zauber-Sets × 4 Plätze statt Zauberrad (1–4, F1–F4/Mausrad, Controller RB + Y/B/A/X, Steuerkreuz = Set), Raute mit Abklingring, Zauberbuch mit Set-Reitern, Zielwechsel per Maus-/Stick-Ruck, Hilfe auf H | ✅ | ⬜ Build | ⬜ Test `Ewigfels.Magic.SpellSets` geschrieben |
| Kampf-Nachbesserung: Schild als leuchtendes Sechseck vor der Figur aus der linken Hand (Schutz = blau, Lichtfaden, Punktlicht, Aufblitzen bei Block/Parade) statt Kugel; echte Ausweichrolle (Montage je Richtung, sonst Körper rollt selbst), für alle sichtbar; Testarena als Start-Karte | ✅ | ⬜ Build | ⬜ im Spiel prüfen |
| Kampf Teil 3: Weisen-Arten (Kontrolle gelb, Kraft violett, Schaden rot) mit Farbschilden, Schildträger mit Turmschild, Jonglieren, Ragdoll beim Schleudern und Sterben, Fässer und Kisten werfen, echte Gegner-Körper ohne AnimBP (`anim_sets` in den Gegnerdaten), Wegfindung mit Befreiung aus Engstellen | ✅ | ✅ PC 22.12. | ✅ `Ewigfels.Test.Kampf` und `Ewigfels.Test.Gefecht` (alle 6 Wellen) im Spiel geprüft |
| Kombo-Zähler (rechts, springt pro Treffer, Stufen Wirbel/Sturm/Entfesselt ab 10/25/50, bricht bei eigenem Treffer oder 3 s Pause) + Finisher-Leiste (3 Segmente am Lebens-Amulett, lädt durch Treffer/Paraden), `UEwigfelsComboComponent` server-autoritativ | ✅ | ⬜ Build | ⬜ Test `Ewigfels.Combat.Combo` geschrieben |
| 6 Weisen pro Set (4 × 6, PC 1–6, Controller RB + Y/B/A/X/RT/LT), Luftkombo-Bonus, Finisher „Lichtbruch“ (G / Y) | ✅ | ⬜ Build | ⬜ im Spiel prüfen |
| Questlog/HUD/Lademenü-UI | ⬜ Phase 5 | | |
| Format-Doku | ✅ docs/QUEST_FORMAT.md | | |
| Sprachen DE + EN: ein Schalter für UI/SUDS/JSON, Polyglot-JSON-Texte, Lokalisierungs-Pipeline, `lokalisierung.py` (Prüfen + Übersetzen mit lokaler KI), Glossar (docs/LOCALIZATION.md) | ✅ | ✅ PC 22.12. · ⬜ Übersetzung nach Runen-Umbau | ✅ `Ewigfels.Language` grün, Sammeln läuft (189 Texte) |

## Quests (geschätzte Spielzeit geschrieben: 63,8 Std. · Ziel ~100 Std. · Missionsdesign aller 50 Hauptmissionen: docs/missions/)

| ID | Name | Typ | Dauer | Geschrieben | Umgesetzt | Getestet |
|---|---|---|---|---|---|---|
| M101 | Das Boot über den Ilsensee | Main | 45 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| M102 | Die Turmwahl | Main | 50 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| M103 | Der erste Ton | Main | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| M104 | Deine ersten Ringe | Main | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| M105 | Das Flüstern im Raunwald | Main | 55 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| M106 | Ilsenlicht | Main | 55 min | ✅ JSON + 4 Dialoge | ⬜ Level fehlt | ⬜ |
| M107 | Die Stumme Kammer | Main | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| M108 | Erwachen | Main | 60 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| M109 | Was hast du getan? | Main | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| M110 | Die Doppelnacht ⚖ E1 | Main | 55 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| S101 | Der erste Brief | Neben | 20 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S102 | Kessel Klaus ist beleidigt | Neben | 25 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S103 | Ottilie | Neben | 25 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S104 | Die verlorenen Bücher | Neben | 25 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S105 | Speisefluss in Not | Neben | 20 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S106 | Schiefe Töne | Neben | 35 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S107 | Barnabas | Neben | 30 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S108 | Herr Quaak | Neben | 30 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S109 | Die fliegende Badewanne | Neben | 35 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S110 | Glockenball: Turmrunde | Neben | 40 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S111 | Nachklänge | Neben | 35 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S112 | Die Pfannkuchen-Meisterschaft | Neben | 25 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S113 | Firnnacht | Neben | 30 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S114 | Jupps Melodie | Neben | 30 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S115 | Wachsfest | Neben | 30 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S116 | Turmmelodien | Neben | 35 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S117 | Die Stimmprobe | Neben | 60 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| S118 | Das Gründerzimmer | Neben | 25 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| N101 | Das Boot, das allein fährt (Ilsensee) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N102 | Die Mutprobe der Kaimöwen | Neben | 25 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N103 | Der Glockenwels | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N104 | Das Flüsterdorf (Stillwasser befreien, Senta Grau) | Neben | 50 min | ✅ JSON + 4 Dialoge | ⬜ Level fehlt | ⬜ |
| N105 | Die Seeglocke (Seegrotte, Regionsboss) | Neben | 45 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| N106 | Die Robbe im Netz (Akt 2, Reittier Gischtrobbe) | Neben | 35 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N111 | Der Fuchs, der im Kreis läuft (Raunwald) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N112 | Der Mottenreigen | Neben | 25 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N113 | Die Spiegelhexe (Laden Gesicht ändern) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N114 | Krähenhain (Mauritz Knochenfeld) | Neben | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N115 | Der Wurzelvater (Regionsboss, nach M108) | Neben | 45 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N116 | Der Bock mit dem Garten (Reittier Moosbock) | Neben | 35 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N121 | Das Dach vom Warmen Ofen (Kesselbrunn) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N122 | Die kalten Quellen | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N123 | Heddas Geheimrezept | Neben | 25 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N124 | Die Rauchgesichter (Russgrube, Egon Ruß) | Neben | 50 min | ✅ JSON + 5 Dialoge | ⬜ Level fehlt | ⬜ |
| N125 | Der Schmelzer (Alte Mine, Regionsboss) | Neben | 45 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| N126 | Der summende Quarz (Ambros) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N211 | Der Freund im Schacht (Glastiefen) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N212 | Großmutter Prismas Augen (Glastiefen) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N213 | Die Laterne, die nie ausgeht (Glastiefen) | Neben | 35 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N214 | Hohlstollen (Glastiefen) | Neben | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N215 | Der Kristallwal (Glastiefen) | Neben | 45 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N216 | Der Glutdachs (Glastiefen) | Neben | 35 min | ✅ JSON | ⬜ Level fehlt | ⬜ |
| N301 | Gustav (Tiedmar) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N302 | Der heisere Vorsänger (Tiedmar) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N303 | Die Glocken von Ebbgrund (Tiedmar) | Neben | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N304 | Die Glocke der Heringskönigin (Tiedmar) | Neben | 35 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N305 | Die Salzmutter (Tiedmar) | Neben | 45 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N306 | Ein Knoten für jeden (Tiedmar) | Neben | 20 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N311 | Das große Schlittenrennen (Weiße Zinnen) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N312 | Der Käse, der summt (Weiße Zinnen) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N313 | Frostwacht (Weiße Zinnen) | Neben | 50 min | ✅ JSON + 4 Dialoge | ⬜ Level fehlt | ⬜ |
| N314 | Die Welpen vom Wolfsgrat (Weiße Zinnen) | Neben | 35 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N315 | Der Firnfürst (Weiße Zinnen) | Neben | 45 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N316 | Zinnadler-Rennen (Weiße Zinnen) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N321 | Der verlorene Dünenschreiter (Kaelschlucht) | Neben | 40 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N322 | Sandgrab (Kaelschlucht) | Neben | 50 min | ✅ JSON + 3 Dialoge | ⬜ Level fehlt | ⬜ |
| N323 | Die Runenschildkröte (Kaelschlucht) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N324 | Der Tanz von Sela (Kaelschlucht) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N325 | Der Letzte Sänger (Kaelschlucht) | Neben | 45 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N326 | Die Wasserorgel (Kaelschlucht) | Neben | 25 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N201 | Das große Froschrennen (Graumoor) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N202 | Die Wilderer am Birkenhain (Graumoor) | Neben | 35 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N203 | Bruder Ilmos Bad (Graumoor) | Neben | 25 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| N204 | Moorwinkel (Graumoor) | Neben | 50 min | ✅ JSON + 4 Dialoge | ⬜ Level fehlt | ⬜ |
| N205 | Die Moorkönigin (Graumoor) | Neben | 45 min | ✅ JSON + 1 Dialog | ⬜ Level fehlt | ⬜ |
| N206 | Die Nebelnacht (Graumoor) | Neben | 30 min | ✅ JSON + 2 Dialoge | ⬜ Level fehlt | ⬜ |
| M201–M210 | Akt 2 (Neue Gesichter bis Masken) | Main | je 45–60 min | ✅ JSON + 29 Dialoge (`Content/Data/Quests/Akt2/`) | ⬜ Level fehlt | ⬜ |
| M301–M310 | Akt 3 (Brandheim bis Mara, Entscheidung 3) | Main | je 45–60 min | ✅ JSON + 26 Dialoge (`Content/Data/Quests/Akt3/`, `Content/Data/Dialogues/Akt3/`) | ⬜ Level fehlt | ⬜ |
| M401–M510 | Akte 4–5 | Main | je 40–70 min | 🟨 Missionsdesign (docs/missions/AKT4–5.md), JSON folgt pro Akt | ⬜ | ⬜ |
| D_Schule_* | 12 freie Gespräche (Lio, Aurelia, Lehrkräfte, Mitschüler, Ottilie) | – | – | ✅ | ⬜ | ⬜ |
| D_Dorf_* | 5 freie Gespräche (Wenke, Lotte, Agnes, Morchel, Hanne), Regionen: docs/regionen/ | – | – | ✅ | ⬜ | ⬜ |

## Charaktere

| Name | Rolle | Blatt | Concept | MetaHuman | Animiert |
|---|---|---|---|---|---|
| Edda Vornholt | Mentorin | ✅ | ⬜ | ⬜ | ⬜ |
| Lio Vandermeer | Begleiter | ✅ | ⬜ | ⬜ | ⬜ |
| Aurelia von Stauffen | Rivalin | ✅ | ⬜ | ⬜ | ⬜ |
| Corvin Hale | Lehrer, Verräter | ✅ | ⬜ | ⬜ | ⬜ |
| Tobiah Grell | Lehrer Duell | ✅ | ⬜ | ⬜ | ⬜ |
| Saphira Lindqvist | Lehrerin Kreaturen | ✅ | ⬜ | ⬜ | ⬜ |
| Ysolde Varga | Rektorin | ✅ | ⬜ | ⬜ | ⬜ |
| Theodric Vaal | Antagonist | ✅ | ⬜ | ⬜ | ⬜ |
| Nym | Nachhall | ✅ | ⬜ | ⬜ | ⬜ |
| Ambros Kettler | Fokusmacher | ✅ | ⬜ | ⬜ | ⬜ |
| Ruprecht von Stauffen | Kanzler | ✅ | ⬜ | ⬜ | ⬜ |
| Nell Tiedemann | Ermittlerin | ✅ | ⬜ | ⬜ | ⬜ |
| Fink | Widerstand | ✅ | ⬜ | ⬜ | ⬜ |
| Mara Vandermeer | Taktgeberin | ✅ | ⬜ | ⬜ | ⬜ |
| Mutter Quendel | Hüter | ✅ | ⬜ | ⬜ | ⬜ |

- **22.12.2026 – Runen-Umbau fertig:** Magie ist überall Licht und Zeichen. Teil 2: 1.197 Textstellen geprüft: 253 Vorschläge der lokalen KI übernommen, 42 selbst umgeschrieben, der Rest ist echte Musik oder normales Geräusch. Englische Texte der geänderten Stellen sind noch alt (kommt mit der Übersetzung). Echte Musik (Jupps Akkordeon, Shantys, Kristallwal, Soundtrack) bleibt. 27/27 Tests, alle Prüfskripte 0 Fehler.
- **22.12.2026 – Erste Mission M101 (TODO 39 teilweise):** von Schlafsaal bis Tor, Welt in `Content/Data/World/Missionen/M101.json`, Ablauf `AEwigfelsMissionDirector`, SUDS-Gespräche mit Auswahl, Ziele/Wegpunkt/Belohnung im HUD (`EwigfelsHUDQuest.cpp`). Vorher einmal `Scripts/Python/mission_vorbereiten.py`; Neustart der Geschichte: `Neues-Spiel.cmd`. Nur Prüfskripte gelaufen, nicht gebaut, nicht gespielt. Offen: Doku QUEST_FORMAT §7, Bootsfahrt, Glockenwels.
- **22.12.2026 – Kesselbrunn, Kern Marktplatz (TODO 45):** eigener Fachwerk-Baukasten (48 Teile aus Blender), Dorfplan als JSON, Skript für `L_Kesselbrunn` mit Abend- und Nachtlicht. In Unreal noch nicht gelaufen (docs/KESSELBRUNN_BAU.md).
- **22.12.2026 – Kampfwerte Akt 1 (TODO 29):** 16 Gegner und Bosse in `Content/Data/Creatures/Akt1_Gegner.json`, 32 Angriffe und 3 neue Status in `Spells/Akt1_Gegnerweisen.json`. `validate_combat.py` prüft jetzt auch Reichweiten, `anim_sets` je Datei und Quest-Gegner ohne Werte. Nur mit den Prüfskripten getestet, noch nicht im Spiel. Offen: Boss-Phasen, Aufgeben, Akt 2 und 3.
- **22.12.2026 – Kampfsiegel Gruppe 4 (TODO 17):** Zerrzeichen, Wachsschein, Verstummen, Farbraub, Entzeichen, Grundrune in `Kampfweisen4.json`, sechs Zeilen in `Looks[]` (`EwigfelsSpellFxNeu.cpp`). Nicht gebaut. Ur-Runen-Vorrat und Nachbild-Kosten fehlen im Code.
- **22.12.2026 – Kampfwerte Akt 2:** 19 Gegner und Bosse in `Akt2_Gegner.json`, 36 Angriffe in `Akt2_Gegnerweisen.json`. Quest-Ziel `Stille_Hand_Novize` heißt jetzt wie der Gegner `Novize` (M204, M208, M209, M310), vorher hätten diese Ziele nie gezählt. Nur mit den Prüfskripten getestet.
- **22.12.2026 – Kleine Fehler:** Übrige Musik-Wörter in Anzeige, Editor und Testdialog ersetzt, Siegelbuch nennt 6 statt 4 Siegel je Set, Finisher ohne Ziel meldet „Kein Gegner in Reichweite“, gegriffene Kisten blockieren Mitspieler im Koop nicht mehr. Gebaut, 27/27 Tests; Koop nicht mit zwei Spielern probiert.
- **22.12.2026 – Boss-Phasen und Aufgeben:** `UEwigfelsBossComponent` (Phasen, Helfer, Marionetten, Aufgeben, Brut), 7 Bosse und Meister mit Phasen, 10 neue Bossangriffe (`Boss_Phasenweisen.json`), Format `docs/SPELL_FORMAT.md` §4. Dazu Koop-Absturz behoben (`bDead` war nicht repliziert). Noch nicht am PC gebaut.
- **22.12.2026 – Kernsiegel Bewegung und Tarnung:** Gleitschleier, Laternenlicht, Spurschein, Schattensiegel, Kletterhauch, Nachbildschritt (`Kernsiegel_Bewegung.json`, 44/60 Kernsiegel). Verborgene Schrift: `UEwigfelsRevealComponent` an den Actor hängen. Gitter für den Nachbildschritt: Tag `Gitter`. Am PC nötig: bauen, `Ewigfels.FX.Neu`.
- **22.12.2026 – Kernsiegel Welt:** Lichtwand, Bannkreis, Nebelsiegel, Echoköder, Spiegelbild, Belebung, Stummer Kreis, Fesselkanon, Schutzkreis (`Kernsiegel_Welt.json`, 53/60 Kernsiegel). Neuer Actor `AEwigfelsSpellObject`, Helfer in `Creatures/Helfer.json`. Gegner nehmen jetzt jede feindliche Figur als Ziel, nicht nur Spieler. Am PC nötig: bauen, `Ewigfels.FX.Neu`.
- **22.12.2026 – Kernsiegel Wandel:** die letzten 8 (Leichtschein, Wiederschein, Klinkenzauber mit Runen-Minispiel, Lockruf, Schrumpfschein, Formwandel, Seelenecho, Rückschein), damit 60/60 Kernsiegel spielbar angelegt. `UEwigfelsSpellTargetComponent` macht Dinge verzauberbar, zum Ausprobieren stehen Statue, Brücke, Truhe und Erinnerungsstein in der Testarena. Zaubern meldet jetzt `cast` an Quests. Am PC nötig: bauen, `Ewigfels.FX.Neu`. Datenreste: PLAN.md.
- **22.12.2026 – Kesselbrunn, Kern Marktplatz (TODO 45):** eigener Fachwerk-Baukasten (48 Teile aus Blender), Dorfplan als JSON, Skript für `L_Kesselbrunn` mit Abend- und Nachtlicht. In Unreal noch nicht gelaufen (docs/KESSELBRUNN_BAU.md).
- **22.12.2026 – Begleiter Lio (TODO 41):** `AEwigfelsCompanion` nutzt Kampf und Steuerung der Gegner auf der Seite des Spielers: folgt, greift an, holt auf, kniet bei K. o. 9 s und steht wieder auf. Zurufe in `Content/Data/World/Begleiter.json`, Werte `Begleiter_Lio` in `Creatures/Helfer.json`. Kommt im Übungshof mit der ersten Welle. 34/34 Tests, `Ewigfels.Test.Gefecht` schafft alle 6 Wellen. Dazu: Titel zeigt bei „Fortsetzen“ den Missionsnamen, Kopfkamera passt sich der Größe an.
- **22.12.2026 – Tag, Nacht und Wetter (TODO 40):** `AEwigfelsSky` bewegt das Licht, das in der Karte steht (Sonne und Mond teilen sich ein Licht), dazu Laternen, Nebel, Belichtung, Wolken, nasser Boden und Regen nur unter freiem Himmel. Werte in `Content/Data/World/Himmel.json`, ein Tag dauert 48 Minuten. In Missionen und im Titel steht das Abendlicht der Karte still, in den Einstellungen abschaltbar. Karten müssen dafür mit dem Abendlicht gebaut sein. Konsole: `Ewigfels.Himmel.Uhr`, `Ewigfels.Himmel.Wetter`, Bilder mit `Ewigfels.Test.Himmel`. Im Hof 98 bis 126 Bilder/s bei 720p. Nach dem Holen einmal `build_akademie.py material` (Regen-Material für Instanzen) und Regen-Teil neu importieren. Kein Ton. Läuft auch in Kesselbrunn.
- **22.12.2026 – Geräusche und Einstellungen (TODO 51, 64):** 97 Geräusche aus Rechenformeln (`Scripts/Audio/klang_bauen.py`, dann `Scripts/Python/import_klang.py`), abgespielt von `UEwigfelsSoundSubsystem` nach `Content/Data/World/Klang.json`: Zauber je Grundton, Treffer, Schritte nach Boden, Regen, Wind, Grillen, Vögel, Donner; unter Dächern gedämpft. Hörprobe: `Ewigfels.Test.Klang quit` ohne `-nosound`, was lief: `Ewigfels.Klang.Bericht`. Einstellungen auf vier Seiten (Steuerung, Ton, Grafik, Lesen und Sehen). Behoben: Im Übungshof startete nach dem Charakter-Editor der Prolog. Noch nicht angehört, nur gemessen (Spitze -7 dB, nichts übersteuert).
- **22.12.2026 – Kampf flüssiger:** Die 324 Bäume im Hof (Skelett-Meshes) ließen ihren Schatten in jedem Bild neu rechnen (4,6 ms). `UEwigfelsScenerySubsystem` zeigt sie jetzt als starre Instanzen, das Original hält nur noch die Kollision: 81 → 105 Bilder/s im Kampf (720p). Gras, Laub und Efeu haben keine Kollision mehr, Gegner blieben an Halmen hängen; der Testkampf schafft wieder alle 6 Wellen (`-GefechtSchlaege=95` = kurzer Lauf zum Messen). Ruckler beim Messen kommen nur von den Testbildern.
- **22.12.2026 – Reisebuch und Kompass (TODO 39):** J öffnet die Aufträge, M die Karte, am Controller die View-Taste (`UEwigfelsJournalSubsystem`). Die Karte zeichnet sich beim Öffnen selbst aus Farbe und Höhe der Umgebung, geht also in jeder neuen Gegend ohne eigene Bilder. Eigene Markierung und Auftragsziele stehen auf Karte und Kompass. Bildtest `Ewigfels.Test.Reisebuch quit`.
- **22.12.2026 – Geld, Tasche, Läden (TODO 39):** Kronen aus Aufträgen und Kämpfen, 130 Gegenstände, Seite „Tasche“ im Reisebuch, fünf Händler in Kesselbrunn, Wegweiser Schloss ↔ Dorf (`UEwigfelsInventorySubsystem`, `UEwigfelsPlacesSubsystem`). Merke: Wer die Figur per Code dreht, muss die Animation neu starten (Offset Root Bone hält sonst die alte Drehung).
- **25.12.2026 – Schlossberg:** Hochschloss auf durchgehendem Berg über einem festen See, Startbildschirm vom See aus, dunklere Nacht (`Himmel.json`). Absturz beim Startbildschirm behoben (`FCoreStyle::SetFocusBrush` geht mit der UnrealEditor.exe nicht). Merke: Tests ohne Bild finden so etwas nicht, vor jedem Zusammenführen `Ewigfels.Test.Titel quit` laufen lassen.
- **26.12.2026 – Drei Wälder:** magischer Waldweg zum Tor (zusätzlich in `L_Benchmark_Hof`), fröhlicher Birkenhain bei Kesselbrunn (`L_Wald_Froehlich`) und düsterer Dornpfad im Raunwald (`L_Wald_Duester`). Eigene Bäume, Pflanzen und Blickfänge aus Blender, Plan in `Waelder.json`, Wegweiser hin und zurück. In Unreal noch nicht gelaufen (docs/WAELDER_BAU.md). Ausbau am Abend: Wichtelhaus, Mondquelle, Schwebelaternen, Rindenfurchen als echte Form, Waldteppich gegen nackte Erde.
- **26.12.2026 – Orte, Figuren und Gegner auf Schlafsaal-Niveau:** Prolog, Hof und Kesselbrunn neu ausgestattet. 16 realistische Köpfe aus MetaHuman (`mh_ausgeben.py`, `figur_mh.py`), Umhänge mit Stoffsimulation (`fallen()` in `figur_kleidung.py`). Gegner mit Haarbüscheln (`behaare()` in `kreaturen.py`) und Fotostrukturen je Material (`build_kreaturen.py`); ein Shaderfehler hatte sie alle grau gemacht. Sichtprüfung: `Ewigfels.Test.Kreaturen <Id>[:<Status>]`.
- **26.12.2026 – Zauber, Tiere, Schloss:** 42 von 60 Weisen mit neuem Effekt und zehn neuen Gesten (`Docs/ZAUBER_LOOK.md`). Firnfuchs und Borkenbär mit Skelett: Tonbild → TripoSG → `tier_form.py` → `tier_farbe.py` → `tiere.py` → `build_tiere.py`; Film mit `Ewigfels.Test.Lauf <Id>`. Merke: Nanite mit Knochen kennt in 5.8 keine Eckenfarben, die Farbe steckt in zwei UV-Sätzen. Schlossberg-Ausbau in Unreal eingebaut (Kampf im Hof 96 Bilder/s, vorher 97).
- **27.12.2026 – Gegner laufen wie die Spielfigur:** Sie rannten rückwärts und seitwärts mit Geh-Schritten. Jetzt zeigt der Körper beim Rennen und beim Gehen aufs Ziel zu in Laufrichtung (`UpdateFacing`), Schritttempo passt zur Beinlänge (`speed_per_height`), kleine Schritte beim Drehen im Stand, weiches Auslaufen. Lauftempo menschlicher Gegner um 18 % erhöht (höchstens 600). Prüfen: `Ewigfels.Test.Kampfblick <Id> <Id> quit`, Wert „Rutsch“ = Tempo des stehenden Fußes.
- **27.12.2026 – Kampfkamera und Fadenkreuz:** Im Kampf schwenkt der Blick von selbst zum Gegner (`UEwigfelsAimAssistComponent::FocusSpeed`), eigenes Umsehen hat Vorrang, nach einem Sieg geht es zum nächsten. Frei: feiner Punkt. Kampf: Ring auf der Brust, Name und Leben oben in der Mitte. Regler „Kamera folgt im Kampf dem Gegner“ (0 = aus). Figur setzt im Stand die Füße zum Gegner nach (`WantsToAim`). Prüfen: `Ewigfels.Test.Kampfblick quit`.
- **27.12.2026 – Fallen bei den Personen:** Wurzelknochen muss `root` heißen (Blender machte `root.002` daraus, die Figur drehte sich nicht mit). Bäume mit vielen Knochen sprengten den Skinning-Puffer, Figuren standen steif da: in beiden Karten durch leichtere ersetzt. Ersatznetze der Nanite-Körper stark verkleinert, Raytracing-Speicher 800 MB.
- **27.12.2026 – Personen in 3D:** 23 ganze Kostüme (Händler, Missionsfiguren, Schüler je Turm, Lehrer, Spielfigur) statt überall desselben Umhangs. Weg: Kleidung auf ein Bild der echten Puppe malen, TripoSG, `figur_kostuem.py` (ausrichten, Kopf und Hände durch die echten ersetzen, Gewichte), `tier_farbe.py mensch`. Neues Feld `costume` in Appearance.json, Spielstand v3 und das Figur-Profil ziehen einmalig den Akademiemantel an. Dabei behoben: Unreal lässt Standardwerte in Spielständen weg, die Version kommt jetzt aus `Info.SaveVersion`.
- **27.12.2026 – Glasnatter in 3D:** Schlange ohne Beine in `tiere.py` (Gang `natter`: jeder Punkt des Leibs folgt der Spur des Kopfs), Gewichte entlang der Wirbelkette, Kragen als Ohrknochen. `tier_farbe.py kopf=y,z,breite` malt lange Tiere mit Nahbildern vom Kopf. Damit haben alle Tiere aus Akt 1 und 2 eigene 3D-Körper mit Bewegungen.
- **27.12.2026 – Moorlicht-Unke, Moorkönigin und Erzkriecher in 3D:** `tiere.py` kann jetzt auch Tiere ohne Fell und Ohren, Hocke (`fest`) und den Gang `huepfer`; Maul schließt ohne Spalt. Bunte Hautstellen leuchten im Stoff (`Ader`): Glutadern, Leuchtblasen. Phasenwechsel der Bosse zeigt einen Runenkreis am Boden statt einer Leuchtkugel.
- **27.12.2026 – Wildererhund und Echohund in 3D:** gleicher Weg wie Fuchs und Bär (`tiere.py`, neue Angaben `halsband`, `glatt`, `ohrx`). Der Echohund hat eigene Stoffe `M_Tier_Geist_*` mit flimmerndem Umriss.
- **27.12.2026 – Alle 60 Zauber im neuen Look:** Die letzten 18 sind gebaut. Stehende Zauber (`AEwigfelsSpellObject`) nutzen jetzt eigene Stoffe aus `build_zauberfelder.py`: Lichtwand aus Waben, weicher Nebel, Runenkreise statt Würfel und Kugeln. Der meterbreite Lichtnebel bei jedem Gegnerhieb (Halo an flachen Kreisen in `AEwigfelsSpellFlash`) ist weg. 43 von 43 Tests, Kampf im Hof 99 Bilder/s.
- **27.12.2026 – Unsichtbare Wand im Waldweg entfernt:** Der Klangquader der Wälder war fest, M101 blieb am Waldanfang stecken. Jetzt `NoCollision` als Profil (`set_collision_enabled` geht beim Laden der Karte verloren). Neuer Test `Ewigfels.Test.Weg quit` läuft Lios Weg bis zum Tor ab und nennt, was im Weg steht.
- **27.12.2026 – Wälder und Kesselbrunn im Spiel geprüft:** Magischer Wald steht im Waldweg von `L_Benchmark_Hof`. Den Waldmaterialien fehlte die Freigabe für Instanzen (Karomuster im Spiel, im Editor unsichtbar), `GLUT` 5 → 3,2, Birkenlaub weniger gelb. Median bei 1280x720: Kesselbrunn 119, Fröhlich 217, Düster 225, Hof mit Wald 115 Bilder/s.
- **27.12.2026 – Schulräume im Bild geprüft (M102, M103):** `M_Schule_Stein` fand die Wetter-Sammlung nicht und zeigte im Spiel das Karomuster (`wetter()` hat jetzt den festen Pfad). Schwaches Aufhelllicht an der Schulterkamera (`FillLight`, nur eigener Spieler), sonst ist die Figur im Gegenlicht schwarz. Alle 15 Etappen starten, 124–152 Bilder/s; von Hand durchgespielt noch nicht.
- **26.12.2026 – Spielgefühl nach dem Probespielen:** Kamera näher (235 cm) und frei um die Figur, Figur dreht sich nur beim Laufen/Zaubern/Schild (`bTurnWithCamera` stellt das um), weiches Hindrehen zum Ziel (`FacingYaw`). Zauber der Spielerseite treffen immer (`SteerToTarget`, `ReachOf`). Ausweichen = Rolle in jede Richtung. Schild 1,5-fach, weiter vorn, 280° Schutz. Gegner, Lio und Figuren mit echten Geh-/Laufschleifen (`build_gehen.py`). Ufer schließt bündig an den Steg an. Im Bild geprüft mit `Ewigfels.Test.Gefuehl` (Bildfolge nach Saved/Film/Gefuehl): Schild stand am Ursprung der Figur statt davor, Tracer leuchtete sekundenlang am Ziel nach, Figur wird bei zu naher Kamera ausgeblendet; Effektlichter mit `Ewigfels.FX.Licht 0.4 4.0` gedämpft (Content/VFX/Neu, nicht im Git).
- **25.12.2026 – Grafik-Feinschliff:** Fels mit Noise Displacement (`fels_fein` in hochschloss_bauteile.py), Schaum und Dunst an den Wasserfällen, gemeinsame Farbstimmung unter `look` in `Himmel.json`. Bildrate unverändert.
- **25.12.2026 – Tasten und Farben:** 17 Tasten frei belegbar (`UEwigfelsSettings::KeySlots`, tauscht bei Doppelbelegung), Anzeigen im Spiel folgen; Farbfilter für Grün-, Rot- und Blauschwäche.
- **26.12.2026 – Kesselbrunn größer und magischer:** Ring aus drei Ladengassen und zweitem Platz (59 statt 22 Häuser, schief, bunte Dächer, 31 gefüllte Schaufenster, 5 neue Händler, 12 neue Waren). Schwebende Lampions, Kessel, die sich selbst rühren, tanzende Schilder, fegende Besen, fliegende Bücher, bunter Rauch: `AEwigfelsMagicProp`, Werte in `kesselbrunn_plan.py`. C++ und Karte am PC noch bauen. Ablauf: `docs/KESSELBRUNN_BAU.md`.
- **26.12.2026 – Kesselbrunn, Runde 2:** einzeln geformte Mauersteine in vier Arten, vier Schindelformen, behauene Balken, Putz mit Schadstellen und Stuck, deutlich schiefe Häuser. Girlanden fliegen frei (`AEwigfelsMagicGarland`) statt zu hängen. In Unreal noch nicht gebaut, Bildrate messen (docs/KESSELBRUNN_BAU.md).
- **25.12.2026 – Meister-Bosse:** Sieben Bosse haben auf „Meister“ einen Angriff mehr (`master_spell` am Wesen, `master_spells` in `Schwierigkeit.json`). Bodenzauber zeigen Runenkreise am Boden (vorher helle Scheiben in Kopfhöhe), Gegnerzauber ohne eigenen Effekt nehmen die Weise ihres Elements. Merke: `M_Akad_Runenkreis` legt `build_akademie.py` an.
- **25.12.2026 – Kartennebel und Schnellreise:** Die Karte zeigt nur, was die Figur gesehen hat (`KnownMaps` im Weltstatus, wird mitgespeichert). Reiseziele stehen als `stops` je Karte in `Laeden.json`; zweimal auf den Ort klicken reist hin, nicht im Auftrag, im Koop oder neben Gegnern.
- **22.12.2026 – Schwierigkeitsstufen (TODO 62):** Geschichte, Normal, Schwer, Meister plus Regler für Gegnerschaden und Konterzeit (`Schwierigkeit.json`, `FEwigfelsDifficulty`). Testkampf, je zwei Läufe, verlorene Leben im Schnitt: 45 / 199 / 486 / 547 (streut stark). Dabei gefunden: Dicke Geschosse blieben an Bänken und Kanten hängen und prallten auf andere Geschosse; an der Welt sind sie jetzt dünn, Ziele treffen sie mit voller Dicke (`SweepTargets`).
- **23.12.2026 – Schlossberg:** Hochschloss auf durchgehendem Berg (See -40 m bis Gipfel 119 m), Himmelsturm bis rund 340 m, dazu krumme Türme, Sternwarte, Viadukt, Uferweg, zwei Wasserfälle, 650 Tannen. `bergschloss_bauteile.py`, Einbau: docs/SCHLOSSBERG.md. In Blender gerendert und mit `test_schlossberg.py` geprüft, in Unreal noch nicht gebaut.
- **26.12.2026 – Schlossberg auf neuem Grafik-Niveau:** 12 Bastionen zum See, Freitreppen, Fachwerk-Erker, einzeln versetzte Bogen- und Ecksteine, Kupferbahnen, Efeu in Inseln, rote Banner und Wimpel, Laternenspirale, Vogelschwärme, Findlinge, 420 Büsche, Schneeberge rund um den See (`schloss_schmuck.py`). Offene Flügelenden mit Giebeln geschlossen, Hof innen unverändert. In Unreal noch nicht gebaut: docs/SCHLOSSBERG.md.
- **26.12.2026 – Mission 2 und 3 (M102, M103):** Große Halle, Runentreppe, Gemeinschaftsraum, Turmzimmer, Klassenzimmer und Duellsaal aus `schule_bauteile.py`, aufgestellt von `schule_welt.py`. Missions-Welten können jetzt `if`, schwebende Kulisse, Gegnerwellen, laufende Tische und Runen zum Nachzeichnen (docs/QUEST_FORMAT.md §7). In der Cloud mit Prüfskripten und Blender-Vorschau geprüft, noch nicht gebaut oder gespielt.
- **26.12.2026 – Musik und Klänge für M101 bis M103 (TODO 51):** 13 Stücke in Schleife und 2 Fanfaren mit eigenem Leitmotiv (`Scripts/Audio/musik_bauen.py`), `UEwigfelsMusicSubsystem` wählt nach `Content/Data/World/Musik.json` (Startbildschirm, Boss, Kampf, Mission, Zone, Karte) und blendet über. Zonen: Objekt mit Tag `Klang.<Name>`, z. B. `Klang.Wald_Duester`. 113 neue Geräusche: Licht, dunkle Magie, Hiebe, Handschild, zehn Tierstimmen, sechs Böden, sechs Orte. Siegel mischen jetzt die zweite Grundrune leise dazu. Regler „Musik“ in den Einstellungen. Nicht gebaut und nicht angehört, nur gemessen. Am PC: Musik-WAVs nach `Saved/Musik`, `klang_bauen.py`, bauen, `import_klang.py`, Tests `Ewigfels.World.Klang` und `Ewigfels.World.Musik`.
- **27.12.2026 – Umfang auf 25 bis 30 Stunden:** nur Planung, 29 Haupt- und 10 Nebenmissionen, Zusammenlegungen und Erweiterung in `docs/UMFANG.md`. Quest-Daten werden je Akt beim Bauen umgestellt.
- **26.12.2026 – Fehlersuche im ersten Teil:** Automatisches Speichern ruht im Startbildschirm (überschrieb sonst nach 15 Minuten alle drei Stände mit einem leeren Spiel). Belegte Zauber-Sets bleiben bei Kartenwechsel und Neustart erhalten (`SpellLoadout`). „Übungshof“ startet nicht mehr den Prolog, „Fortsetzen“ öffnet beim Kartenwechsel keinen Editor, „Zum Startbildschirm“ lädt immer die Startkarte. Finisher trifft nur Feinde. Controller: View, dann Menü-Taste = Pausenmenü.
- **27.12.2026 – Runen-Anzeige, Treffer, Tiere:** Zauberleiste, Leben und Zauberbuch aus eigenen Runensteinen (`hud_runen.py`, `hud_steine.py`, `build_hud.py`, `EwigfelsHUDRunen.cpp`), Steine fliegen beim Ausrüsten in den Runenkreis (`Ewigfels.Test.Zauberbuch`). Treffer ab 25 Schaden oder 650 Stoß werfen die Spielfigur um, ab 8/300 taumelt sie (`EwigfelsCharacterHit.cpp`, Clips aus `build_treffer.py`, `Ewigfels.Test.Treffer`). Kröten springen (Gangart `sprung` in `tiere.py`), Echohund mit neuem Körperbau (`umform`). Brunnen mit Wasserstrahl, Ufer am Steg bepflanzt, Kleidung innen und Augen dunkler.
- **27.12.2026 – Treffer neu, Waldanfang, Pilze:** Schwere Treffer mit eigenen Clips aus `treffer_posen.py` (Posentabelle) + `build_treffer.py`: Flug, Aufprall, Abrollen; Riss am Bildrand (`hud_riss.py`). `build_ganzkoerper.py` repariert den Animationsbaum: Ganzkörper-Montagen bewegen jetzt auch den Oberkörper, Fuß-Automatik ruht bei Kurve `EwigfelsLiegt` (gilt auch für die Rolle). Pilzbrut und Pilzmutter aus `tier_fest.py`. Merke: Binär-Assets danach in den Spielordner kopieren, auch `Blueprints/SandboxCharacter_CMC_ABP`.
- **27.12.2026 – M101 bis M103 als Action-Missionen:** Neuer Anfang (Kind, Flucht, Teenager im Wald, Edda), sechs neue Gegner, zwei Endgegner und Harm Kord. Neue Bausteine: Lichter auf Zeit oder mit Nachbarn, Nachschub, `after`, `checkpoint`, Riss (`ur_riss`), Kinderfigur je Etappe (`figure`). M101 baut `anfang_welt.py`. Daten geprüft, C++ am PC noch nicht gebaut.
- **27.12.2026 – Neuer Anfang spielbar, Anrempeln:** Kinderfigur (`build_kind.py`) und Waldkleidung (`figure`: `Kind`/`Wald`), Fluchtwald fest in der Karte (`build_waelder.py flucht`), Tageszeit je Etappe (`hour`), Zauberrad erst ab dem ersten Zauber. Leute weichen aus, wenn man in sie läuft (`AEwigfelsStoryNPC::NotifyHit`, Clips aus `treffer_posen.py`), im Spiel noch nicht einzeln angesehen. Aufnahme: `Ewigfels.Test.Missionsfilm`.
- **27.12.2026 – Lebendige Figuren und schwerere Missionen:** Jede Person ist ansprechbar (226 kurze Sätze DE + EN mit Tipps, `Gerede.json`), zehn Bewohner in Kesselbrunn, fünf Leute im Hof. Die Spielfigur redet in Gesprächen, unterwegs und im Kampf. M101 bis M103: farbige Schilde, Siegelmasken, Netzwerfer, Schildträger, sechs freiwillige Ziele mit Kronen. Stimmen: Aufnahme mit passender Kennung wird abgespielt (`stimmen_liste.py`). Daten geprüft, C++ am PC noch nicht gebaut.
- **27.12.2026 – Zauber nach und nach lernen:** Lehrplan für alle 60 Zauber (`Zauber_Lernen.json`), Leiste und Zauberbuch zeigen nur Gelerntes, Einblendung beim Lernen. M101 ohne Farbschilde, M102 mit Violett, M103 mit allen drei Farben. Daten geprüft, C++ am PC noch nicht gebaut.
- **27.12.2026 – Tagesabläufe:** Alle Leute in Dorf, Hof und M101 bis M103 haben Aufgaben (40 Tätigkeiten), treffen sich, führen zehn kleine Gespräche und gehen nachts heim. Bewegungen dafür: `docs/BEWEGUNGEN_LEUTE.md` (baut der PC-Thread, bis dahin stehen sie an ihren Plätzen ruhig). Daten geprüft, C++ am PC noch nicht gebaut.
- **27.12.2026 – Häscher neu, Leute an der Arbeit, Wegfindung an:** Häscher komplett aus Blender (`figur_gegner.py`, Tracht aus der Kostüm-Strecke, Umhang mit Stoffsimulation, 16 Bewegungen aus `gegner_posen.py`, Einbau `build_gegner.py`). 40 Arbeitsbewegungen und 16 Werkzeuge (`leute_posen.py`, `leute_werkzeuge.py`, `build_leute.py`). Das Wegenetz wurde im Spiel bisher bei jedem Start verworfen: Agentengröße steht jetzt unter `NavigationSystemV1.SupportedAgents`. `Ewigfels.Test.Ablauf` prüft alle Wege und Arbeitsplätze. Merke: Binär-Assets danach kopieren (`Characters/Gegner`, `Animations/Leute`, `Environment/Leute`).
