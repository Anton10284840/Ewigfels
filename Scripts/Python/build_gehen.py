"""
Gehen und Laufen für Gegner mit dem Gideon-Körper: Paragon hat nur einen Trab, langsam abgespielt sah das wie Zeitlupe aus.
Zielt die Geh- und Laufschleifen des UEFN-Mannequins auf Gideon um -> /Game/Characters/Gegner/Gehen/*_G (Ordner Content/Characters ist nicht im Git).
Ohne Grafikkarte: UnrealEditor-Cmd.exe Ewigfels.uproject -run=pythonscript -script="<Pfad>/build_gehen.py" -nullrhi
"""
import unreal

OUT = "/Game/Characters/Gegner/Gehen"
UEFN = "/Game/Characters/UEFN_Mannequin/Animations/"
CLIPS = ["Walk/M_Neutral_Walk_Loop_F", "Walk/M_Neutral_Walk_Loop_B", "Walk/M_Neutral_Walk_Loop_LL", "Walk/M_Neutral_Walk_Loop_RR", "Run/M_Neutral_Run_Loop_F"]
SRC, TGT = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET
eal = unreal.EditorAssetLibrary

gideon = unreal.load_asset("/Game/ParagonGideon/Characters/Heroes/Gideon/Meshes/Gideon")
uefn = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
rig_u = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Rigs/IK_UEFN_Mannequin")
rig_g = unreal.load_asset("/Game/Animations/Magic/Gesten/Retarget/IK_Gideon")  # aus create_gesture_montages.py

path = OUT + "/RTG_UEFN_to_Gideon"
rtg = unreal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    "RTG_UEFN_to_Gideon", OUT, unreal.IKRetargeter, unreal.IKRetargetFactory())
c = unreal.IKRetargeterController.get_controller(rtg)
for seite, rig, mesh in ((SRC, rig_u, uefn), (TGT, rig_g, gideon)):
    c.set_ik_rig(seite, rig)
    c.set_preview_mesh(seite, mesh)
if not c.get_num_retarget_ops():
    c.add_default_ops()
for seite, rig in ((SRC, rig_u), (TGT, rig_g)):
    c.assign_ik_rig_to_all_ops(seite, rig)
c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
c.auto_align_all_bones(TGT)
for i in range(c.get_num_retarget_ops()):
    if str(c.get_op_name(i)) == "Root Motion":
        # Vorgabe ist "pelvis": dann wandert die Wurzel mit der Hüfte und das Wippen beim Gehen fehlt
        c.get_op_controller(i).set_source_root_bone("root")

for n in CLIPS:
    alt = "%s/%s_G" % (OUT, n.split("/")[-1])
    if eal.does_asset_exist(alt):
        eal.delete_asset(alt)
unreal.IKRetargetBatchOperation.duplicate_and_retarget([eal.find_asset_data(UEFN + n) for n in CLIPS], uefn, gideon, rtg, "", "", "", "_G", OUT, False, False, True)
opt = unreal.AnimPoseEvaluationOptions()
opt.set_editor_property("optional_skeletal_mesh", gideon)
for n in CLIPS:
    a = unreal.load_asset("%s/%s_G" % (OUT, n.split("/")[-1]))
    if not a:
        unreal.log_error("GEHEN fehlt: " + n)
        continue
    # Der Körper wird von der Bewegung geschoben, der Clip bleibt am Ort
    a.set_editor_property("enable_root_motion", True)
    a.set_editor_property("force_root_lock", True)
    eal.save_loaded_asset(a)
    werte = {b: [] for b in ("pelvis", "foot_l", "foot_r", "head")}
    for k in range(24):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(a, a.get_play_length() * k / 24, opt)
        w = unreal.AnimPoseExtensions.get_bone_pose(pose, "root", unreal.AnimPoseSpaces.WORLD).translation
        for b in werte:
            t = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
            werte[b].append((t - w).to_tuple())
    unreal.log("GEHEN %s %s" % (a.get_name(), " | ".join("%s z %.0f..%.0f y %.0f..%.0f" % (b, min(p[2] for p in v), max(p[2] for p in v), min(p[1] for p in v), max(p[1] for p in v)) for b, v in werte.items())))
