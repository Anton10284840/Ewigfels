---
description: Feature planen und als präzise PLAN.md für die lokale KI schreiben – ohne selbst Code zu schreiben
argument-hint: <Aufgabe in einem Satz>
---
Aufgabe: $ARGUMENTS

Du bist Architekt. Schreibe **keinen** Produktionscode, nur den Plan.
1. Kontext sparsam: `CLAUDE.md` reicht als Basis. Breite Suchen an den Sub-Agenten `ue5-explorer` geben. Fallen aus `docs/PITFALLS.md` (per grep) in „Fallen“ übernehmen. Dann nur `grep -n`/`rg` und die Zeilenbereiche, die der Plan wirklich ändert oder braucht (Header der betroffenen Klassen, Build.cs nur bei Modulfrage). Keine ganzen großen Dateien.
2. Echte Designentscheidung? 2–3 Optionen in je einem Satz, eine empfehlen, mit ihr weiterplanen.
3. Schreibe `PLAN.md` im Root (alte ersetzen):

```
# PLAN: <Titel>
Ziel: <1 Satz> · Branch: <name> · Nicht anfassen: <Dateien/Systeme>
## Schritte
- [ ] 1. `Source/Ewigfels/Public/<Pfad>.h` – <was genau>
      Code-Vorgabe: <exakte Signaturen, UPROPERTY/UFUNCTION-Zeilen wörtlich, Includes, Membernamen>
      Prüfung: Build-Kurz.cmd grün | <Validator> | <Test>
- [ ] 2. 🧠 `<Datei>` – <was> (macht Claude)
## Fallen
- <konkrete UE-5.8-Stolpersteine für genau diese Schritte>
## Fertig, wenn
- <prüfbar: Build grün, Validator grün, Automation-Test X grün>
```

Regeln für Schritte:
- Eine Datei pro Schritt, höchstens ~80 geänderte Zeilen. Header-Schritt vor .cpp-Schritt.
- Der erste C++-Schritt enthält ein kurzes Musterbeispiel (5–15 Zeilen echter Code im Projektstil), an dem sich die lokale KI für alle weiteren Schritte orientiert.
- So konkret, dass ein 9B-Modell ohne Rückfragen arbeitet: Makro-Zeilen und Signaturen wörtlich vorgeben, nichts „sinngemäß“.
- Mit 🧠 markieren (macht Claude): neue UCLASS/USTRUCT/Interfaces, Specifier-Entscheidungen, Replikation/RPCs, `Build.cs`/Module, Speicher/GC/Lebensdauer, unbekannte Engine-APIs, über 3+ Dateien verzahnte Logik.
- Reine Daten (JSON/.sud/Doku) gern komplett an die lokale KI, Prüfung = passender Validator.

Danach: 🧠-Schritte selbst umsetzen (vorher oder nachher, je nachdem, was die anderen brauchen), dann die lokale KI per Remote Control mit `Scripts\Tools\Lokal-Plan-Live.cmd` starten (macht jeden Schritt einzeln und hakt selbst ab; Schrittzeilen darum genau `- [ ] <Nummer>. …`).
Antwort an den Nutzer: Titel, Anzahl Schritte, davon 🧠. Plan nicht wiederholen.
