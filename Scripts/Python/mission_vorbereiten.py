"""
Macht die Missionen aus Content/Data/World/Missionen/*.json im Editor spielbereit. Beliebig wiederholbar.
  1. Dialoge (.sud) der Quest als SUDS-Skript nach dialogue_path importieren
  2. Wegfindung für Gegner am Waldweg (x 5000–12500) in L_Benchmark_Hof ergänzen

Im Editor (Cmd):  py "<Projekt>/Scripts/Python/mission_vorbereiten.py"
Ohne Fenster:     UnrealEditor-Cmd.exe Ewigfels.uproject -run=pythonscript -script="<Projekt>/Scripts/Python/mission_vorbereiten.py"
"""
import glob
import json
import os

import unreal

MAP_PATH = "/Game/Maps/L_Benchmark_Hof"
NAV = "Waldweg_Wegfindung"
CONTENT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
eal = unreal.EditorAssetLibrary


def log(msg):
    unreal.log("[Ewigfels Mission] " + msg)


def dialoge():
    fehler = 0
    for datei in sorted(glob.glob(os.path.join(CONTENT, "Data", "World", "Missionen", "*.json"))):
        with open(datei, encoding="utf-8") as f:
            welt = json.load(f)
        ziel = welt.get("dialogue_path", "/Game/Data/Dialogues/Akt1")
        for name in sorted({n["dialogue"] for n in welt.get("npcs", []) if n.get("dialogue")}):
            quellen = glob.glob(os.path.join(CONTENT, "Data", "Dialogues", "**", name + ".sud"), recursive=True)
            if not quellen:
                unreal.log_error("[Ewigfels Mission] %s.sud fehlt" % name)
                fehler += 1
                continue
            t = unreal.AssetImportTask()
            for feld, wert in (("filename", quellen[0]), ("destination_path", ziel), ("destination_name", name), ("factory", unreal.SUDSScriptFactory()),
                               ("automated", True), ("replace_existing", True), ("save", True)):
                t.set_editor_property(feld, wert)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
            if eal.does_asset_exist("%s/%s" % (ziel, name)):
                log("Dialog bereit: %s" % name)
            else:
                unreal.log_error("[Ewigfels Mission] Import fehlgeschlagen: %s" % name)
                fehler += 1
        eal.save_directory(ziel)
    return fehler


def wegfindung():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(MAP_PATH)
    if any(a.get_actor_label() == NAV for a in eas.get_all_level_actors()):
        log("Wegfindung am Waldweg ist schon da")
        return
    v = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(8750, 0, 150), unreal.Rotator(0, 0, 0))
    v.set_actor_scale3d(unreal.Vector(38, 15, 4))   # Grundwürfel 2 m
    v.set_actor_label(NAV)
    les.save_current_level()
    log("Wegfindung am Waldweg ergänzt")


n = dialoge()
wegfindung()
log("FERTIG, %d Fehler" % n)
