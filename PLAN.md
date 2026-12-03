# PLAN: Finisher auf Taste legen (G / Controller Y)
Ziel: Der Finisher (Code fertig in `Source/Ewigfels/Private/Character/EwigfelsCharacterFinisher.cpp`, Funktion `AEwigfelsCharacter::InputFinisher`) bekommt eine Taste, steht in der Hilfe und in der Doku.  ·  Nicht anfassen: `EwigfelsCharacterFinisher.cpp`, `EwigfelsComboComponent.*`, alles unter `Magic/`.

## Schritte
- [x] 1. 🧠 Claude – Finisher-Logik (Server-RPC, Ziel, Schaden, Wegschleudern, Zeitlupe, Lichtbruch), Kombo-Leiste.
- [ ] 2. `Source/Ewigfels/Public/Character/EwigfelsInputSetup.h` – direkt unter der Zeile `UPROPERTY() TObjectPtr<UInputAction> ToggleHelp;` einfügen:
  `UPROPERTY() TObjectPtr<UInputAction> Finisher;` – Prüfung: `grep -n "Finisher" <Datei>` zeigt 1 Treffer.
- [ ] 3. `Source/Ewigfels/Private/Character/EwigfelsInputSetup.cpp` – (a) unter `S->ToggleHelp   = MakeAction(S, TEXT("IA_ToggleHelp"), EInputActionValueType::Boolean);` einfügen:
  `S->Finisher     = MakeAction(S, TEXT("IA_Finisher"), EInputActionValueType::Boolean);`
  (b) unter `C->MapKey(S->ToggleHelp, EKeys::H); // F1–F4 = Sets` einfügen:
  `C->MapKey(S->Finisher, EKeys::G);` und darunter `C->MapKey(S->Finisher, EKeys::Gamepad_FaceButton_Top); // RB+Y = Weise 1 (Ebene hat Vorrang)`
  – Prüfung: `grep -n "Finisher" <Datei>` zeigt 3 Treffer.
- [ ] 4. `Source/Ewigfels/Private/Character/EwigfelsCharacter.cpp` – unter der Zeile `Input->BindAction(S->ToggleHelp, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputToggleHelp);` einfügen:
  `Input->BindAction(S->Finisher, ETriggerEvent::Started, this, &AEwigfelsCharacter::InputFinisher);` – Prüfung: 1 neuer Treffer für `InputFinisher`.
- [ ] 5. `Source/Ewigfels/Public/UI/EwigfelsHUD.h` – im `enum class EAction` nach `Help,` den Wert `Finisher,` einfügen (gleiche Zeile). – Prüfung: `grep -n "Help, Finisher" <Datei>`.
- [ ] 6. `Source/Ewigfels/Private/UI/EwigfelsHUD.cpp` – drei Stellen:
  (a) in `GlyphInfo`, Controller-Block, unter `case A::Help:         return { TEXT("View"), Pill, 1 };`:
  `case A::Finisher:     return { TEXT("Y"), PadYellow, 0 };`
  (b) Tastatur-Block, unter `case A::Help:         return { TEXT("H"), HudSoft, 2 };`:
  `case A::Finisher:     return { TEXT("G"), HudSoft, 2 };`
  (c) in der Hilfe-Liste `Rows`, unter `{ EAction::Switch,       LOCTEXT("HSwitch", "Ziel wechseln") },`:
  `{ EAction::Finisher,     LOCTEXT("HFinisher", "Finisher (Leiste voll)") },`
  – Prüfung: `grep -n "Finisher" <Datei>` zeigt die 3 neuen Zeilen.
- [ ] 7. `docs/STEUERUNG.md` – im Abschnitt `## Kombo und Finisher` als letzte Zeile ergänzen:
  `Finisher: **G** / Controller **Y**, sobald mindestens ein Segment voll ist. Verbraucht alle vollen Segmente (1–3) – je mehr, desto mehr Schaden und Wucht. Trifft den Gegner vor dir, nicht blockbar.`
- [ ] 8. `PROGRESS.md` – unter der Zeile, die mit `| Kombo-Zähler` beginnt, eine Zeile einfügen:
  `| Finisher „Lichtbruch“ (G / Y): verbraucht volle Segmente, Schaden 70 je Segment, unblockbar, schleudert weg, Zeitlupe + Kamera-Ruck | ✅ | ⬜ Build | ⬜ im Spiel prüfen |`
- [ ] 9. 🧠 Claude – Review, am PC bauen, Tests `Ewigfels.`

## Muster (Schritt 3, so sieht es danach aus)
```cpp
	S->ToggleHelp   = MakeAction(S, TEXT("IA_ToggleHelp"), EInputActionValueType::Boolean);
	S->Finisher     = MakeAction(S, TEXT("IA_Finisher"), EInputActionValueType::Boolean);
```
Nur die genannten Zeilen einfügen, nichts anderes ändern, Tabs als Einrückung.
