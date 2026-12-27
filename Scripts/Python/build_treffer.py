"""
Treffer-Bewegungen der Spielfigur (UEFN-Skelett) -> /Game/Animations/Combat/Treffer, Montagen im DefaultSlot (ganzer Körper):
  AM_Treffer_Wurf      von vorn weggeschleudert: rücklings fallen, Schwung über den Rücken, wieder auf die Füße rollen
  AM_Treffer_Sturz     von hinten: nach vorn geworfen und abrollen
  AM_Treffer_Taumeln / AM_Treffer_Stolpern   leichter Treffer von vorn / hinten
Zusammengesetzt aus Gideon-Clips (umgezielt) und der Mixamo-Rolle (vorher import_mixamo_dodge.py). Den Weg macht die Kapsel, der Körper bleibt am Ort.
"""
import unreal

ZIEL = "/Game/Animations/Combat/Treffer"
GIDEON = "/Game/ParagonGideon/Characters/Heroes/Gideon/Animations/"
ROLLE = "/Game/Animations/Combat/Retarget/Mixamo_Vor_Anim_UEFN"
BILDRATE = 30  # bei 60 stürzt die Kompression ab (Zielrate 30, ungerade Bildzahl)
BODEN = 12.0  # so hoch liegen Hüfte, Brust und Kopf mindestens (cm)
# Abschnitte: (Clip, Zeit im Ergebnis von, bis, Zeit im Clip von, bis). Überlappung = weiche Blende.
STUECKE = {
    "Wurf": [("Death_Back", 0.0, 0.10, 0.45, 0.95), ("Death_Back", 0.10, 0.58, 0.95, 1.62), ("Death_Back", 0.58, 1.08, 1.62, 2.05), ("Rolle", 0.88, 1.55, 0.60, 1.10)],
    "Sturz": [("Rolle", 0.0, 1.15, 0.10, 1.10)],
    "Taumeln": [("Death_Back", 0.0, 0.32, 0.40, 1.02), ("Stun_End", 0.22, 0.85, 0.98, 1.60)],
    "Stolpern": [("Death_Fwd", 0.0, 0.34, 0.0, 0.62), ("Stun_End", 0.24, 0.90, 0.88, 1.60)],
}
eal, X, S = unreal.EditorAssetLibrary, unreal.AnimPoseExtensions, unreal.AnimPoseSpaces
SRC, TGT = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET
tools = unreal.AssetToolsHelpers.get_asset_tools()
gideon = unreal.load_asset("/Game/ParagonGideon/Characters/Heroes/Gideon/Meshes/Gideon")
uefn = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin")
rig_g = unreal.load_asset("/Game/Animations/Magic/Gesten/Retarget/IK_Gideon")
rig_u = unreal.load_asset("/Game/Characters/UEFN_Mannequin/Rigs/IK_UEFN_Mannequin")

pfad = ZIEL + "/RTG_Gideon_to_UEFN"
rtg = unreal.load_asset(pfad) if eal.does_asset_exist(pfad) else tools.create_asset("RTG_Gideon_to_UEFN", ZIEL, unreal.IKRetargeter, unreal.IKRetargetFactory())
c = unreal.IKRetargeterController.get_controller(rtg)
for seite, rig, mesh in ((SRC, rig_g, gideon), (TGT, rig_u, uefn)):
    c.set_ik_rig(seite, rig)
    c.set_preview_mesh(seite, mesh)
if not c.get_num_retarget_ops():
    c.add_default_ops()
for seite, rig in ((SRC, rig_g), (TGT, rig_u)):
    c.assign_ik_rig_to_all_ops(seite, rig)
c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
c.auto_align_all_bones(TGT)
for i in range(c.get_num_retarget_ops()):
    if str(c.get_op_name(i)) == "Root Motion":
        c.get_op_controller(i).set_source_root_bone("root")
        c.get_op_controller(i).set_target_root_bone("root")   # Vorgabe "pelvis" risse Hüfte und Beine auseinander
eal.save_loaded_asset(rtg)

