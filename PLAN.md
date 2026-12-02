# PLAN: Erste echte Effekte aus Niagara Examples (4 Weisen)
Ziel: 4 Selbst-/Kreis-Weisen bekommen statt Platzhalter einen fertigen Effekt aus `/Game/NiagaraExamples`, eingefärbt mit `User.Color`.  ·  Nicht anfassen: C++, `Content/Data/Spells/Katalog/*`, alle Felder außer `vfx`.

## Schritte
- [x] 1. 🧠 Claude – `vfx.duration` (Endlos-Effekte nach N s ausblenden), Selbst-Weisen hängen den Effekt an die Figur, Validator.
- [ ] 2. `Content/Data/Spells/Kampfweisen3.json` – bei der Weise `spiegelklang` im Objekt `vfx` zwei Felder ergänzen: `"niagara": "/Game/NiagaraExamples/FX_Player/NS_Player_Buff_Looping.NS_Player_Buff_Looping"` und `"duration": 2.0`. `color` und `scale` bleiben. – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
- [ ] 3. `Content/Data/Spells/Kampfweisen3.json` – bei der Weise `reifpfad` im Objekt `vfx` ergänzen: `"niagara": "/Game/NiagaraExamples/FX_Player/NS_Player_DeBuff_Looping.NS_Player_DeBuff_Looping"` und `"duration": 3.0`. – Prüfung: Validator 0 Fehler.
- [ ] 4. `Content/Data/Spells/Kampfweisen3.json` – bei der Weise `stillpunkt` im Objekt `vfx` ergänzen: `"niagara": "/Game/NiagaraExamples/FX_Misc/NS_Boundary_Sphere.NS_Boundary_Sphere"` und `"duration": 3.0`. – Prüfung: Validator 0 Fehler.
- [ ] 5. `Content/Data/Spells/Kampfweisen2.json` – bei der Weise `atemwende` im Objekt `vfx` ergänzen: `"niagara": "/Game/NiagaraExamples/FX_Player/NS_Player_Teleport_In.NS_Player_Teleport_In"` und `"duration": 1.5`. – Prüfung: Validator 0 Fehler.
- [ ] 6. `CREDITS.md` – in der Tabelle bzw. Liste der Assets (gleiches Format wie der Eintrag „Paragon: Gideon“) einen Eintrag ergänzen: Name „Niagara Examples Pack“, Quelle „Epic Games, Fab (https://www.fab.com/listings/0e188eca-4e54-4fb2-a9ed-d8b8a565e600)“, Lizenz „Fab Standard License (nur in Unreal Engine)“, Nutzung „Grundlage für Zauber-Effekte, liegt unter Content/NiagaraExamples (nicht im Git)“. – Prüfung: Datei enthält „Niagara Examples Pack“.
- [ ] 7. 🧠 Claude – Am PC bauen, `Ewigfels.Test.Weisen spiegelklang reifpfad stillpunkt atemwende quit`, Bilder ansehen.

## Fallen
- Pfade exakt übernehmen (mit `.NS_…` am Ende), Groß-/Kleinschreibung beachten.
- Nur das `vfx`-Objekt der genannten Weise ändern, JSON gültig halten (Komma zwischen den Feldern).

## Fertig, wenn
- Validator 0 Fehler, Build grün, Bilder zeigen die neuen Effekte in den Zauberfarben.
