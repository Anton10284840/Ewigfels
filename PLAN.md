# PLAN: Kampfweisen Gruppe 3 (10 neue wirkbare Weisen + 5 neue Bausteine)
Ziel: 10 weitere Kernweisen aus dem Katalog spielbar machen, jede mit eigener Wirkung, Geste, Farbe und Zauberwort.  ·  Nicht anfassen: `Content/Data/Spells/Katalog/*`, `Kampfweisen.json`, `Kampfweisen2.json`, `Grundweisen.json`, `docs/WEISEN_KATALOG.md`, alles unter `Source/EwigfelsEditor/`.

## Neue Bausteine (C++, macht Claude)
- Geschoss `wall_bounces` (Abpraller an Wänden) + `bounce_mult` (Schaden je Abprall)
- Geschoss `burst` (Salve: `burst` Geschosse im Abstand `burst_interval` s, Streuung `spread` Grad)
- Auslieferung `ground` (Fläche am Zielpunkt: `radius`, `range`, `delay`, `ticks`, `tick_interval`)
- Effekt `interrupt` (unterbricht eine gegnerische Weise im Aufbau; nur dann wirkt `status`/`duration`)
- Effekt-Feld `to_caster: true` (Effekt trifft die Zaubernde statt das Ziel, z. B. Atem zurück)
- Status-Feld `reflects_projectiles: true` (feindliche Geschosse prallen zurück und gehören dann der Trägerin)

## Schritte
- [x] 1. 🧠 Claude – `Source/Ewigfels/Public/Magic/EwigfelsSpellTypes.h` + `Private/Magic/EwigfelsSpellTypes.cpp`: Felder/Enums + Parser für alle Bausteine oben.
- [x] 2. 🧠 Claude – `EwigfelsSpellProjectile.{h,cpp}`: Abpraller, Spiegeln über `reflects_projectiles`.
- [x] 3. 🧠 Claude – `EwigfelsSpellCasterComponent.{h,cpp}`: Salve, `ground`, Zielpunkt an `ExecuteDelivery`, Multicast für Boden-Effekt.
- [x] 4. 🧠 Claude – `EwigfelsSpellEffects.cpp`: `interrupt`, `to_caster`.
- [x] 5. 🧠 Claude – `Scripts/Tools/validate_combat.py` + `docs/SPELL_FORMAT.md`: neue Felder erlauben und beschreiben.
- [x] 6. `Content/Data/Spells/Status.json` – drei Status ans Ende von `statuses` anhängen (Format wie die vorhandenen):
  - `timeslowed`: name de „Zeitlupe“ / en „Slowed Time“, duration 3.0, move_speed_mult 0.2, action_speed_mult 0.3, color `#B9A7FF`, look `tint`
  - `frostglide`: name de „Reifgleiten“ / en „Rime Glide“, duration 3.0, move_speed_mult 1.7, color `#BFF3FF`, look `tint`
  - `mirrored`: name de „Spiegelnd“ / en „Mirroring“, duration 2.0, reflects_projectiles true, color `#E8F4FF`, look `rings`
  – Prüfung: `python Scripts/Tools/validate_combat.py` endet mit „0 Fehler“.
- [x] 7. `Content/Data/Spells/Kampfweisen3.json` – neue Datei anlegen, Aufbau genau wie `Kampfweisen2.json` (`{"_doc": "...", "spells": [ ... ]}`), `_doc` = „Kampfweisen, Gruppe 3 (10 Weisen aus dem Kern-Katalog, neue Bausteine: Abpraller, Salve, Boden, Unterbrechen, Spiegeln). Format: docs/SPELL_FORMAT.md.“ Darin die Weisen 1–4 aus der Tabelle unten. Felder je Weise in dieser Reihenfolge: id, catalog_id, name{de,en}, incantation, school, chord, unlock „akt1“, cost, cooldown, cast_time, recovery, hands, _doc, delivery, effects, vfx{color, scale}, anim{gesture}, description{de}. `_doc` und `description.de` = Text aus Spalte „Beschreibung“. – Prüfung: Validator 0 Fehler.
- [x] 8. `Content/Data/Spells/Kampfweisen3.json` – Weisen 5–7 anhängen. – Prüfung: Validator 0 Fehler.
- [x] 9. `Content/Data/Spells/Kampfweisen3.json` – Weisen 8–10 anhängen. – Prüfung: Validator 0 Fehler, `python Scripts/Tools/validate_spells.py --write-doc` 0 Fehler.
- [ ] 10. 🧠 Claude – `Source/EwigfelsEditor/Private/EwigfelsSpellVfx.cpp`: Niagara-Rezepte für die 10 Weisen; Test-Befehl `Ewigfels.Test.Weisen` ohne Argumente auf Gruppe 3 umstellen.
- [ ] 11. 🧠 Claude – Am PC bauen, Tests, Screenshots, `PROGRESS.md` + `TODO.md`.

