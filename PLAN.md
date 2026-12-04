# PLAN: Runen-Umbau Teil 2 – restliche Sätze von Musik auf Runen und Licht umschreiben
Ziel: Die Magie in Nocturna ist kein Klang mehr, sondern Licht und Zeichen. Die festen Begriffe hat `Scripts/Tools/runen_umbau.py` schon ersetzt. Jetzt kommen die Sätze dran, die die MAGIE noch mit Musik beschreiben.  ·  Nicht anfassen: Code (`Source/`), Dateinamen, IDs, JSON-Schlüssel, Zeilen mit `[` am Anfang in .sud-Dateien, Text in `Backticks`.

## So geht jeder Schritt (für alle Schritte gleich)
1. Führe aus: `python Scripts/Tools/runen_umbau.py --zeilen <Datei>`. Das zeigt nur die Zeilen mit Musik-Wörtern (Zeilennummer, [Wörter], Text).
2. Entscheide für jede gezeigte Zeile:
   - **Beschreibt sie MAGIE** (Zaubern, Siegel, Wirker, Magie-Unterricht, Ur-Rune, Nachbild, Kael-Magie, Adern, magische Gegner, die Stille Hand) mit Musik-Wörtern (Klang, klingen, Ton, Töne, singen, summen, Lied, Melodie, Takt, schwingen, hallen, Glocke als Zauberquelle, Chor)? → **Umschreiben** mit Licht- und Zeichen-Wörtern: leuchten, glimmen, aufblitzen, zeichnen, Linien, Muster, Runen, Schein, Glanz, Funken, flackern, verblassen, dunkel werden.
   - **Beschreibt sie normale Musik der Welt** (Musikanten, Shanty, Lagerfeuerlied, Kinderlied, Frösche-Chor, Glocken als Gegenstand wie Seeglocke/Schiffsglocke/Glockenturm, singende Tiere oder Kreaturen, das Akkordeon) → **nicht ändern**.
3. Ändere mit Edit nur den nötigen Satzteil. Länge ähnlich, Stil und Stimme der Figur behalten. Grammatik prüfen (die Ur-Rune, das Nachbild, das Siegel, das Gefüge, die Grundrune).
4. Ist eine Zeile schon falsch ersetzt (z. B. „ein Grundrune“, „jedem Grundrune“, „Er ist die Ur-Rune“), Grammatik reparieren.
5. Prüfung bei .json und .sud: `python Scripts/Tools/validate_data.py` muss 0 Fehler melden.

Wörterbuch (immer nachschlagen bei Zweifel): `docs/RUNEN_WOERTERBUCH.md`.

### Beispiele
| vorher | nachher |
|---|---|
| Edda: Erstens: Alles schwingt. … Drittens: Kein Klang verschwindet. | Edda: Erstens: Alles trägt ein Muster. … Drittens: Kein Zeichen verlischt ganz. |
| Lio: Und was passiert mit dem Klang, wenn er nicht verschwindet? | Lio: Und was passiert mit dem Zeichen, wenn es nicht verlischt? |
| Edda: Er hallt nach. Irgendwo. Darum denkt man nach, bevor man spielt. | Edda: Es hinterlässt eine Spur. Irgendwo. Darum denkt man nach, bevor man zeichnet. |
| Der Fels summt nachts unter den Monden. | Der Fels glimmt nachts unter den Monden. |
| Seine Magie klingt schief. | Seine Runen sind verzerrt. |
| Die Fischer singen ihr Shanty am Hafen. | (bleibt) |
| Die Seeglocke läutet im Sturm. | (bleibt) |

