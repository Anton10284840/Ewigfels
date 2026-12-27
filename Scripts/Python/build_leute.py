"""
Werkzeuge (Saved/Werkzeuge/*.fbx aus Scripts/Blender/leute_werkzeuge.py) -> /Game/Environment/Leute/SM_Hand_<Name>.
Bewegungen der Leute (Saved/Leute/*.json aus Scripts/Tools/leute_posen.py) -> /Game/Animations/Leute/A_Leute_<Name> auf dem UEFN-Skelett.
"""
import glob
import json
import os

import unreal

ZIEL = "/Game/Animations/Leute"
eal = unreal.EditorAssetLibrary
uefn = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
tools = unreal.AssetToolsHelpers.get_asset_tools()
for datei in sorted(glob.glob(os.path.join(unreal.SystemLibrary.get_project_directory(), "Saved", "Leute", "*.json"))):
    name = "A_Leute_" + os.path.basename(datei)[:-5]
    daten = json.load(open(datei))
    n = len(next(iter(daten["spuren"].values())))
    if eal.does_asset_exist(ZIEL + "/" + name):
        eal.delete_asset(ZIEL + "/" + name)
    f = unreal.AnimSequenceFactory()
    f.set_editor_property("target_skeleton", uefn.get_editor_property("skeleton"))
    f.set_editor_property("preview_skeletal_mesh", uefn)
    seq = tools.create_asset(name, ZIEL, unreal.AnimSequence, f)
    ctl = seq.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("Leute"), False)
    ctl.set_frame_rate(unreal.FrameRate(daten["bildrate"], 1), False)
    ctl.set_number_of_frames(unreal.FrameNumber(n - 1), False)
    for b, ws in daten["spuren"].items():
        ctl.add_bone_curve(b, False)
        ctl.set_bone_track_keys(b, [unreal.Vector(*w[:3]) for w in ws], [unreal.Quat(*w[3:]) for w in ws], [unreal.Vector(1, 1, 1)] * n, False)
    ctl.close_bracket(False)
    eal.save_loaded_asset(seq)
    unreal.log("LEUTE %s %.2f s" % (name, seq.get_play_length()))

# ---------- Werkzeuge ----------
import sys  # noqa: E402

sys.path.insert(0, os.path.join(unreal.Paths.project_dir(), "Scripts", "Python"))
import build_akademie as ak  # noqa: E402


def slots(mesh):
    for i, s in enumerate(mesh.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("imported_material_slot_name")) or str(s.get_editor_property("material_slot_name"))
        pfad = next((p for p in ("/Game/Environment/Schule/MI_Schule_" + slot, "/Game/Environment/Prolog/MI_Prolog_" + slot) if eal.does_asset_exist(p)), None)
        if pfad:
            mesh.set_material(i, unreal.load_asset(pfad))
        else:
            ak.warn("%s: kein Material für %s" % (mesh.get_name(), slot))


ak.DEST = "/Game/Environment/Leute"
ak.FBX_DIR = os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Werkzeuge"))
ak.assign_slots = slots
ak.do_import()
