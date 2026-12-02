---
description: Änderungen der lokalen KI per git diff knapp auf Bugs und UE-5.8-Probleme prüfen
argument-hint: [Basis, Standard origin/main]
---
Prüfe die Umsetzung von `PLAN.md`. Basis: `$ARGUMENTS` (leer = `origin/main`).

1. Lies `PLAN.md` und nur die letzten ~40 Zeilen von `.lokal/letzter-lauf.txt` und `.lokal/build-fehler.txt` (falls vorhanden). Dann `git diff --stat <Basis>`, danach `git diff <Basis> -- <geänderte Dateien>`. Andere Dateien nur, wenn eine Stelle ohne Umfeld nicht beurteilbar ist – dann nur den Zeilenbereich.
2. Prüfen:
   - Plan erfüllt? Fremde Dateien geändert? Falsch abgehakt?
   - Build: grün? Bei offenem Editor kein Build gelaufen → am PC nachholen, bevor „passt“.
   - UE 5.8: `GENERATED_BODY`, Includes/IWYU, `.generated.h` zuletzt, Specifier, Module in `Build.cs`, `TObjectPtr`/`UPROPERTY` für UObject-Zeiger (sonst GC-Absturz), kein `new`/`delete` für UObjects, `IsValid` vor Nutzung, Timer/Delegates in `EndPlay` lösen, Tick nur wenn nötig, `HasAuthority()`/Replikation/RPC-Validierung, `const`-Korrektheit, Nullzeiger, Endlosschleifen, Frame-Kosten.
   - Bekannte Fallen: `docs/PITFALLS.md` (per grep zum Thema). Neue Falle gefunden → dort eine Zeile ergänzen.
   - Daten: passenden Validator laufen lassen. Keine fremden Marken/HP-Begriffe. Lizenz/CREDITS bei Externem.
3. Ausgabe, knapp:
   - **Urteil:** ✅ passt / ⚠️ kleine Fixes / ❌ zurück an lokal
   - **Funde:** `Datei:Zeile` – Problem – Fix (eine Zeile je Fund, wichtigste zuerst)
   - Kleine Fixes (unter ~10 Zeilen) selbst machen und nennen. Größere als neue `- [ ]`-Schritte unten in `PLAN.md` anhängen und die lokale KI erneut starten.
   - Bei ✅: committen (Deutsch, ein Feature) und `PROGRESS.md` kurz ergänzen.
Kein Lob, keine Nacherzählung des Diffs.
