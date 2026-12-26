# SPELL_FORMAT – Kampfwerte für Siegel, Status und Gegner

Technisches Format für alles, was im Kampf wirkt (Phase 3). Das **Design** der 430 Siegel steht in [WEISEN.md](WEISEN.md) und im Katalog (`Content/Data/Spells/Katalog/`). Diese Datei beschreibt die **spielbaren Werte**, die der C++-Lader liest.

- Lader: `UEwigfelsSpellSubsystem` (Siegel, Status, Start-Ausrüstung), `UEwigfelsCreatureSubsystem` (Gegner).
- Ordner: `Content/Data/Spells/**/*.json` (ohne `Katalog/`) und `Content/Data/Creatures/**/*.json`. Jede Datei darf `spells`, `statuses` und `loadout` enthalten.
- Prüfen (auch in der Cloud): `python Scripts/Tools/validate_combat.py`. Selbsttest: `python Scripts/Tools/test_validate_combat.py`.
- Im Spiel neu laden ohne Neustart: Konsole `Ewigfels.Spells.Reload`, Liste: `Ewigfels.Spells.List`, `Ewigfels.Creatures.List`.
- Felder mit `_` am Anfang sind Kommentare. Unbekannte Felder (z. B. `learn`, `combo` aus dem Katalog) landen in `Extra` und gehen nicht verloren.

## 1. Siegel (`spells[]`)

```json
{
  "id": "glutweise",               // feste ID, klein, ohne Leerzeichen
  "catalog_id": "K25",             // Verweis auf das Kernsiegel im Katalog (Gefüge + Name werden verglichen)
  "kind": "kern",                  // kern | alltag | koop | gegner  (Standard: kern)
  "name": { "de": "Glutsiegel", "en": "Ember Air" },
  "incantation": "Ardesignum",      // Zauberwort, lateinisch klingend, selbst erfunden (Prüfskript sperrt fremde Marken)
  "description": { "de": "…", "en": "…" },
  "school": "Elementar",
  "chord": ["Glut", "Glut", "Strom"],   // genau 3 Grundrunen; bei kind=gegner optional
  "unlock": "akt1",                // start | akt1…akt5 | hidden (nur als Konter/intern)
  "cost": 18,                      // Atem
  "cooldown": 3.5,                 // Sekunden
  "cast_time": 0.3,                // Ausholen bis zum Auslösen (Sek.), wird durch Status verlangsamt
  "recovery": 0.3,                 // Nachlauf (Sek.)
  "hands": "one",                  // one | two  (zwei Hände = langsamer laufen beim Zaubern)
  "unblockable": false,            // true = rotes Warnsymbol: Schild/Parade greifen nicht, nur Ausweichen (für Gegnerangriffe)
  "category": "kraft",             // kontrolle (gelb) | kraft (violett) | schaden (rot) | alle: bricht Farbschilde derselben Farbe; leer = Grundangriff, bricht nichts
  "delivery": { "type": "projectile", … },   // wie das Siegel ankommt, §1.1
  "effects": [ … ],                // was beim Treffer passiert, §1.2
  "recast": { "window": 4, "effects": [ … ] },   // zweiter Druck auf gehaltene Ziele (Haltesiegel → Schmettern), §1.3
  "on_land": [ … ], "land_radius": 280,          // wirkt beim Aufprall eines geschleuderten/geschmetterten Ziels, §1.3
  "on_parry": [ … ],               // nur Schild: Effekte bei gelungener Parade
  "counter_spell": "reinklang_konter",       // nur Schild: wird nach der Parade automatisch ausgelöst
  "vfx": { "color": "#FF8A2A", "glow_color": "#…", "spark_color": "#…", "scale": 0.9, "shape": "orb",
           "beam_style": "bolt", "niagara": "/Game/VFX/…", "impact_niagara": "/Game/VFX/…" },
  "anim": { "montage": "/Game/Animations/Magic/AM_Magic_Glutweise", "gesture": "rub" },
  "sfx":  { "cast": "/Game/Audio/…", "impact": "/Game/Audio/…" }
}
```

**Jedes Siegel individuell (Ziel für alle ~430):** eigene Wirkung (Effekt-Baukasten §1.2/§1.3), eigene Farbe, eigene Geste, eigenes Zauberwort.

