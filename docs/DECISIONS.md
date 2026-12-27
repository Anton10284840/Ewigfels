# Entscheidungen (kurz, neueste oben)

Format: **Datum – Thema:** Entscheidung (Grund). Ausführlich steht es meist in GDD/PROGRESS.

- **27.12.2026 – Niemand steht herum:** jede Person hat einen Tagesablauf mit Tätigkeiten, Treffen und Feierabend, als Daten (Nutzer; QUEST_FORMAT §11).
- **27.12.2026 – Zauber nach und nach:** im Wald nur der Funkenstoß, alles Weitere im Unterricht und bei Meistern, Plan in `Zauber_Lernen.json`; kein Gegner verlangt eine Farbe, die man noch nicht kann (Nutzer; QUEST_FORMAT §10).
- **27.12.2026 – Spielfigur redet:** eigene Zeilen in Gesprächen, spricht gewählte Antworten aus, kurze Rufe unterwegs und im Kampf. Jede Person ist ansprechbar (Nutzer; QUEST_FORMAT §9).
- **27.12.2026 – Schwerer:** mehrere Schildfarben je Kampf, parallele Ziele, freiwillige schwere Ziele mit Kronen (QUEST_FORMAT §8, 10–12).
- **27.12.2026 – Neuer Anfang:** Als Kind zu Hause überfallen, Kraft bricht aus und versagt, Flucht in den Wald, acht Jahre später entdeckt Edda den Teenager und lädt ihn ein. Ersetzt Waisenhaus und Einladungsbrief (Nutzer: eigenständig, kein Abklatsch).
- **27.12.2026 – Actionspiel:** Jede Mission mit Kämpfen, Zeitdruck und Höhepunkt, Rätsel nur kurz und unter Druck (Regeln: QUEST_FORMAT §8).
- **27.12.2026 – Besondere Kraft:** Risse, die nur die Spielfigur sieht; Versagen an festen Stellen mit sichtbarem Flackern, nie zufällig.
- **27.12.2026 – Umfang:** 25 bis 30 Stunden statt 100 (Nutzer: wenige richtig gute Stunden). 29 Hauptmissionen, 10 Nebenmissionen, Rest bleibt für eine Erweiterung im Repo (UMFANG.md).
- **03.12.2026 – Sprachen:** Spiel komplett Deutsch + Englisch, ein Sprachschalter (UE-Kultur) für UI, SUDS und JSON; Zauberworte gleich; sprechende Ortsnamen englisch, Personennamen bleiben; Übersetzung erst nach dem Runen-Umbau, macht die lokale KI (docs/LOCALIZATION.md).
- **02.12.2026 – Kampfsystem:** Belegung künftig 4 Sets × 4 Slots (ersetzt 6er-Rad); eigenes Zaubersystem bleibt (kein GAS); Kategorie-Farbe bestimmt den Look, Akkord-Farben nur noch als Funken; Schild/Ausweichen brechen jede Weise ab.
- **03.12.2026 – Zauber-Belegung (ersetzt „4 Sets × 4 Slots“ in der Zeile darüber):** 6 Weisen gleichzeitig ausgerüstet und sofort wirkbar (PC 1–6, Controller Schultertaste + Tasten), 4 Sets mit je 6 Slots; Kombos zwischen verschiedenen Weisen geben Bonus.
- **02.12.2026 – Magie-Thema:** „Runen und Licht“ statt Musik; Handlung bleibt, Begriffe wechseln (Stimmringe → Runenringe, Akkord → Gefüge, Urton → Ur-Rune). Umbau per lokaler KI; bis er auf main ist, stehen in Code und Doku noch die alten Begriffe.
- **02.12.2026 – Arbeitsweise:** Claude plant/prüft, lokale KI (Ollama) setzt um, Suche über Sub-Agent `ue5-explorer`; Standardmodell `qwen3.5:9b` (Cloud-Tokens sparen, Test grün).
- **02.12.2026 – Alltagsweisen:** eine Datei pro Heft in `Katalog/Alltag/` (kleinere Lesehappen).
- **28.11.2026 – Zauber-Optik:** Profi-Gratis-Effektpakete als Basis + eigener „Klang-Layer“ (selbst gebaute Effekte sahen nach „Schmutz“ aus).
- **27.11.2026 – Zauber:** jede Weise eigene Wirkung, Farbe, Geste, erfundener lateinisch klingender Spruch; Loadout 6 frei wählbare Zauber.
- **27.11.2026 – Bedienung:** Controller und Maus/Tastatur gleichwertig; einfache, farbenfrohe Oberflächen; Charakter-Editor mit fertigen Köpfen.
- **27.11.2026 – Name:** Spiel und Akademie heißen **Nocturna** (Code/Repo bleiben `Ewigfels`).
- **26.11.2026 – Dialoge/Quests:** SUDS für Dialoge + eigenes JSON-Questsystem; eigenes Speichern auf `USaveGame`.
- **26.11.2026 – Zaubersystem:** eigenes, datengetriebenes Komponentensystem (kein GAS), JSON in `Content/Data/Spells`.
- **26.11.2026 – Mehrspieler:** Koop 2–4 später, darum von Anfang an server-autoritativ.
- **26.11.2026 – Magie:** aus den Fingern, kein Stab; Stimmringe als Ausrüstung.
- **26.11.2026 – KI-Werkzeuge:** nur lokal + kommerziell nutzbar (TripoSG statt Hunyuan3D, Piper/Thorsten für deutsche Stimmen), Budget 0 €.