## Schritte
- [ ] 1. `docs/BESTIARIUM.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 2. `docs/AKT1_SCHULLEBEN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 3. `docs/regionen/TIEDMAR.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 4. `docs/missions/AKT1.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 5. `docs/regionen/ILSENSEE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 6. `docs/missions/BOSSE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 7. `docs/STORY_BIBLE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 8. `docs/missions/AKT2.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 9. `docs/GDD.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 10. `docs/regionen/GRAUMOOR.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 11. `docs/missions/AKT5.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 12. `docs/regionen/GLASTIEFEN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 13. `docs/regionen/KESSELBRUNN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 14. `docs/regionen/WEISSE_ZINNEN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 15. `docs/regionen/RAUNWALD.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 16. `docs/WEISEN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 17. `docs/CHARACTER_BIBLE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 18. `docs/missions/AKT3.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 19. `docs/missions/AKT4.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 20. `Content/Data/Spells/Katalog/Alltag/10_musik.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 21. `docs/regionen/KAELSCHLUCHT.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 22. `docs/VFX_PLAN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 23. `Content/Data/Spells/Katalog/Alltag/02_unterricht.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 24. `docs/DIALOG_STIMMEN.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 25. `Content/Data/Dialogues/Akt3/D_M309_Nym.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 26. `docs/SPELL_FORMAT.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 27. `Content/Data/Quests/Akt1/Ilsensee/N105.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 28. `Content/Data/Dialogues/Tiedmar/D_N303_Moor.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 29. `Content/Data/Dialogues/Glastiefen/D_N211_Echokind.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 30. `docs/missions/README.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 31. `docs/ART_BIBLE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 32. `Content/Data/Dialogues/Tiedmar/D_N302_Knut.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 33. `Content/Data/Dialogues/Kesselbrunn/D_N126_Ambros.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 34. `Content/Data/Creatures/Design/Bestiarium.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 35. `docs/ANIMATION_BIBLE.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 36. `Content/Data/Quests/Akt3/Tiedmar/N303.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 37. `Content/Data/Dialogues/Schule/D_Schule_Brams.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 38. `Content/Data/Dialogues/Kesselbrunn/D_N126_Ambros_Quarz.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 39. `Content/Data/Dialogues/Akt1/D_M104_Ambros.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 40. `Content/Data/Spells/Katalog/Koopweisen.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 41. `Content/Data/Spells/Katalog/Alltag/11_meister.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 42. `Content/Data/Dialogues/Schule/D_Schule_Morgenroth.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 43. `Content/Data/Dialogues/Akt2/D_M210_Draeger.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 44. `Content/Data/Spells/Katalog/Alltag/15_kael.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 45. `Content/Data/Spells/Katalog/Alltag/06_fest.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 46. `Content/Data/Quests/Akt3/Kaelschlucht/N326.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 47. `Content/Data/Quests/Akt2/Graumoor/N206.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 48. `Content/Data/Dialogues/Weisse_Zinnen/D_N312_Sepp_Entscheidung.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 49. `Content/Data/Dialogues/Tiedmar/D_N304_Ida.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 50. `Content/Data/Dialogues/Raunwald/D_N115_Wahrheit.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 51. `Content/Data/Dialogues/Raunwald/D_N112_Waldkinder.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 52. `Content/Data/Dialogues/Kaelschlucht/D_N326_Oskan.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 53. `Content/Data/Dialogues/Akt1/D_M102_Turmsprecher.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 54. `docs/SETUP_WINDOWS.md` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 55. `Content/Data/Spells/Katalog/Alltag/07_tiere.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 56. `Content/Data/Quests/Akt3/Tiedmar/N302.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 57. `Content/Data/Dialogues/Tiedmar/D_N305_Salzmutter.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 58. `Content/Data/Dialogues/Ilsensee/D_N103_Lotte.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 59. `Content/Data/Dialogues/Ilsensee/D_N101_Wenke_Bericht.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 60. `Content/Data/Dialogues/Glastiefen/D_N211_Lumi.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 61. `Content/Data/Dialogues/Akt1/D_M103_Edda.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 62. `Content/Data/Spells/Katalog/Kernweisen.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 63. `Content/Data/Spells/Katalog/Alltag/04_haus.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 64. `Content/Data/Quests/Akt3/M301.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 65. `Content/Data/Quests/Akt1/Schulleben/S114.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 66. `Content/Data/Quests/Akt1/Schulleben/S105.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 67. `Content/Data/Quests/Akt1/Raunwald/N114.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 68. `Content/Data/Quests/Akt1/Ilsensee/N104.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 69. `Content/Data/Dialogues/Tiedmar/D_N303_Svea.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 70. `Content/Data/Dialogues/Raunwald/D_N114_Mauritz.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 71. `Content/Data/Dialogues/Akt3/D_M310_Mara.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 72. `Content/Data/Dialogues/Akt3/D_M307_Sela_Haendlerin.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 73. `Content/Data/Dialogues/Akt3/D_M301_Edda.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 74. `Content/Data/Dialogues/Akt2/D_M209_Mara.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 75. `Content/Data/Dialogues/Akt1/D_M104_Jupp.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 76. `Content/Data/Spells/Kampfweisen3.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 77. `Content/Data/Quests/Akt3/Weisse_Zinnen/N312.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 78. `Content/Data/Quests/Akt3/Tiedmar/N304.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 79. `Content/Data/Quests/Akt3/M305.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 80. `Content/Data/Quests/Akt3/M303.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 81. `Content/Data/Quests/Akt2/Graumoor/N201.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 82. `Content/Data/Quests/Akt2/Glastiefen/N211.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 83. `Content/Data/Quests/Akt1/Raunwald/N112.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 84. `Content/Data/Quests/Akt1/Kesselbrunn/N126.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 85. `Content/Data/Quests/Akt1/Ilsensee/N101.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 86. `Content/Data/Dialogues/Weisse_Zinnen/D_N313_Reifhild_Feld.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 87. `Content/Data/Dialogues/Tiedmar/D_N303_Okke.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 88. `Content/Data/Dialogues/Tiedmar/D_N302_Hella.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 89. `Content/Data/Dialogues/Kaelschlucht/D_N325_Saffa.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 90. `Content/Data/Dialogues/Graumoor/D_N205_Quendel.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 91. `Content/Data/Dialogues/Glastiefen/D_N215_Gunda.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 92. `Content/Data/Dialogues/Akt3/D_M305_Sturmschwinge.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 93. `Content/Data/Dialogues/Akt3/D_M303_Nell.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 94. `Content/Data/Dialogues/Akt3/D_M301_Edda_Reise.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 95. `Content/Data/Dialogues/Akt2/D_M208_Lio.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 96. `Content/Data/Dialogues/Akt2/D_M203_Quendel.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 97. `Content/Data/Dialogues/Akt2/D_M201_Corvin.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 98. `Content/Data/Dialogues/Akt1/D_M107_Ruven.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 99. `Content/Data/Dialogues/Akt1/D_M101_Hanne.sud` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 100. `Content/Data/Appearance/Appearance.json` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 101. `1683` – nach „So geht jeder Schritt“ bearbeiten.
- [ ] 102. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `docs/ZAUBER_LOOK.md`, `docs/PROJEKT_KARTE.md`, `docs/CHARACTER_CREATOR.md`, `Content/Data/Spells/Katalog/Alltag/05_stil.json`, `Content/Data/Spells/Katalog/Alltag/01_grundformen.json`, `Content/Data/Quests/Akt3/Tiedmar/N305.json`, `Content/Data/Quests/Akt2/M208.json`, `Content/Data/Quests/Akt2/M203.json`
- [ ] 103. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt2/Graumoor/N205.json`, `Content/Data/Quests/Akt2/Glastiefen/N212.json`, `Content/Data/Quests/Akt1/Schulleben/S106.json`, `Content/Data/Quests/Akt1/Ilsensee/N103.json`, `Content/Data/Dialogues/Weisse_Zinnen/D_N313_Alois.sud`, `Content/Data/Dialogues/Weisse_Zinnen/D_N312_Sepp.sud`, `Content/Data/Dialogues/Schule/D_Schule_Mirela.sud`, `Content/Data/Dialogues/Schule/D_Schule_Kesselmayr.sud`
- [ ] 104. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Ilsensee/D_N101_Wenke.sud`, `Content/Data/Dialogues/Graumoor/D_N206_Wenna.sud`, `Content/Data/Dialogues/Graumoor/D_N206_Quendel_Steg.sud`, `Content/Data/Dialogues/Graumoor/D_N201_Zwillinge.sud`, `Content/Data/Dialogues/Glastiefen/D_N212_Prisma.sud`, `Content/Data/Dialogues/Akt3/D_M306_BruderStumm.sud`, `Content/Data/Dialogues/Akt3/D_M303_Raue.sud`, `Content/Data/Dialogues/Akt2/D_M203_Saphira.sud`
- [ ] 105. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Akt2/D_M202_Varn.sud`, `Content/Data/Dialogues/Akt1/D_M108_Varn.sud`, `Content/Data/Dialogues/Akt1/D_M107_Edda_Nachsitzen.sud`, `Content/Data/Dialogues/Akt1/D_M106_Aurelia_Duell.sud`, `Content/Data/Spells/Katalog/Alltag/14_spiel.json`, `Content/Data/Spells/Katalog/Alltag/13_echo.json`, `Content/Data/Spells/Katalog/Alltag/03_streiche.json`, `Content/Data/Spells/Kampfweisen.json`
- [ ] 106. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt3/Weisse_Zinnen/N313.json`, `Content/Data/Quests/Akt3/M307.json`, `Content/Data/Quests/Akt3/M306.json`, `Content/Data/Quests/Akt2/M209.json`, `Content/Data/Quests/Akt2/M207.json`, `Content/Data/Quests/Akt2/M206.json`, `Content/Data/Quests/Akt2/M204.json`, `Content/Data/Quests/Akt2/M202.json`
- [ ] 107. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt2/Glastiefen/N216.json`, `Content/Data/Quests/Akt2/Glastiefen/N215.json`, `Content/Data/Quests/Akt1/Schulleben/S118.json`, `Content/Data/Quests/Akt1/Schulleben/S116.json`, `Content/Data/Quests/Akt1/Raunwald/N115.json`, `Content/Data/Quests/Akt1/M108.json`, `Content/Data/Quests/Akt1/M107.json`, `Content/Data/Quests/Akt1/M104.json`
- [ ] 108. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt1/M103.json`, `Content/Data/Dialogues/Tiedmar/D_N305_Nell.sud`, `Content/Data/Dialogues/Schule/D_Schule_Lio.sud`, `Content/Data/Dialogues/Schule/D_Schule_Gundel.sud`, `Content/Data/Dialogues/Kesselbrunn/D_N124_Fiete.sud`, `Content/Data/Dialogues/Kaelschlucht/D_N325_Saenger.sud`, `Content/Data/Dialogues/Kaelschlucht/D_N323_Schildkroete.sud`, `Content/Data/Dialogues/Kaelschlucht/D_N322_Mira.sud`
- [ ] 109. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Kaelschlucht/D_N322_Bek.sud`, `Content/Data/Dialogues/Kaelschlucht/D_N321_Schreiter.sud`, `Content/Data/Dialogues/Ilsensee/D_N104_Agnes.sud`, `Content/Data/Dialogues/Ilsensee/D_N103_Leine.sud`, `Content/Data/Dialogues/Ilsensee/D_N102_Pips_Glocke.sud`, `Content/Data/Dialogues/Graumoor/D_N201_Fips.sud`, `Content/Data/Dialogues/Glastiefen/D_N212_Prisma_See.sud`, `Content/Data/Dialogues/Akt3/D_M305_Lio_Berg.sud`
- [ ] 110. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Akt3/D_M304_Aurelia_Mauer.sud`, `Content/Data/Dialogues/Akt2/D_M210_Aurelia.sud`, `Content/Data/Dialogues/Akt2/D_M207_Lio_Glockenturm.sud`, `Content/Data/Dialogues/Akt2/D_M205_Quendel.sud`, `Content/Data/Dialogues/Akt2/D_M204_Nym_Echo.sud`, `Content/Data/Dialogues/Akt2/D_M201_Edda_Grotte.sud`, `Content/Data/Dialogues/Akt1/D_M110_Nym.sud`, `Content/Data/Dialogues/Akt1/D_M108_Edda_Lichtung.sud`
- [ ] 111. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Akt1/D_M105_Saphira.sud`, `Content/Data/Dialogues/Akt1/D_M102_KesselKlaus.sud`, `docs/STEUERUNG.md`, `docs/PHASE3_EDITOR.md`, `docs/KI_LIZENZEN.md`, `Content/Data/Spells/Katalog/Alltag/12_bastel.json`, `Content/Data/Spells/Katalog/Alltag/09_reise.json`, `Content/Data/Spells/Katalog/Alltag/08_natur.json`
- [ ] 112. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt3/Weisse_Zinnen/N311.json`, `Content/Data/Quests/Akt3/Tiedmar/N306.json`, `Content/Data/Quests/Akt3/M310.json`, `Content/Data/Quests/Akt3/M308.json`, `Content/Data/Quests/Akt3/Kaelschlucht/N325.json`, `Content/Data/Quests/Akt3/Kaelschlucht/N324.json`, `Content/Data/Quests/Akt3/Kaelschlucht/N322.json`, `Content/Data/Quests/Akt2/M210.json`
- [ ] 113. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt2/M201.json`, `Content/Data/Quests/Akt2/Graumoor/N203.json`, `Content/Data/Quests/Akt1/Schulleben/S117.json`, `Content/Data/Quests/Akt1/Schulleben/S115.json`, `Content/Data/Quests/Akt1/Schulleben/S111.json`, `Content/Data/Quests/Akt1/Schulleben/S104.json`, `Content/Data/Quests/Akt1/Schulleben/S102.json`, `Content/Data/Quests/Akt1/Raunwald/N116.json`
- [ ] 114. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt1/Raunwald/N113.json`, `Content/Data/Quests/Akt1/M110.json`, `Content/Data/Quests/Akt1/M109.json`, `Content/Data/Quests/Akt1/M106.json`, `Content/Data/Quests/Akt1/M105.json`, `Content/Data/Quests/Akt1/M102.json`, `Content/Data/Quests/Akt1/M101.json`, `Content/Data/Quests/Akt1/Kesselbrunn/N121.json`
- [ ] 115. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Quests/Akt1/Ilsensee/N102.json`, `Content/Data/Dialogues/Weisse_Zinnen/D_N311_Burgl.sud`, `Content/Data/Dialogues/Tiedmar/D_N301_Pelle.sud`, `Content/Data/Dialogues/Schule/D_Schule_Varga.sud`, `Content/Data/Dialogues/Schule/D_Schule_Ottilie.sud`, `Content/Data/Dialogues/Schule/D_Schule_Ollendorf.sud`, `Content/Data/Dialogues/Schule/D_Schule_Aurelia.sud`, `Content/Data/Dialogues/Raunwald/D_N115_Seline.sud`
- [ ] 116. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Raunwald/D_N113_Wendeline.sud`, `Content/Data/Dialogues/Kesselbrunn/D_N122_Frieda.sud`, `Content/Data/Dialogues/Kesselbrunn/D_N121_Hanne.sud`, `Content/Data/Dialogues/Kaelschlucht/D_N324_Liyan.sud`, `Content/Data/Dialogues/Ilsensee/D_N104_Hinnerk_Schuld.sud`, `Content/Data/Dialogues/Ilsensee/D_N104_Hinnerk.sud`, `Content/Data/Dialogues/Ilsensee/D_N102_Matti_Heim.sud`, `Content/Data/Dialogues/Ilsensee/D_Dorf_Lotte.sud`
- [ ] 117. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Ilsensee/D_Dorf_Agnes.sud`, `Content/Data/Dialogues/Graumoor/D_N204_Tobi.sud`, `Content/Data/Dialogues/Glastiefen/D_N213_Grimm.sud`, `Content/Data/Dialogues/Akt3/D_M309_Lio.sud`, `Content/Data/Dialogues/Akt3/D_M308_Nym.sud`, `Content/Data/Dialogues/Akt3/D_M306_Abschied.sud`, `Content/Data/Dialogues/Akt3/D_M302_Nell.sud`, `Content/Data/Dialogues/Akt2/D_M209_Lio_Nachher.sud`
- [ ] 118. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Akt2/D_M208_KaelEcho.sud`, `Content/Data/Dialogues/Akt2/D_M208_Aurelia.sud`, `Content/Data/Dialogues/Akt2/D_M206_Hanne.sud`, `Content/Data/Dialogues/Akt2/D_M205_Aurelia.sud`, `Content/Data/Dialogues/Akt2/D_M204_Lio.sud`, `Content/Data/Dialogues/Akt2/D_M201_Grell_Varga.sud`, `Content/Data/Dialogues/Akt1/D_M110_Freunde_Dach.sud`, `Content/Data/Dialogues/Akt1/D_M110_Edda.sud`
- [ ] 119. Mehrere kleine Dateien, jede nach „So geht jeder Schritt“: `Content/Data/Dialogues/Akt1/D_M109_Grell_Handschuh.sud`, `Content/Data/Dialogues/Akt1/D_M106_Corvin.sud`, `Content/Data/Dialogues/Akt1/D_M104_Lio_Mara.sud`, `Content/Data/Dialogues/Akt1/D_M103_Lio.sud`, `Content/Data/Dialogues/Akt1/D_M101_Lio.sud`
- [ ] 120. 🧠 Claude – Stichproben-Review (`git diff --word-diff`), `runen_umbau.py --rest`, alle Prüfskripte, PR.

## Fallen
- Kleine Modelle ersetzen gern zu viel: Normale Musik der Welt bleibt! Im Zweifel nicht ändern.
- Keine Dateien neu schreiben (kein Write), nur Edit an einzelnen Zeilen.
- In JSON nur den Text in Anführungszeichen ändern, keine Kommas/Klammern anfassen.
- `WEISEN.md`, `Kernweisen.json` usw. sind Dateinamen und bleiben so.

## Fertig, wenn
Alle Schritte abgehakt, `validate_data.py`, `validate_combat.py`, `validate_spells.py` 0 Fehler, und `runen_umbau.py --rest` zeigt nur noch normale Welt-Musik.
