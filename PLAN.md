# PLAN: Echte Effekte aus Niagara Examples für 17 weitere Weisen
Ziel: Einschläge, Strahlen und Flächen von 17 Weisen nutzen fertige Effekte aus `/Game/NiagaraExamples`, eingefärbt in den Zauberfarben.  ·  Nicht anfassen: C++, `Content/Data/Spells/Katalog/*`, alle Felder außer `vfx`.

## Schritte
- [x] 1. 🧠 Claude – Farb-Brücke (Color Secondary, Flame/Burst/Jet/Flash Base Color, Spark Color Gain), `User.PositionTarget` = Strahl-Ende, `vfx.impact_duration`, Strahl-Effekte enden nach `vfx.duration`, Körper-Effekte hängen am Skelett-Mesh (Spiegelklang/Reifpfad waren deshalb unsichtbar).
- [ ] 2. `Content/Data/Spells/Grundweisen.json` – im `vfx`-Objekt dieser Weisen die Felder aus der Tabelle unten ergänzen: `funkenstoss`, `reinklang_konter`, `hammerton`, `glutweise`. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
- [ ] 3. `Content/Data/Spells/Kampfweisen.json` – genauso für `paukenschlag`, `sturmweise`. – Prüfung: Validator 0 Fehler.
- [ ] 4. `Content/Data/Spells/Kampfweisen2.json` – genauso für `bassbrecher`, `donnerkeil`, `felsfaust`, `glutpeitsche`. – Prüfung: Validator 0 Fehler.
- [ ] 5. `Content/Data/Spells/Kampfweisen3.json` – genauso für `prellschlag`, `pfeilnote`, `trommelfeuer`, `gegenklang`, `funkenregen`, `erdweise`. – Prüfung: Validator 0 Fehler.
- [ ] 6. 🧠 Claude – Am PC bauen, Weisen-Test mit Bildern, nachbessern.

## Tabelle (Schritte 2–5): Felder, die ins `vfx`-Objekt kommen
Vorhandene Felder (`color`, `scale`, `niagara` …) bleiben, nur diese Felder ergänzen. Hat eine Weise noch kein `vfx`-Objekt, eins anlegen.
Abkürzungen für die Pfade (immer den vollen Pfad eintragen):
- SB = `/Game/NiagaraExamples/FX_Sparks/NS_Spark_Burst.NS_Spark_Burst`
- EX = `/Game/NiagaraExamples/FX_Explosions/NS_Explosion_Small.NS_Explosion_Small`
- DE = `/Game/NiagaraExamples/FX_Explosions/NS_Dirt_Explosion_Small.NS_Dirt_Explosion_Small`
- FI = `/Game/NiagaraExamples/FX_Misc/NS_Fire.NS_Fire`
- FW = `/Game/NiagaraExamples/FX_Misc/NS_FireworkBurst.NS_FireworkBurst`
- TC = `/Game/NiagaraExamples/FX_Ribbons/NS_TeslaCoil.NS_TeslaCoil`
- MF = `/Game/NiagaraExamples/FX_Weapons/MuzzleFlashes/NS_MuzzleFlash.NS_MuzzleFlash`

| Datei | Weise | Felder |
|---|---|---|
| Grundweisen | funkenstoss | `"impact_niagara": SB` |
| Grundweisen | reinklang_konter | `"impact_niagara": FW` |
| Grundweisen | hammerton | `"niagara": DE` |
| Grundweisen | glutweise | `"impact_niagara": EX` |
| Kampfweisen | paukenschlag | `"niagara": FW` |
| Kampfweisen | sturmweise | `"niagara": TC`, `"duration": 0.4`, `"impact_niagara": SB` |
| Kampfweisen2 | bassbrecher | `"niagara": DE` |
| Kampfweisen2 | donnerkeil | `"impact_niagara": SB` |
| Kampfweisen2 | felsfaust | `"impact_niagara": DE` |
| Kampfweisen2 | glutpeitsche | `"impact_niagara": FI`, `"impact_duration": 1.2` |
| Kampfweisen3 | prellschlag | `"impact_niagara": SB` |
| Kampfweisen3 | pfeilnote | `"impact_niagara": MF` |
| Kampfweisen3 | trommelfeuer | `"impact_niagara": EX` |
| Kampfweisen3 | gegenklang | `"impact_niagara": FW` |
| Kampfweisen3 | funkenregen | `"niagara": FI`, `"duration": 2.6`, `"impact_niagara": SB` |
| Kampfweisen3 | erdweise | `"impact_niagara": DE` |

## Fallen
- Pfade als Text in Anführungszeichen, exakt mit `.NS_…` am Ende. Zahlen ohne Anführungszeichen.
- Nur das `vfx`-Objekt der genannten Weisen ändern, JSON gültig halten.

## Fertig, wenn
- Validator 0 Fehler, Build grün, Bilder zeigen die neuen Effekte in den Zauberfarben.
