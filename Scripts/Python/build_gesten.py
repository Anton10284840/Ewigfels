"""
Zauberbewegungen aus Blender (Scripts/Blender/zauber_gesten.py -> Saved/Zauber/Gesten) importieren und Montagen bauen:
  AM_Geste_<g>        Oberkörper (Slot UpperBody), im Laufen
  AM_Geste_<g>_Stand  ganzer Körper (DefaultSlot + UpperBody), im Stehen
Beide mit "Zauber los" bei 0,30 s. AM_Schild_Halten(_Stand) bleibt auf der letzten Pose stehen (EwigfelsCharacter::HandleShieldChanged).
Vorher die alten AM_*.uasset löschen, wenn sich die Länge einer Geste ändert (SequenceLength ist in Python nur lesbar).
"""
import os

import unreal

QUELLE = os.path.join(unreal.SystemLibrary.get_project_directory(), "Saved", "Zauber", "Gesten")
ZIEL = "/Game/Animations/Magic/Gesten"
LOS = 0.30
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
netz = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
skelett = netz.get_editor_property("skeleton")
los_klasse = unreal.load_class(None, "/Script/Ewigfels.EwigfelsAnimNotify_SpellRelease")


def importieren(name):
    ui = unreal.FbxImportUI()
    for k, v in dict(import_animations=True, import_mesh=False, import_materials=False, import_textures=False, automated_import_should_detect_type=False,
                     skeleton=skelett, mesh_type_to_import=unreal.FBXImportType.FBXIT_ANIMATION).items():
        ui.set_editor_property(k, v)
    ui.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
    ui.anim_sequence_import_data.set_editor_property("remove_redundant_keys", False)
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.options = os.path.join(QUELLE, name + ".fbx"), ZIEL + "/Blender", ui
    t.automated, t.replace_existing, t.save = True, True, True
    tools.import_asset_tasks([t])
    return unreal.load_asset(ZIEL + "/Blender/" + name)


def montage(seq, name, slots, ausblenden, los):
    pfad = ZIEL + "/" + name
    m = unreal.load_asset(pfad) if eal.does_asset_exist(pfad) else None
    if not m:
        f = unreal.AnimMontageFactory()
        f.set_editor_property("source_animation", seq)
        f.set_editor_property("target_skeleton", skelett)
        m = tools.create_asset(name, ZIEL, unreal.AnimMontage, f)
    laenge = seq.get_play_length()
    spuren = []
    for s in slots:
        teil = unreal.AnimSegment()
        teil.import_text('(AnimReference="%s",StartPos=0.0,AnimStartTime=0.0,AnimEndTime=%f,AnimPlayRate=1.0,LoopingCount=1)' % (seq.get_path_name(), laenge))
        spur = unreal.AnimTrack()
        spur.set_editor_property("anim_segments", [teil])
        tr = unreal.SlotAnimationTrack()
        tr.set_editor_property("slot_name", s)
        tr.set_editor_property("anim_track", spur)
        spuren.append(tr)
    m.set_editor_property("slot_anim_tracks", spuren)
    for k, v in (("blend_in", 0.09), ("blend_out", ausblenden)):
        b = m.get_editor_property(k)
        b.set_editor_property("blend_time", v)
        m.set_editor_property(k, b)
    if los:
        al = unreal.AnimationLibrary
        al.remove_all_animation_notify_tracks(m)
        al.add_animation_notify_track(m, "Zauber", unreal.LinearColor(1, 0.8, 0.2, 1))
        n = al.add_animation_notify_event(m, "Zauber", LOS, los_klasse)
        if name.startswith("AM_Geste_flick_L"):
            n.set_editor_property("hand", unreal.EwigfelsCastHand.LEFT)
    else:
        m.set_editor_property("enable_auto_blend_out", False)       # Halten: letzte Pose bleibt stehen
    m.set_preview_skeletal_mesh(netz)
    eal.save_loaded_asset(m)
    unreal.log("[Gesten] %s %.2f s (soll %.2f)" % (name, m.get_play_length(), laenge))


X = unreal.AnimPoseExtensions
for datei in sorted(os.listdir(QUELLE)):
    if not datei.endswith(".fbx"):
        continue
    g = datei[len("A_Zauber_"):-4]
    seq = importieren(datei[:-4])
    h = X.get_bone_pose(X.get_anim_pose_at_time(seq, LOS, unreal.AnimPoseEvaluationOptions()), "hand_r", unreal.AnimPoseSpaces.WORLD).translation
    unreal.log("[Gesten] %s Hand rechts bei LOS %.1f %.1f %.1f" % (g, h.x, h.y, h.z))
    if g == "schild":
        for n, s in (("AM_Schild_Halten", ["UpperBody"]), ("AM_Schild_Halten_Stand", ["DefaultSlot", "UpperBody"])):
            montage(seq, n, s, 0.25, False)
        continue
    montage(seq, "AM_Geste_" + g, ["UpperBody"], 0.3, True)
    montage(seq, "AM_Geste_%s_Stand" % g, ["DefaultSlot", "UpperBody"], 0.35, True)
