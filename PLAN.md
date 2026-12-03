# PLAN: 6 Zauber pro Set (4 Sets × 6) + Finisher-Taste
Ziel: Immer 6 Weisen gleichzeitig sofort wirkbar (PC 1–6, Controller RB halten + Y/B/A/X/RT/LT), dazu der Finisher auf G / Y.  ·  Kern (🧠) ist fertig: `SlotsPerSet = 6`, HUD-Raute mit 6 Plätzen, Luftkombo-Bonus, Finisher-Logik.  ·  Nicht anfassen: `EwigfelsCharacterFinisher.cpp`, `EwigfelsComboComponent.*`, `EwigfelsSpellEffects.*`, `DrawSpellCluster` im HUD.

## Schritte
- [x] 1. 🧠 Claude – `SlotsPerSet = 6`, HUD-Raute (5/6 an den oberen Ecken), Luftkombo ×1,5 / ×1,25, Finisher-Logik.
- [x] 2. `Source/Ewigfels/Public/Character/EwigfelsInputSetup.h` – (a) unter `UPROPERTY() TObjectPtr<UInputAction> Spell4;` zwei Zeilen: `UPROPERTY() TObjectPtr<UInputAction> Spell5;` und `UPROPERTY() TObjectPtr<UInputAction> Spell6;` (b) unter `UPROPERTY() TObjectPtr<UInputAction> ToggleHelp;`: `UPROPERTY() TObjectPtr<UInputAction> Finisher;` – Prüfung: `grep -nE "Spell5|Spell6|Finisher"` = 3 Treffer.
- [x] 3. `Source/Ewigfels/Private/Character/EwigfelsInputSetup.cpp` – (a) unter der `S->Spell4 = MakeAction(...)`-Zeile nach gleichem Muster `S->Spell5` (`IA_Spell5`) und `S->Spell6` (`IA_Spell6`); unter der `S->ToggleHelp = MakeAction(...)`-Zeile `S->Finisher` (`IA_Finisher`), alle `EInputActionValueType::Boolean`.
  (b) unter `C->MapKey(S->Spell4, EKeys::Four);`: `C->MapKey(S->Spell5, EKeys::Five);` und `C->MapKey(S->Spell6, EKeys::Six);`
  (c) unter `S->LayerContext->MapKey(S->Spell4, EKeys::Gamepad_FaceButton_Left);`: `S->LayerContext->MapKey(S->Spell5, EKeys::Gamepad_RightTrigger);` und `S->LayerContext->MapKey(S->Spell6, EKeys::Gamepad_LeftTrigger);`
  (d) unter `C->MapKey(S->ToggleHelp, EKeys::H); // F1–F4 = Sets`: `C->MapKey(S->Finisher, EKeys::G);` und `C->MapKey(S->Finisher, EKeys::Gamepad_FaceButton_Top); // RB+Y = Weise 1 (Ebene hat Vorrang)`
  – Prüfung: `grep -nE "Spell5|Spell6|Finisher"` = 9 Treffer.
