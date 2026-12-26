"""Importiert Geräusche (Scripts/Audio/klang_bauen.py) nach /Game/Audio/SFX und Musik (musik_bauen.py) nach /Game/Audio/Music. Wiederholbar.
Ordner mit den WAVs: Umgebungsvariablen EWIGFELS_KLANG und EWIGFELS_MUSIK (Standard: Saved/Klang und Saved/Musik).
Was in einer Schleife läuft, steht in Content/Data/World/Klang.json (count 0) und Musik.json (loop)."""
import glob
import json
import os
import unreal

SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
WELT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "Data", "World")


def lesen(name):
    with open(os.path.join(WELT, name), encoding="utf-8") as f:
        return json.load(f)


def importieren(src, dest, schleifen):
    tasks = []
    for f in sorted(glob.glob(os.path.join(src, "*.wav"))):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = f, dest
        t.automated, t.replace_existing, t.save = True, True, False
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    ok = 0
    for t in tasks:
        name = os.path.splitext(os.path.basename(t.filename))[0]
        s = unreal.load_asset("%s/%s" % (dest, name))
        if s:
            s.set_editor_property("looping", name in schleifen)
            ok += unreal.EditorAssetLibrary.save_loaded_asset(s, False)
    print("[Ewigfels Klang] %s: %d von %d" % (dest, ok, len(tasks)))


importieren(os.environ.get("EWIGFELS_KLANG") or os.path.join(SAVED, "Klang"), "/Game/Audio/SFX",
            {"S_" + n for n, d in lesen("Klang.json")["sounds"].items() if d["count"] == 0})
importieren(os.environ.get("EWIGFELS_MUSIK") or os.path.join(SAVED, "Musik"), "/Game/Audio/Music",
            {"M_" + n for n, d in lesen("Musik.json")["tracks"].items() if d.get("loop", True)})