- **Farben aus dem Gefüge:** 1. Grundrune = Kern (`color`), 2. = Glühen/Saum (`glow_color`), 3. = Funken/Splitter (`spark_color`). Jedes Feld in `vfx` überschreibt einzeln. Niagara bekommt `User.Color`; Gegnersiegel ohne Gefüge nehmen überall `color`.
- **Geste:** `anim.gesture` = `flick` (Schnippen), `punch` (Stoß), `stiff` (Finger spreizen), `clap` (Klatschen), `lift` (Hand hebt), `slam` (Faust runter), `grab` (Greifen + Reißen), `rub` (Finger reiben + Wurf), `twitch` (Zucken). Ohne eigene `montage` spielt das Spiel `/Game/Animations/Magic/Gesten/AM_Geste_<gesture>`; die Zweitwirkung (`recast`) spielt immer `slam`.
- **Neuer Look (5 Phasen, docs/ZAUBER_LOOK.md):** `vfx.charge_niagara` (Laden, hängt am Finger-Socket), `vfx.release_niagara` (Mündungsblitz an der Hand), `vfx.niagara`/`impact_niagara` (Flug/Strahl, Einschlag), `vfx.decal` + `decal_size` (Brandfleck, Nachglühen). Mit `charge_niagara` hängt auch der Strahl an der Fingerspitze. `anim.release` = `notify`: Auslösen im Moment des Anim Notify „Zauber los“ der Geste (`cast_time` ist dann nur die Obergrenze).
- **Strahl-Look:** `beam_style` `bolt` (Zickzack-Blitz mit Ästen) oder `tether` (ruhiges, pulsierendes Lichtband, z. B. Zugstrahl).

Fehlt ein Niagara-System oder eine Montage, nimmt das Spiel einen Platzhalter (leuchtende Form in `vfx.color`, Körper-Pose). Man kann also Werte testen, bevor es Effekte gibt. `shape`: `orb` (Kugel), `lance`/`cylinder`, `cone`, `cube`.

### 1.1 `delivery`

| type | Felder (Standard) | Wirkung |
|---|---|---|
| `projectile` | `speed` 3000, `radius` 15, `range` 3000, `homing` 0–1 (0), `gravity` (0), `chain` (1), `chain_window` 0.6, `pierce` (0), `explode_radius` (0) | Geschoss aus den Fingern. `chain` = Schlagkette (z. B. 3er-Funken), `pierce` = durchschlägt n Gegner, `explode_radius` = Flächenschaden beim Aufprall |
| `beam` | `range` 3000, `radius` 15, `chain` (1), `chain_window` 0.6, `pierce` (0), `bounces` (0), `bounce_range` 900 | `bounces` = springt vom Ziel auf so viele weitere Gegner (Kettenblitz, Sturmsiegel). Sofortiger Strahl aus den Fingern bis zur ersten Wand (Funkenstoß als Blitz). Trifft das erste feindliche Ziel, mit `pierce` weitere dahinter. Optik: `vfx.niagara` bekommt den Endpunkt als `User.BeamEnd` (Vektor); ohne Niagara-System zeichnet das Spiel einen flackernden Blitz mit Verästelungen. Getroffene KI-Gegner frieren kurz ein (Treff-Stopp), der Wirkende bekommt einen Kamerastoß |
| `cone` | `range`, `angle` 60 | Kegel vor der Figur (Hammerglanz) |
| `area` | `radius` | Kreis um die Figur |
| `shield` | `parry_window` 0.2, `block_atem_per_damage` 0.5, `block_damage_mult` 0.2, `radius` | Halten = blocken (kostet Atem pro Schaden), im Fenster nach dem Hochnehmen = Parade |
| `self` | – | Wirkt nur auf die Zaubernde (Heilung, Atem) |
| `ground` | `radius`, `range` (max. Abstand zum Zielpunkt), `delay` (0), `ticks` (1), `tick_interval` 0.5 | Fläche am Zielpunkt auf dem Boden: Vorwarnung sofort, nach `delay` s wirken die Effekte `ticks`-mal auf alle im Kreis (Funkenregen, Erdweise). Optik: `vfx.niagara` beim Wirken am Boden, `vfx.impact_niagara` bei jeder Wirkung |
| `ally` | `range` | Wirkt auf den angepeilten Mitspieler oder Begleiter, sonst auf die Zaubernde (Schutzkreis) |
| `touch` | `range` | Lichtfaden zum Ding im Blick (`UEwigfelsSpellTargetComponent`), sonst zum Gegner. Nur für `levitate`, `repair`, `unlock`, `resize`, `memory`, `rewind`, `transform` |
| `object` | `object`, `duration`, `range` (0 = bei der Zaubernden), `radius`, `count`, `creature`, `repels` | Stellt etwas in die Welt (`AEwigfelsSpellObject`), je Zaubernde und Siegel nur eins. `effects` ist nicht nötig, wirkt sonst einmal auf Gegner im `radius` |