- [x] 4. `Source/Ewigfels/Public/Character/EwigfelsCharacter.h` – unter `void InputSpell4() { CastSlot(4); }`: `void InputSpell5() { CastSlot(5); }` und `void InputSpell6() { CastSlot(6); }`.
- [x] 5. `Source/Ewigfels/Private/Character/EwigfelsCharacter.cpp` – unter `Input->BindAction(S->Spell4, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputSpell4);` dieselbe Zeile für Spell5/InputSpell5 und Spell6/InputSpell6; unter der `BindAction(S->ToggleHelp, …)`-Zeile: `Input->BindAction(S->Finisher, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputFinisher);` – Prüfung: 3 neue Zeilen.
- [x] 6. `Source/Ewigfels/Private/UI/EwigfelsSpellbookComponent.cpp` – (a) `const FKey Numbers[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };` → `… EKeys::Four, EKeys::Five, EKeys::Six };` (b) in der `ActSwallow`-Liste ` EKeys::Five, EKeys::Six` entfernen (Komma davor mit). – Prüfung: `grep -n "EKeys::Six"` = 1 Treffer.
- [x] 7. `Source/Ewigfels/Public/UI/EwigfelsHUD.h` – im `enum class EAction` nach `Help,` den Wert `Finisher,` einfügen (gleiche Zeile).
- [x] 8. `Source/Ewigfels/Private/UI/EwigfelsHUD.cpp` – (a) `TEXT("RB + Y B A X")` → `TEXT("RB + Y B A X RT LT")`; (b) Tastatur `case A::QuickSlots:   return { TEXT("1–4"), …` → `TEXT("1–6")`; (c) `LOCTEXT("HQuick", "Weise 1–4 wirken")` → `"Weise 1–6 wirken"`; (d) Controller-Block unter `case A::Help:         return { TEXT("View"), Pill, 1 };`: `case A::Finisher:     return { TEXT("Y"), PadYellow, 0 };` (e) Tastatur-Block unter `case A::Help:         return { TEXT("H"), HudSoft, 2 };`: `case A::Finisher:     return { TEXT("G"), HudSoft, 2 };` (f) in `Rows` unter `{ EAction::Switch,       LOCTEXT("HSwitch", "Ziel wechseln") },`: `{ EAction::Finisher,     LOCTEXT("HFinisher", "Finisher (Leiste voll)") },` (g) Kommentar `// Darunter: die 4 Plätze des bearbeiteten Sets` → `die 6 Plätze`.
- [x] 9. `Content/Data/Spells/Grundweisen.json` – Feld `loadout` ersetzen durch genau diese 26 Einträge:
  `funkenstoss, glockenschild,` Set 1: `haltelied, ziehklang, hammerton, glutweise, frostweise, donnerkeil,` Set 2: `glutpeitsche, wiegenlied, paukenschlag, sturmweise, felsfaust, splitterchor,` Set 3: `wirbelflut, windstoss, bassbrecher, hagelchor, trommelfeuer, prellschlag,` Set 4: `spiegelklang, gegenklang, flutweise, funkenregen, erdweise, pfeilnote` – Prüfung: `python Scripts/Tools/validate_combat.py` 0 Fehler.
- [x] 10. `Source/Ewigfels/Private/Tests/EwigfelsPhase3Test.cpp` – die erwartete Loadout-Länge `18` → `26` (nur in der Zeile, die die Standard-Belegung prüft). `Source/Ewigfels/Private/Tests/EwigfelsCombatBasisTest.cpp`: Kommentar `Zauber-Sets (4 × 4)` → `(4 × 6)`; im Test `SpellSets`: `N[6]` → `N[8]` (Set 2 Platz 1 = 7. Weise; dazu `Old` um `TEXT("g")` nach `TEXT("f")` erweitern, Text "= 5. Weise" → "= 7. Weise", erwarteter Wert `TEXT("g")`), `N[10]` → `N[14]` (Set 3 leer).
- [x] 11. `docs/STEUERUNG.md` – überall „1–4“ bei den Weisen → „1–6“, „RB + Y/B/A/X“ → „RB + Y/B/A/X/RT/LT“, „4 Plätze“ → „6 Plätze“; im Abschnitt `## Kombo und Finisher` am Ende: `Finisher: **G** / Controller **Y**, sobald ein Segment voll ist (verbraucht alle vollen Segmente). Zauber-Kombo: Gegner, den eine andere Weise hochhält, nimmt ×1,5 Schaden, Gegner in der Luft ×1,25.`
- [x] 12. `PROGRESS.md` – unter der Zeile, die mit `| Kombo-Zähler` beginnt: `| 6 Weisen pro Set (4 × 6, PC 1–6, Controller RB + Y/B/A/X/RT/LT), Luftkombo-Bonus, Finisher „Lichtbruch“ (G / Y) | ✅ | ⬜ Build | ⬜ im Spiel prüfen |`
- [ ] 13. 🧠 Claude – Review, am PC bauen, Tests `Ewigfels.`

## Muster (Schritt 3a)
```cpp
	S->Spell4       = MakeAction(S, TEXT("IA_Spell4"), EInputActionValueType::Boolean);
	S->Spell5       = MakeAction(S, TEXT("IA_Spell5"), EInputActionValueType::Boolean);
```
Nur die genannten Stellen ändern, Tabs als Einrückung.
