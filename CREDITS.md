# CREDITS

Regel: **Ohne Eintrag kommt nichts ins Projekt.** Jede externe Ressource (Asset, Sound, Musik, Modell, Code, KI-Modell, mit dem Inhalte erzeugt wurden) bekommt eine Zeile.
Lizenz-Details und Bewertung der Tools: [`docs/KI_LIZENZEN.md`](docs/KI_LIZENZEN.md).

## Software & Engine

| Name | Quelle | Lizenz | Verwendung |
|---|---|---|---|
| Unreal Engine 5.8 | https://www.unrealengine.com | Epic EULA (5 % ab 1 Mio. $) | Engine |
| MetaHuman | https://www.unrealengine.com/metahuman | UE EULA | Charaktere (ab Phase 3) |
| Blender | https://www.blender.org | GPL-3.0 | Modellieren, UV, Retopo |
| Visual Studio 2022 Community | https://visualstudio.microsoft.com | Microsoft-Lizenz (Community: Einzelentwickler ok) | C++-IDE |
| Git / Git LFS | https://git-scm.com | GPL-2.0 / MIT | Versionsverwaltung |
| Pillow | https://python-pillow.org | MIT-CMU (HPND) | `Scripts/ComfyUI/make_sheets.py` (Übersichtsblätter, nur Tool) |

## Plugins & Code (Details: [`docs/PLUGINS.md`](docs/PLUGINS.md), Versionen: `Scripts/Tools/Plugins.json`)

| Name | Quelle | Lizenz | Verwendung |
|---|---|---|---|
| Unreal MCP + All Toolsets | in UE 5.8 enthalten | UE EULA | Editor-Steuerung durch Claude (nur Editor, experimentell) |
| UE-Engine-Plugins (DataValidation, StateTree, CommonUI, Water, PoseSearch, MotionWarping, Chooser) | in UE 5.8 enthalten | UE EULA | KI, UI, Wasser, Motion Matching, Asset-Prüfung |
| UE-Engine-Plugins für das Game Animation Sample (AnimationWarping, AnimationLocomotionLibrary, AnimationLayering, BlendStack, FullBodyIK, CurveExpression, GameplayCameras, RigLogic, HairStrands, LiveLink, LiveLinkControlRig, Mover, NetworkPrediction, ChaosMover, Locomotor, MovieSceneAnimMixer, DrawDebugLibrary, SmartObjects, GameplayInteractions) | in UE 5.8 enthalten | UE EULA | Laufen, Klettern, Kamera und Geräusche der Sample-Figur |
| PCG Extended Toolkit | https://github.com/Nebukam/PCGExtendedToolkit | MIT | Prozeduraler Weltaufbau (`Plugins/ThirdParty/PCGExtendedToolkit`) |
| SUDS | https://github.com/sinbad/SUDS | MIT | Dialogsystem (`Plugins/ThirdParty/SUDS`), Ewigfels-Modul hängt davon ab |
| SPUD | https://github.com/sinbad/SPUD | MIT | optional, nicht im Einsatz (eigenes Save-System) |
| UnrealImGui | https://github.com/IDI-Systems/UnrealImGui | MIT | optional, Debug-Overlays (`Plugins/ThirdParty/ImGui`) |
| NVIDIA DLSS 4.5 Plugin | https://developer.nvidia.com/rtx/dlss | NVIDIA RTX SDK-Lizenz (Hinweispflichten vor Release prüfen) | ab Phase 4, Upscaling/Frame-Gen (`Plugins/ThirdParty/DLSS`, manuell) |
| Send to Unreal (Blender-Add-on) | https://github.com/EpicGamesExt/BlenderTools | MIT | Export Blender → UE (Tool, nicht im Spiel) |

## KI-Modelle (Inhalte, die damit erzeugt wurden, sind als „KI-generiert“ markiert)

| Name | Quelle | Lizenz | Verwendung |
|---|---|---|---|
| ComfyUI | https://github.com/comfyanonymous/ComfyUI | GPL-3.0 | Bildgenerierung (Tool) |
| FLUX.1-schnell | https://huggingface.co/black-forest-labs/FLUX.1-schnell | Apache 2.0 | Concept Art, Moodboards |
| SDXL Base 1.0 | https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0 | CreativeML Open RAIL++-M | Texturen, Decals |
| Real-ESRGAN x4plus | https://github.com/xinntao/Real-ESRGAN | BSD-3-Clause | Upscaling |
| TripoSG | https://github.com/VAST-AI-Research/TripoSG | MIT | 3D-Props aus Bildern |
| FreeMoCap | https://github.com/freemocap/freemocap | AGPL-3.0 | Motion Capture (Tool) |

## Assets