`object`: `wall` (hält Geschosse und Figuren auf, `radius` = halbe Breite; Glut macht sie zur Feuerwand), `ward` (Fraktion `repels` kommt nicht hinein), `mist` (nimmt Gegnern die Sicht; Glut lässt ihn verdampfen und betäubt), `lure` (Gegner ohne Ziel in Hörweite `radius` gehen nachsehen), `double` (Lichtbild, auf das alle losgehen), `helper` (`count` Wesen vom Typ `creature` kämpfen mit).

Zusatz für `projectile`: `wall_bounces` (0) = so oft prallt das Geschoss von Wänden ab, `bounce_mult` (1) = Schadensfaktor je Abprall (Prellschlag); `burst` (1) = Salve aus so vielen Geschossen, `burst_interval` 0.08 s Abstand, `spread` (0) Grad Streuung (Trommelfeuer). Jeder Schuss einer Salve zielt neu.

### 1.2 `effects[]`

| type | Felder | Wirkung |
|---|---|---|
| `damage` | `amount`, `element` (Grundrune), `bonus {if_status, mult, consume}` | Schaden; Bonus z. B. ×2,5 gegen `frozen` und Eis zerbricht (`consume`) |
| `status` | `status`, `duration` | Status aus §2 setzen |
| `knockback` | `amount`, `up` | wegstoßen |
| `pull` | `amount` | heranziehen |
| `restore_atem` | `amount` | Atem zurück |
| `heal` | `amount` | Leben zurück |
| `stagger_attacker` | `amount` (Sek.) | Angreifer taumelt (bei Parade) |
| `lift` | `amount` (Höhe cm), `duration` | hebt das Ziel hoch und hält es in der Luft (Status `lifted`, Schweberinge) |
| `slam` | `amount` (cm/s nach unten) | schmettert ein gehaltenes Ziel zu Boden; beim Aufprall wirkt `on_land` |
| `interrupt` | `amount` (Taumeln in s), `status`, `duration` | bricht ein Siegel ab, die das Ziel gerade aufbaut; `status` wirkt nur, wenn wirklich etwas abgebrochen wurde (Gegenzeichen) |
| `blink` | `amount` (cm) | versetzt das Ziel in Laufrichtung; Wände halten auf, Figuren und Actors mit dem Tag `Gitter` nicht (Nachbildschritt) |
| `link` | `amount` (Anteil 0–1), `duration`, `status` | verbindet das Ziel mit dem nächsten Gegner in 10 m: Schaden springt anteilig über (Fesselkanon) |
| `levitate`, `repair`, `unlock` | – | Fass/Kiste heben und werfen, Zerbrochenes ganz machen, Runenschloss öffnen |
| `resize` | `duration` | Ding halb, beim nächsten Mal doppelt so groß |
| `memory` | – | spielt die Erinnerung `MemoryId` aus `Content/Data/World/Erinnerungen.json` |
| `rewind` | `amount` (Taumeln s), `duration` | Ding `duration` s wieder ganz oder zurück an seinen Platz; Gegner dorthin, wo er vor 5 s war |
| `transform` | `amount` (höchstes Leben), `status`, `duration` | Status nur auf schwache Gegner, nie auf Bosse (Formwandel) |
| `calm` | `status`, `duration` | Status nur auf Kreaturen mit `"animal": true` (Lockruf) |

Jeder Effekt kann `"to_caster": true` bekommen: Er wirkt dann bei jedem Treffer auf die Zaubernde statt aufs Ziel (z. B. `restore_atem` beim dritten Stoß der Stoßkette).

Jeder Effekt kann `"chain_end_only": true` haben: wirkt nur beim letzten Schlag einer Kette.

### 1.3 Zweitwirkung und Aufprall