- [x] 12. `Content/Data/Spells/Kampfweisen3.json` – bei jeder Weise in `description` nach `"de": "…"` ein `"en": "…"` mit der englischen Übersetzung ergänzen. Nur `description` ändern, sonst nichts. Wörterliste siehe unten. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
- [x] 13. `Content/Data/Spells/Kampfweisen2.json` – genauso wie Schritt 12 (12 Weisen). – Prüfung: Validator 0 Fehler.
- [x] 14. `Content/Data/Spells/Kampfweisen.json` – genauso wie Schritt 12 (4 Weisen). – Prüfung: Validator 0 Fehler.
- [x] 15. `Content/Data/Spells/Grundweisen.json` – genauso wie Schritt 12 (6 Weisen). – Prüfung: Validator 0 Fehler.
- [x] 16. ~~entfällt~~ (Gegnerweisen haben keine Beschreibung, die KI hat zu Recht nichts geändert) `Content/Data/Spells/Gegnerweisen.json` – genauso wie Schritt 12 (4 Weisen). – Prüfung: Validator 0 Fehler.

## Wörterliste Englisch (Schritte 12–16)
Kurz und spielerisch, wie eine Zauberbuch-Karte, ein bis zwei Sätze, Zahlen und Zeiten genau übernehmen (×2 bleibt ×2, „1 s“ wird „1 s“).
Weise = air (Mehrzahl airs) · Atem = Breath · Zaubernde/du = you · Gegner = foes · Grundton-Namen (Glut, Firn, Strom, Hall, Grund, Quell, Wachs) bleiben deutsch · Gefroren = Frozen · Unterkühlt = Chilled · Brennen = Burning · Betäubt = Stunned · Nass = Wet · Schweben = lifted · Schild = shield · Reinklang (Parade) = Pure Chord (parry) · Missklinger = Discordants.

## Tabelle der 10 Weisen (Schritte 7–9)
Schreibweise: `delivery` und `effects` genau so als JSON übernehmen. school groß wie in Kampfweisen2.json („Schlag“, „Schutz“, „Elementar“). hands: „one“ oder „two“.

| # | id | catalog_id | name de / en | incantation | school | chord | cost | cooldown | cast_time | recovery | hands | gesture | vfx.color | scale |
|---|----|----|----|----|----|----|----|----|----|----|----|----|----|----|
| 1 | prellschlag | K05 | Prellschlag / Ricochet Note | Resilivox | Schlag | Strom, Hall, Glut | 15 | 4 | 0.15 | 0.3 | one | flick | #FFD36B | 0.8 |
| 2 | pfeilnote | K07 | Pfeilnote / Arrow Note | Sagittonus | Schlag | Strom, Firn, Hall | 20 | 5 | 0.45 | 0.3 | one | stiff | #A8E6FF | 0.7 |
| 3 | trommelfeuer | K08 | Trommelfeuer / Drumfire | Crebritonus | Schlag | Glut, Grund, Quell | 18 | 10 | 0.1 | 0.6 | two | twitch | #FF9A4D | 0.5 |
| 4 | stosskadenz | K09 | Stoßkadenz / Strike Cadence | Cadentrius | Schlag | Grund, Glut, Strom | 15 | 6 | 0.08 | 0.25 | one | punch | #FFB070 | 1.0 |
| 5 | spiegelklang | K14 | Spiegelklang / Mirror Tone | Speculasonus | Schutz | Hall, Hall, Quell | 20 | 10 | 0.1 | 0.2 | one | rub | #E8F4FF | 1.0 |
| 6 | gegenklang | K20 | Gegenklang / Counter Tone | Contrasonus | Schutz | Hall, Hall, Firn | 15 | 8 | 0.05 | 0.2 | one | flick | #D9E8FF | 0.6 |
| 7 | stillpunkt | K24 | Stillpunkt / Still Point | Quietempus | Schutz | Firn, Firn, Hall | 50 | 40 | 0.5 | 0.4 | two | clap | #B9A7FF | 1.2 |
| 8 | reifpfad | K31 | Reifpfad / Rime Path | Pruinovia | Elementar | Firn, Strom, Firn | 10 | 8 | 0.1 | 0.1 | one | slam | #BFF3FF | 1.0 |
| 9 | funkenregen | K32 | Funkenregen / Spark Rain | Scintipluvia | Elementar | Glut, Glut, Hall | 30 | 14 | 0.4 | 0.4 | two | lift | #FF7A2E | 1.1 |
| 10 | erdweise | K33 | Erdweise / Earth Air | Terrasurgo | Elementar | Grund, Grund, Wachs | 25 | 8 | 0.3 | 0.35 | one | lift | #B08A5A | 1.0 |

