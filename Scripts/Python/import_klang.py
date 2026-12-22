"""Importiert die Geräusche (Scripts/Audio/klang_bauen.py) nach /Game/Audio/SFX. Wiederholbar.
Ordner mit den WAVs: Umgebungsvariable EWIGFELS_KLANG (Standard: Saved/Klang)."""
import glob
import os
import unreal

SRC = os.environ.get("EWIGFELS_KLANG") or os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Klang")
DEST = "/Game/Audio/SFX"
LOOPS = ("S_Regen", "S_Wind", "S_Grillen", "S_Voegel")

tasks = []
for f in sorted(glob.glob(os.path.join(SRC, "*.wav"))):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = f, DEST
    t.automated, t.replace_existing, t.save = True, True, False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
ok = 0
for t in tasks:
    name = os.path.splitext(os.path.basename(t.filename))[0]
    s = unreal.load_asset("%s/%s" % (DEST, name))
    if s:
        s.set_editor_property("looping", name in LOOPS)
        ok += unreal.EditorAssetLibrary.save_loaded_asset(s, False)
print("[Ewigfels Klang] Import: %d von %d" % (ok, len(tasks)))
