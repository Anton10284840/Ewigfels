---
description: Änderungen des lokalen Modells per git diff gegen PLAN.md prüfen (spart Tokens)
argument-hint: [Basis, Standard origin/main]
---
Prüfe die Umsetzung von `PLAN.md`. Basis: `$ARGUMENTS` (leer = `origin/main`).

1. Lies `PLAN.md`. Dann nur: `git diff --stat <Basis>...HEAD`, danach `git diff <Basis>...HEAD -- <Dateien>` (plus ungesicherte Änderungen per `git diff`). Keine anderen Dateien öffnen, außer eine Stelle ist ohne Umfeld nicht beurteilbar – dann nur den Zeilenbereich.
2. Prüfe gegen `CLAUDE.md`: Plan erfüllt? Fremde Dateien geändert? UE-Fehler (fehlende Includes/`GENERATED_BODY`, falsche Specifier, Build.cs-Module, Nullzeiger, `HasAuthority()`/Replikation), Datenformat (danach passenden Validator laufen lassen), HP-Begriffe, Lizenz/CREDITS.
3. Ausgabe, knapp:
   - **Urteil:** ✅ passt / ⚠️ kleine Fixes / ❌ zurück an lokal
   - **Funde:** `Datei:Zeile` – Problem – Fix (max. 1 Zeile je Fund, wichtigste zuerst)
   - Kleine Fixes (unter ~10 Zeilen) direkt selbst machen und sagen, welche. Größere als neue `- [ ]`-Schritte unten in `PLAN.md` anhängen.
   - Erledigte, korrekte Schritte in `PLAN.md` auf `[x]` lassen; falsch abgehakte zurück auf `[ ]`.
Kein Lob, keine Zusammenfassung des Diffs.