delivery / effects / Beschreibung je Weise:
1. prellschlag – delivery `{"type":"projectile","speed":2600,"radius":18,"range":4500,"wall_bounces":3,"bounce_mult":1.2}` – effects `[{"type":"damage","amount":14,"element":"Strom"},{"type":"knockback","amount":120,"up":40}]` – „Klangball, der bis zu dreimal von Wänden abprallt. Jeder Abprall macht ihn 20 % stärker.“
2. pfeilnote – delivery `{"type":"projectile","speed":9000,"radius":8,"range":6000,"pierce":1}` – effects `[{"type":"damage","amount":30,"element":"Strom"},{"type":"status","status":"stunned","duration":1.0}]` – „Gespannter Fernschuss, sehr schnell und präzise, durchschlägt ein Ziel und betäubt 1 s.“
3. trommelfeuer – delivery `{"type":"projectile","speed":3800,"radius":10,"range":2600,"burst":8,"burst_interval":0.07,"spread":7}` – effects `[{"type":"damage","amount":4,"element":"Glut"},{"type":"knockback","amount":40,"up":0}]` – „Salve aus acht kleinen Trommelschlägen, gut gegen Schwärme.“
4. stosskadenz – delivery `{"type":"cone","range":260,"angle":70,"chain":3,"chain_window":0.7}` – effects `[{"type":"damage","amount":10,"element":"Grund"},{"type":"knockback","amount":520,"up":180,"chain_end_only":true},{"type":"restore_atem","amount":12,"to_caster":true,"chain_end_only":true}]` – „Drei Handstöße im Takt, jeder mit eigenem Ton. Der dritte schleudert weg und gibt Atem zurück.“
5. spiegelklang – delivery `{"type":"self"}` – effects `[{"type":"status","status":"mirrored","duration":2.0}]` – „Deine Hand wird zum Spiegel: 2 s lang prallen alle feindlichen Geschosse zu ihrem Absender zurück.“
6. gegenklang – delivery `{"type":"projectile","speed":7000,"radius":14,"range":3500}` – effects `[{"type":"damage","amount":6,"element":"Hall"},{"type":"interrupt","amount":0.4,"status":"stunned","duration":2.0}]` – „Scharfer Gegenton: unterbricht eine gegnerische Weise im Aufbau. Wer unterbrochen wird, ist 2 s betäubt.“
7. stillpunkt – delivery `{"type":"area","radius":400}` – effects `[{"type":"status","status":"timeslowed","duration":3.0}]` – „Lautlose Blase von 4 m: alles außer dir bewegt sich 3 s in Zeitlupe.“
8. reifpfad – delivery `{"type":"self"}` – effects `[{"type":"status","status":"frostglide","duration":3.0}]` – „Eisbahn unter deinen Füßen: 3 s schnelles Gleiten.“
9. funkenregen – delivery `{"type":"ground","radius":350,"range":2500,"delay":0.5,"ticks":6,"tick_interval":0.35}` – effects `[{"type":"damage","amount":6,"element":"Glut"},{"type":"status","status":"burning","duration":2.0}]` – „Glutregen auf eine Fläche am Zielpunkt, zündet alles an, was darin steht.“
10. erdweise – delivery `{"type":"ground","radius":180,"range":2000,"delay":0.25,"ticks":1,"tick_interval":0.3}` – effects `[{"type":"damage","amount":22,"element":"Grund"},{"type":"knockback","amount":0,"up":750}]` – „Felsdorn schießt am Zielpunkt aus dem Boden und schleudert Gegner hoch.“

## Fallen
- JSON: keine Kommas nach dem letzten Element, deutsche Umlaute direkt (UTF-8), Zahlen ohne Anführungszeichen.
- Zauberworte nicht ändern (keine Begriffe aus fremden Marken, der Validator sperrt sie).
- Gesten nur: flick, punch, stiff, clap, lift, slam, grab, rub, twitch.
- Kein Feld erfinden, das nicht in der Tabelle steht.

## Fertig, wenn
- `validate_combat.py`, `validate_spells.py --write-doc`, `validate_data.py`: 0 Fehler
- Build am PC grün, alle Automation-Tests grün
- `Ewigfels.Test.Weisen` zeigt für alle 10 Weisen Wirkung + Bild