namen = sorted({s[0] for st in STUECKE.values() for s in st if s[0] != "Rolle"})
for n in namen:
    if eal.does_asset_exist("%s/%s_U" % (ZIEL, n)):
        eal.delete_asset("%s/%s_U" % (ZIEL, n))
unreal.IKRetargetBatchOperation.duplicate_and_retarget([eal.find_asset_data(GIDEON + n) for n in namen], gideon, uefn, rtg, "", "", "", "_U", ZIEL, False, False, True)
clips = {n: unreal.load_asset("%s/%s_U" % (ZIEL, n)) for n in namen}
clips["Rolle"] = unreal.load_asset(ROLLE)
opt = unreal.AnimPoseEvaluationOptions()
opt.set_editor_property("optional_skeletal_mesh", uefn)
KNOCHEN = [str(b) for b in X.get_bone_names(X.get_anim_pose_at_time(clips["Rolle"], 0.0, opt))]
M = unreal.MathLibrary


def pose(clip, t):
    p = X.get_anim_pose_at_time(clips[clip], min(t, clips[clip].get_play_length() - 0.001), opt)
    r = {b: X.get_bone_pose(p, b, S.LOCAL) for b in KNOCHEN}
    welt = {b: X.get_bone_pose(p, b, S.WORLD).translation for b in ("pelvis", "spine_03", "head")}
    r["pelvis"] = X.get_bone_pose(p, "pelvis", S.WORLD)          # Hüfte in Figur-Koordinaten, Wurzel steht still
    tiefe = max(0.0, BODEN - min(v.z for v in welt.values()))
    h = r["pelvis"].translation
    r["pelvis"] = unreal.Transform(unreal.Vector(0, 0, h.z + tiefe), r["pelvis"].rotation.rotator(), r["pelvis"].scale3d)
    r["root"] = unreal.Transform()
    return r


for name, stuecke in STUECKE.items():
    ende = stuecke[-1][2]
    n = int(round(ende * BILDRATE)) + 1
    spuren = {b: ([], [], []) for b in KNOCHEN}
    for i in range(n):
        t = i / BILDRATE
        aktiv = [s for s in stuecke if s[1] <= t <= s[2]] or [stuecke[-1]]
        posen = [pose(s[0], s[3] + (s[4] - s[3]) * (t - s[1]) / (s[2] - s[1])) for s in aktiv[-2:]]
        a = 1.0
        if len(posen) == 2 and aktiv[-2][2] > aktiv[-1][1]:
            a = (t - aktiv[-1][1]) / (aktiv[-2][2] - aktiv[-1][1])
            a = a * a * (3 - 2 * a)
        for b in KNOCHEN:
            x = posen[-1][b] if len(posen) == 1 else M.t_lerp(posen[0][b], posen[1][b], a, unreal.LerpInterpolationMode.QUAT_INTERP)
            for liste, wert in zip(spuren[b], (x.translation, x.rotation, x.scale3d)):
                liste.append(wert)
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
    eal.save_loaded_asset(seq)

    ziel = "%s/AM_Treffer_%s" % (ZIEL, name)
    if eal.does_asset_exist(ziel):
        eal.delete_asset(ziel)
    f = unreal.AnimMontageFactory()
    f.set_editor_property("source_animation", seq)
    f.set_editor_property("target_skeleton", uefn.get_editor_property("skeleton"))
    m = tools.create_asset("AM_Treffer_" + name, ZIEL, unreal.AnimMontage, f)
    spur = m.get_editor_property("slot_anim_tracks")
    spur[0].set_editor_property("slot_name", "DefaultSlot")
    m.set_editor_property("slot_anim_tracks", spur)
    for k, v in (("blend_in", 0.06), ("blend_out", 0.28)):
        b = m.get_editor_property(k)
        b.set_editor_property("blend_time", v)
        m.set_editor_property(k, b)
    m.set_preview_skeletal_mesh(uefn)
    eal.save_loaded_asset(m)
    unreal.log("TREFFER %s %.2f s, Montage %.2f s, %d Knochen" % (name, seq.get_play_length(), m.get_play_length(), len(KNOCHEN)))
