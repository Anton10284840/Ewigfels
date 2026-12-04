# Zauber-Look (neu, selbst gebaut)

Ziel: Zauber auf Spitzenniveau – leuchtend, mit Wucht, leicht futuristisch (Hex-Runen, holografisch). Keine fremden Texturen:
Materialien `M_EwFx_*` rechnen ihre Formen im Shader (`Source/EwigfelsEditor/Private/EwigfelsFxMaterials.cpp`),
Systeme in `/Game/VFX/Neu` (`EwigfelsSpellFxNeu.cpp`). Erste Siegel: **funkenstoss**. Kein Musik-/Noten-Look.

## Fünf Phasen je Siegel
| Phase | Asset / Code | Inhalt |
|---|---|---|
| Laden | `NS_<id>_Charge`, `vfx.charge_niagara` → `EwigfelsSpellVisuals::PlayCharge` | an `index_03_r` (Snap to Target): Energie zieht sich zusammen, flackernder Kern, Hex-Rune, Punktlicht |
| Auslösen | `NS_<id>_Release`, Anim Notify „Zauber los“ (`UEwigfelsAnimNotify_SpellRelease`) | weißer Blitz + Licht, Rune blitzt, Funken nach vorn, Hitzeflimmern |
| Flug | `NS_<id>` (Strahl hängt an der Hand) | weißer Kern, Saum in Kategorie-Farbe, zuckende Äste |
| Einschlag | `NS_<id>_Impact` | Lichtblitz, Hex-Ring, gestreckte Funken, Glut mit Curl Noise, Rauch, Flimmern; Kamera-Wackeln + Treff-Stopp gibt es schon |
| Nachglühen | `M_EwFx_Scorch` (Decal, `vfx.decal`) | Brandfleck, Rand glüht in der Glühfarbe nach, blendet nach ~7 s aus |

## Kategorie-Farben
Kontrolle Gelb · Kraft Violett · Schaden Rot/Orange · Schutz Blau · dunkle Magie Grün. Immer: `color` fast weiß (heißer Kern), `glow_color` = Kategorie, `spark_color` heller Ton davon.

## Befehle (Editor-Konsole)
- `Ewigfels.FX.Materialien` – Materialien neu bauen
- `Ewigfels.FX.Neu [id]` – Systeme bauen (baut Materialien mit, wenn sie fehlen)
- `Ewigfels.FX.Notify <Montage> [l|b]` – „Zauber los“ auf den schnellsten Moment der Fingerspitze setzen, Zeit steht im Log

## Leistung
Je Zauber < 150 Partikel, 1–2 Partikel-Lichter ohne Schatten, Rauch 6 Sprites, Decal ohne Schatten. Nur additive/unlit Materialien außer Rauch und Flimmern.
