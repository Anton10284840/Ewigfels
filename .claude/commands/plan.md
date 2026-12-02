---
description: Aufgabe planen und als abhakbare PLAN.md für das lokale Modell schreiben (spart Tokens)
argument-hint: <Aufgabe in einem Satz>
---
Aufgabe: $ARGUMENTS

Plane nur, setze nichts um.
1. Kontext sparsam holen: `CLAUDE.md` reicht als Basis. Danach nur `grep -n`/`rg` und gezielte Zeilenbereiche, keine ganzen großen Dateien. Höchstens die Dateien öffnen, die der Plan wirklich ändert.
2. Bei echter Designentscheidung: 2–3 Optionen kurz nennen, eine empfehlen, dann weiter mit der Empfehlung.
3. Schreibe `PLAN.md` (vorhandene ersetzen) in diesem Format:

```
# PLAN: <Titel>
Ziel: <1 Satz>  ·  Nicht anfassen: <Dateien/Systeme>
## Schritte
- [ ] 1. `<Datei>` – <was genau, mit Klassen-/Funktionsnamen> – Prüfung: <wie man sieht, dass es stimmt>
- [ ] 2. …
## Fallen
- <UE-Makros, Replikation, Includes, Module in Build.cs, was ein 12B-Modell leicht falsch macht>
## Fertig, wenn
- <prüfbare Punkte: Validator grün, Build grün, Test X>
```

Regeln für die Schritte: je Schritt eine Datei und höchstens ~80 geänderte Zeilen, so konkret, dass ein kleines lokales Modell ohne Rückfragen arbeiten kann (Signaturen, UPROPERTY/UFUNCTION-Specifier, Include-Pfade vorgeben). Schwierige Schritte (Replikation, neue Module, Engine-APIs, über 3 Dateien verzahnt) mit `🧠 Claude` markieren – die macht Claude selbst.
Antwort an mich: nur Titel, Anzahl Schritte, wie viele `🧠 Claude`. Keine Wiederholung des Plans.
