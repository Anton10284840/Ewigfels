"""
Treffer-Bewegungen der Spielfigur (UEFN-Skelett) -> /Game/Animations/Combat/Treffer, Montagen im DefaultSlot (ganzer Körper):
  AM_Treffer_Wurf      von vorn weggeschleudert: Flug, Aufprall auf dem Rücken, liegen, über die Schulter auf die Füße
  AM_Treffer_Sturz     von hinten: bäuchlings weggeschleudert, liegen, hochstemmen
  AM_Treffer_Taumeln / AM_Treffer_Stolpern   leichter Treffer von vorn / hinten
Anrempeln: A_Treffer_Zurueck / _Seite_Links / _Seite_Rechts für Leute (EwigfelsStoryNPC), AM_Treffer_Schulter für die Spielfigur (nur Oberkörper, sie läuft weiter)
Die Posen rechnet Scripts/Tools/treffer_posen.py (vorher laufen lassen); fehlt dessen Skelettdatei, wird sie hier geschrieben.
"""
import json
import os

import unreal

ZIEL = "/Game/Animations/Combat/Treffer"
QUELLE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Saved", "Treffer")
eal, X, S = unreal.EditorAssetLibrary, unreal.AnimPoseExtensions, unreal.AnimPoseSpaces
tools = unreal.AssetToolsHelpers.get_asset_tools()
uefn = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")

if not os.path.exists(QUELLE + "/skelett.json"):
    opt = unreal.AnimPoseEvaluationOptions()
    opt.set_editor_property("optional_skeletal_mesh", uefn)
    p = X.get_anim_pose_at_time(unreal.load_asset("/Game/Characters/UEFN_Mannequin/Animations/Idle/M_Neutral_Stand_Idle_Loop"), 0.0, opt)
    namen = [str(b) for b in X.get_bone_names(p)]
    komp = unreal.new_object(unreal.SkeletalMeshComponent)
    komp.set_skeletal_mesh_asset(uefn)

    def werte(t):
        return [t.translation.x, t.translation.y, t.translation.z, t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w]
    os.makedirs(QUELLE, exist_ok=True)
    json.dump({"knochen": namen, "eltern": {b: str(komp.get_parent_bone(b)) for b in namen}, "idle": {b: werte(X.get_bone_pose(p, b, S.WORLD)) for b in namen},
               "idle_lokal": {b: werte(X.get_bone_pose(p, b, S.LOCAL)) for b in namen}, "ref": {b: werte(X.get_ref_bone_pose(p, b, S.WORLD)) for b in namen}}, open(QUELLE + "/skelett.json", "w"))
    unreal.log("TREFFER Skelett geschrieben, jetzt treffer_posen.py laufen lassen")

for name in ("Wurf", "Sturz", "Taumeln", "Stolpern", "Zurueck", "Seite_Links", "Seite_Rechts", "Schulter"):
    ganz = name != "Schulter"
    daten = json.load(open("%s/%s.json" % (QUELLE, name)))
    BILDRATE = daten["bildrate"]   # 30: bei 60 stürzt die Kompression ab
    n = len(next(iter(daten["spuren"].values())))
    KNOCHEN = list(daten["spuren"])
    spuren = {b: ([unreal.Vector(*w[:3]) for w in ws], [unreal.Quat(*w[3:]) for w in ws], [unreal.Vector(1, 1, 1)] * n) for b, ws in daten["spuren"].items()}
    ziel = "%s/A_Treffer_%s" % (ZIEL, name)
    if eal.does_asset_exist(ziel):
        eal.delete_asset(ziel)
    f = unreal.AnimSequenceFactory()
    f.set_editor_property("target_skeleton", uefn.get_editor_property("skeleton"))
    f.set_editor_property("preview_skeletal_mesh", uefn)
    seq = tools.create_asset("A_Treffer_" + name, ZIEL, unreal.AnimSequence, f)
    ctl = seq.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("Treffer"), False)
    ctl.set_frame_rate(unreal.FrameRate(BILDRATE, 1), False)
    ctl.set_number_of_frames(unreal.FrameNumber(n - 1), False)
    for b, (p, r, s) in spuren.items():
        ctl.add_bone_curve(b, False)
        ctl.set_bone_track_keys(b, p, r, s, False)
    ctl.close_bracket(False)
    lib = unreal.AnimationLibrary      # Fuß-Automatik aus, siehe build_ganzkoerper.py
    if lib.does_curve_exist(seq, "EwigfelsLiegt", unreal.RawCurveTrackTypes.RCT_FLOAT):
        lib.remove_curve(seq, "EwigfelsLiegt")
    if ganz:
        lib.add_curve(seq, "EwigfelsLiegt")
        lib.add_float_curve_keys(seq, "EwigfelsLiegt", [0.0, seq.get_play_length()], [1.0, 1.0])
    eal.save_loaded_asset(seq)

    ziel = "%s/AM_Treffer_%s" % (ZIEL, name)
    if eal.does_asset_exist(ziel):
        eal.delete_asset(ziel)
    f = unreal.AnimMontageFactory()
    f.set_editor_property("source_animation", seq)
    f.set_editor_property("target_skeleton", uefn.get_editor_property("skeleton"))
    m = tools.create_asset("AM_Treffer_" + name, ZIEL, unreal.AnimMontage, f)
    spur = m.get_editor_property("slot_anim_tracks")
    spur[0].set_editor_property("slot_name", "DefaultSlot" if ganz else "UpperBody")
    m.set_editor_property("slot_anim_tracks", spur)
    for k, v in (("blend_in", 0.05), ("blend_out", 0.28)):
        b = m.get_editor_property(k)
        b.set_editor_property("blend_time", v)
        m.set_editor_property(k, b)
    m.set_preview_skeletal_mesh(uefn)
    eal.save_loaded_asset(m)
    unreal.log("TREFFER %s %.2f s, Montage %.2f s, %d Knochen" % (name, seq.get_play_length(), m.get_play_length(), len(KNOCHEN)))