| Name | Quelle | Lizenz | Verwendung (Pfad im Projekt) |
|---|---|---|---|
| Game Animation Sample (Epic Games, UE 5.8) | Fab / Epic Games Launcher | UE-Content (Fab Standard-Lizenz, nur in Unreal-Projekten) | Sandbox-Figur mit Motion Matching, ca. 2.900 Dateien: `Content/Blueprints`, `Content/Characters/{UEFN_Mannequin,UE5_Mannequins,UE4_Mannequin,Echo,Paragon}`, `Content/MetaHumans/{Common,Kellan}`, `Content/Audio/Foley`, `Content/Input`, `Content/Levels/LevelPrototyping`, `Content/Misc` |
| ambientCG PBR-Materialien (Boden, Fels, Pflaster; Auswahl im Skript) | https://ambientcg.com (Lizenz: https://docs.ambientcg.com/license) | CC0 1.0 | Testarena-Oberflächen, lädt `Scripts/Python/create_photoreal_arena.py` auf dem PC nach `Content/Environment/Textures/ambientCG/` (nicht im Repo) |
| Paragon: Gideon (Epic Games) | Fab (https://www.fab.com), kostenlos | UE-Content (Fab Standard-Lizenz, nur in Unreal-Projekten) | Zauber-Animationen als Vorlage für die Fingergesten `Content/Animations/Magic/Gesten/AM_Geste_*` (umgezielt auf unsere Figur); Figur/Name von Gideon werden nicht verwendet |
| Mixamo-Animationen „Sprinting Forward Roll“ + Dodge-Schritte (Adobe) | https://www.mixamo.com, kostenlos mit Adobe-Konto | Adobe Mixamo: lizenzfrei, auch kommerziell in Spielen nutzbar (nicht als einzelne Dateien weitergeben) | Ausweichrolle/-schritte `Content/Animations/Combat/AM_Rolle_*` (umgezielt auf unsere Figur, per `Scripts/Python/import_mixamo_dodge.py`) |
| Niagara Examples Pack | Epic Games, Fab (https://www.fab.com/listings/0e188eca-4e54-4fb2-a9ed-d8b8a565e600) | Fab Standard License (nur in Unreal Engine) | Grundlage für Zauber-Effekte, liegt unter `Content/NiagaraExamples` (nicht im Git) |
| Megascans (Quixel, Epic Games): Bauteile, Oberflächen, Megaplants für die Benchmark-Szene (Liste: `docs/BENCHMARK_SZENE.md` §4) | Fab (https://www.fab.com), seit 11/2026 komplett kostenlos | Fab Standard-Lizenz (in Unreal-Projekten kommerziell nutzbar) | Phase 4, `Content/Megascans/` (nicht im Git); einzelne Pakete beim Holen hier ergänzen |
| Megaplants: European Beech (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_European_Beech` |
| Megaplants: European Beech Saplings (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_European_Beech/Tree_European_Beech_Saplings_01` |
| Megaplants: European Hornbeam (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Megaplant_Library/Tree_Hornbeam` |
| Megascans: Mossy Castle Wall (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Mossy_Castle_Wall_sdCbm` |
| Megascans: Mossy Castle Wall Structure (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Mossy_Castle_Wall_Structure_sdxbd` |
| Megascans: Medieval Modular Wall (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/3D/Medieval_Modular_Wall_uewibagdw` |
| Megascans: Mossy Rock Formation, Old Wooden Bench (2×), Lady Fern, Mossy Cobblestone Path (Quixel) | Fab | Fab Standard-Lizenz | Benchmark-Szene (Phase 4), `Content/Fab/Megascans/` |
| Old Stone Arch (Community-Asset, nicht Megascans) | Fab | ⚠️ Lizenz noch prüfen (Fab-Seite, Feld „Lizenz“) | Benchmark-Szene (Phase 4), `Content/Fab/Old_Stone_Arch` |
| Stone Arch Pillars – Ruins (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Stone_Arch_Pillars_-_Ruins` |
| Mossy Beach Boulder Photoscan (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Mossy_Beach_Boulder_Photoscan` |
| Rocky Stone Path Scan (Community-Asset) | Fab | ⚠️ Lizenz noch prüfen | Benchmark-Szene (Phase 4), `Content/Fab/Rocky_Stone_Path_Scan` |

## Audio & Musik

| Name | Urheber | Quelle | Lizenz | Verwendung |
|---|---|---|---|---|
| 210 Geräusche (`Content/Audio/SFX`) | selbst erzeugt | `Scripts/Audio/klang_bauen.py` (reine Rechenformeln, keine Aufnahmen) | eigenes Werk | Zauber, Kampf, Tiere, Schritte, Orte, Wetter, Menü |
| 15 Musikstücke (`Content/Audio/Music`) | selbst komponiert (Claude) | `Scripts/Audio/musik_bauen.py` (Noten im Skript) | eigenes Werk, Instrumente siehe nächste Zeile | Menü, Missionen, Orte, Kampf, Boss |
| SoundFont MuseScore General HQ 0.2 | S. Christian Collins, Frank Wen (Fluid R3), Michael Cowgill, Ethan Winer, Michael Schorsch, Versilian Studios u. a. | Ubuntu-Paket `musescore-general-soundfont-lossless` | MIT, Teile CC0/gemeinfrei (kommerziell erlaubt) | Instrumentenklänge der Musik; die SoundFont selbst wird nicht mitgeliefert |