- `recast {window, effects}`: Hält das Siegel ein Ziel (`lift`), löst der nächste Druck derselben Taste innerhalb von `window` s die `effects` auf alle gehaltenen Ziele aus – ohne Atem und Abklingzeit. Hält sie niemanden mehr, wird ganz normal neu gewirkt.
- `on_land` + `land_radius`: Wird ein Ziel von diesem Siegel geschmettert (`slam`) oder gestoßen (`knockback`), wirken diese Effekte beim Bodenkontakt am Ziel und an allen Gegnern im Radius. Dazu gibt es Druckring, Funken und Kamerazittern.

## 2. Status (`statuses[]`)

```json
{ "id": "chilled", "name": {"de": "Unterkühlt", "en": "Chilled"}, "duration": 3.0,
  "damage_per_second": 0, "move_speed_mult": 0.55, "action_speed_mult": 0.75, "atem_regen_mult": 1,
  "stops_actions": false, "cancels": ["burning"], "escalate_at": 3, "escalate_to": "frozen", "color": "#9AD8FF" }
```

- Erneutes Setzen verlängert und zählt Stapel hoch. Bei `escalate_at` Stapeln wird daraus `escalate_to` (3× Unterkühlt = Gefroren).
- `cancels` hebt andere Status auf (Feuer taut Eis).
- `look`: wie der Status am Ziel aussieht – `ice` (Eisblock, Animation bleibt stehen), `notes` (kreisende Runen über dem Kopf), `flames` (flackernde Flammen), `rings` (Schweberinge), `tint` (nur Farbe im HUD). Farbe = `color`.
- `reflects_projectiles: true`: Feindliche Geschosse prallen an der Trägerin ab und fliegen zum Absender zurück, sie gehören dann ihr (Spiegelschein, Status `mirrored`).
- Bewegung und Tarnung: `fall_speed` (sinkt höchstens so schnell), `climb_speed` (haftet beim Sprung gegen eine Wand und klettert), `hidden` + `ambush_mult` (Gegner bemerken die Trägerin erst aus gut 2 m; endet beim ersten Zauber auf andere, der erste Treffer zählt `ambush_mult`-fach), `reveal_radius` (Actors mit `UEwigfelsRevealComponent` werden für diese Spielerin sichtbar), `shy_faction` (Wesen dieser Fraktion werden in ihrer Nähe langsam). Looks dazu: `lantern`, `veil`.
- Verhalten: `calms` (sucht kein Ziel), `flees` (läuft weg, statt anzugreifen). Look `critter` (Hoppeltier statt der Figur).
- Schutz: `damage_taken_mult` (0,2 = nur ein Fünftel Schaden), Look `shell`.
- Vorhanden: `burning` (flames), `chilled`, `frozen` (ice), `wet`, `stunned` (notes), `cursed`, `lifted` (rings, von `lift` gesetzt). Von Akt-1-Gegnern: `spored` (Zaubern langsamer), `muted` (Zaubern halb so schnell, kein Atem zurück), `snared` (kaum laufen).

## 3. Start-Ausrüstung (`loadout`)

`"loadout": ["funkenstoss", "glockenschild", "hammerton", …]` – Start-Belegung: Basis-Siegel (linke Maus / RT), Schild (rechte Maus / LT), danach **16 Siegel = 4 Sets × 4 Plätze** der Reihe nach (Set 1 Platz 1–4, Set 2 …; Tasten 1–4, Controller RB + Y/B/A/X, Set wechseln F1–F4 / Mausrad / Steuerkreuz). Fehlende Plätze bleiben leer, mehr als 16 werden ignoriert. Im Spiel belegt der Spieler im **Zauberbuch** (B / Menü-Taste) alle 4 Sets aus seinen gelernten Siegeln (`UEwigfelsSpellCasterComponent::RequestSetSlot`, server-autoritativ; gelernt = `KnownSpells`, in der Testarena alle Siegel ohne `"unlock": "hidden"` und ohne `"kind": "gegner"`). Steuerung: `docs/STEUERUNG.md`.

## 4. Gegner (`creatures[]` in `Content/Data/Creatures/`)

```json
{ "id": "Fluchsaenger", "name": {"de": "Fluchzeichner", "en": "Hexscribe"},
  "faction": "Runenbrecher", "behavior": "ranged",      // melee | ranged | dummy
  "health": 60, "walk_speed": 240, "run_speed": 420,
  "aggro_radius": 3200, "attack_range": 2200, "preferred_range": 1300, "flee_range": 420,
  "spells": ["fluch_kugel", "fluch_kreis"],              // Gegnersiegel (kind: gegner)
  "element_mult": { "Glut": 1.5 },                       // Schwächen/Resistenzen
  "stagger_threshold": 12,                               // so viel Schaden auf einmal = Taumeln
  "look": { "body": "#1E1426", "accent": "#8A4DFF", "eyes": "#C9A2FF", "height": 1.1, "hood": true,
            "mesh": "/Game/…", "anim_class": "/Game/….…_C" } }
```

