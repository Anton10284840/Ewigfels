---
description: Sitzung knapp übergeben, damit die nächste Sitzung (Cloud oder lokal) ohne Nachlesen weitermacht
---
Schreibe ganz unten in `PLAN.md` (oder neu, falls keine da ist) einen Abschnitt `## Übergabe <Datum Uhrzeit>`, höchstens 10 Zeilen:
- **Stand:** welche Schritte `[x]`, welche offen, welche `⚠️` mit erstem Fehler
- **Branch + letzter Commit** (`git log --oneline -1`), ungesicherte Änderungen ja/nein (`git status --short | head`)
- **Build/Tests:** zuletzt grün/rot, wann
- **Nächster Schritt:** genau einer, wer (🧠 Claude / lokal / Nutzer)
- **Neu gelernt:** Falle → in `docs/PITFALLS.md` eintragen; Entscheidung → in `docs/DECISIONS.md` (je 1 Zeile)
Ältere Übergaben darüber löschen, nur die neueste bleibt. Nichts anderes ändern. Antwort an den Nutzer: ein Satz.