- `id` ist zugleich das Quest-Ziel: `{"kind": "defeat", "target": "Fluchsaenger"}`.
- Fernkämpfer: `flee_range` < `preferred_range` ≤ `attack_range` (prüft das Skript).
- **Die ersten zwei `spells` wählt die KI nach Entfernung.** Nahkampf: der erste bis `attack_range` + 20 cm, der zweite von `attack_range` + 40 bis 430 cm. Fernkampf: der erste bis `attack_range`, der zweite nur, wenn man näher als `flee_range` kommt. Das Prüfskript warnt, wenn ein Angriff nicht so weit trifft (bei sehr großen und sehr kleinen Gegnern zählt der Höhenunterschied mit).
- Große, langsame oder feststehende Bosse sind `ranged`: von weitem Geschoss oder Bodenfläche, aus der Nähe der Rundumschlag.
- `anim_sets` gelten nur für die eigene Datei. `look.height` 0,4–3.
- `look.body_mesh`: Körper ohne Knochen aus `Scripts/Blender/kreaturen.py` (Import: `Scripts/Python/build_kreaturen.py`), eingefärbt mit `body`/`accent`/`eyes`. `look.motion`: `hop` (hüpft), `float` (schwebt, läutet), `stomp` (stapft), `sway` (wiegt sich), `trot` (trabt), `slither` (schlängelt). Fehlt das Modell, steht der Platzhalter aus Grundformen da.
- Dateien: `Phase3_Gegner.json` (Testarena), `Akt1_Gegner.json` (alle Gegner und Bosse aus Akt 1, Angriffe in `Spells/Akt1_Gegnerweisen.json`), `Akt2_Gegner.json` (ebenso für Akt 2). Das Prüfskript listet Quest-Gegner auf, die noch keine Werte haben.
- Ab dem dritten Eintrag sind es **Spezialangriffe**: sobald nachgeladen, in Reichweite und in Sicht (`cooldown` mindestens 4).
- **Boss-Phasen, Aufgeben, Brut** (`UEwigfelsBossComponent`), alles optional:

```json
"phases": [
  { "at": 0.6, "name": {"de": "…", "en": "…"},           // beginnt bei 60 % Leben; 1.0 = zu Kampfbeginn
    "spells": ["a", "b", "spezial"],                      // ersetzt spells (fehlt = bleibt)
    "speed_mult": 1.2, "ward": "kraft",                   // Tempo, neuer Farbschild
    "invulnerable": 1.2,                                  // Umbruch in s: reglos und unverwundbar
    "summon": {"creature": "Novize", "count": 2, "bound": true} } ],   // bound = Marionette, fällt mit dem Meister
"surrender": { "at": 0.15, "chance": 0.5, "stay": false, "text": {"de": "…", "en": "…"} },
"on_death_spawn": { "creature": "Pilzbrut", "count": 5 }
```

  `at` fällt von Phase zu Phase, keine Phase lässt sich mit einem großen Treffer überspringen. `surrender` ohne `chance` gilt immer (der Gegner ist dann nicht tötbar), mit `chance` wird je Gegner gewürfelt. Aufgeben zählt als `defeat`; `stay` lässt ihn für die Mission knien, sonst ist er nach 9 s weg. Missionen können `Surrender()` auch direkt rufen.
- Nahkämpfer greifen höchstens zu zweit gleichzeitig an (Kampf-Regie), die anderen kreisen.

## 5. Mehrspieler-Regel

Alle Werte wirken nur auf dem Server: Schaden, Status, Atem und Abklingzeiten werden dort berechnet und an alle repliziert. Clients schicken nur „ich will Siegel X zaubern“. Ein neues Siegel braucht deshalb keinen eigenen Netzwerk-Code, solange sie mit den Bausteinen oben auskommt. Neue Effekt- oder Delivery-Typen werden in `EwigfelsSpellEffects.cpp` bzw. `EwigfelsSpellCasterComponent.cpp` ergänzt und hier eingetragen.
