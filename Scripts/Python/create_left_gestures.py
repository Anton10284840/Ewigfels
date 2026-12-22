"""
Linke Hand: gespiegelte Gesten für Ketten (Grundangriff rechts–links–rechts) und Haltepose beim Schild.
Nach create_gesture_montages.py bei geschlossenem Editor ausführen (kann wiederholt werden):
  UnrealEditor-Cmd.exe Ewigfels.uproject -run=pythonscript -script="<Pfad>/create_left_gestures.py"
Danach je Geste mit "Zauber los": Ewigfels.FX.Notify /Game/Animations/Magic/Gesten/AM_Geste_<geste>_L l

Macht (in /Game/Animations/Magic/Gesten):
  AM_Geste_flick_L   = AM_Geste_flick gespiegelt
  AM_Schild_Halten   = Geste "stiff" gespiegelt, Moment mit der Hand am weitesten vorn, bleibt stehen bis zum Loslassen
"""
import traceback
import unreal

DIR = "/Game/Animations/Magic/Gesten"
RTG = DIR + "/Retarget"
MESH = "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin"
SLOT = "UpperBody"
IDLE = "/Game/Characters/UEFN_Mannequin/Animations/Idle/M_Neutral_Stand_Idle_Loop"  # rechter Arm hängt beim Schild locker
MIRROR = ["flick"]

eal = unreal.EditorAssetLibrary
ape = unreal.AnimPoseExtensions
lib = unreal.AnimationLibrary
LOCAL, WORLD = unreal.AnimPoseSpaces.LOCAL, unreal.AnimPoseSpaces.WORLD


def log(msg):
    unreal.log("[Ewigfels Links] " + msg)


def other(bone):
    for a, b in (("_l", "_r"), ("_r", "_l")):
        if bone.endswith(a):
            return bone[:-2] + b
        if a + "_" in bone:
            return bone.replace(a + "_", b + "_")
    return bone


def qmul(a, b):  # wie FQuat: erst b, dann a
    return (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
            a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
            a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
            a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qt(q):
    return (q.x, q.y, q.z, q.w)


def mirror(q):  # Spiegelebene x = 0 (die Figur schaut im Mesh nach +Y)
    return (q[0], -q[1], -q[2], q[3])


def mirrored_copy(name, src_path):
    path = "%s/%s" % (RTG, name)
    src = unreal.load_asset(src_path)
    if not src:
        raise RuntimeError("fehlt: " + src_path)
    clip = unreal.load_asset(path) if eal.does_asset_exist(path) else eal.duplicate_asset(src_path, path)
    opts = unreal.AnimPoseEvaluationOptions()
    n = lib.get_num_frames(src) + 1
    poses = [ape.get_anim_pose_at_frame(src, i, opts) for i in range(n)]
    bones = [str(b) for b in ape.get_bone_names(poses[0])]
    have = set(bones)
    parent = {}
    for b in bones:
        chain = [str(x) for x in lib.find_bone_path_to_root(src, b)]
        parent[b] = chain[1] if len(chain) > 1 and chain[1] in have else None
    ref = {b: qt(ape.get_ref_bone_pose(poses[0], b, WORLD).rotation) for b in bones}
    ctl = clip.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("Spiegeln"), False)
    keys = {b: ([], [], []) for b in bones}
    for pose in poses:
        cs = {}
        for b in bones:
            o = other(b) if other(b) in have else b
            r = qt(ape.get_bone_pose(pose, o, WORLD).rotation)
            cs[b] = qmul(qmul(mirror(r), qinv(mirror(ref[o]))), ref[b])
        for b in bones:
            p = parent[b]
            q = qmul(qinv(cs[p]), cs[b]) if p else cs[b]
            loc = ape.get_ref_bone_pose(pose, b, LOCAL)
            t = loc.translation
            if other(b) == b and p and other(p) == p:
                # Mittelkette (Hüfte, Wirbelsäule, Kopf): Ort der Quelle spiegeln, im gespiegelten Elternknochen ausdrücken
                w, pw = (ape.get_bone_pose(pose, x, WORLD).translation for x in (b, p))
                d = qmul(qmul(qinv(cs[p]), (pw.x - w.x, w.y - pw.y, w.z - pw.z, 0.0)), cs[p])
                t = unreal.Vector(d[0], d[1], d[2])
            keys[b][0].append(t)
            keys[b][1].append(unreal.Quat(*q))
            keys[b][2].append(loc.scale3d)
    tracks = {str(t) for t in lib.get_animation_track_names(src)}
    bad = [b for b in bones if b in tracks and not ctl.set_bone_track_keys(b, keys[b][0], keys[b][1], keys[b][2], False)]
    ctl.close_bracket(False)
    eal.save_loaded_asset(clip)
    log("%s: %d Bilder, %d Knochen, nicht gesetzt: %s" % (name, n, len(bones), bad))
    return clip


def hold_copy(name, src):
    """Eine einzige Pose (linke Hand am weitesten vorn) als kurzer Clip."""
    path = "%s/%s" % (RTG, name)
    clip = unreal.load_asset(path) if eal.does_asset_exist(path) else eal.duplicate_asset(src.get_path_name().split(".")[0], path)
    opts = unreal.AnimPoseEvaluationOptions()
    n = lib.get_num_frames(src) + 1
    poses = [ape.get_anim_pose_at_frame(src, i, opts) for i in range(n)]
    reach = [ape.get_bone_pose(p, "hand_l", WORLD).translation for p in poses]
    best = max(range(n), key=lambda i: reach[i].y)
    m = lib.get_num_frames(clip) + 1
    ctl = clip.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("Halten"), False)
    idle = ape.get_anim_pose_at_frame(unreal.load_asset(IDLE), 0, opts)
    for t in lib.get_animation_track_names(clip):
        # rechter Arm samt Fingern aus dem ruhigen Stand, sonst hängt die gespiegelte zweite Hand neben dem Kopf
        path_up = [str(x) for x in lib.find_bone_path_to_root(src, t)]
        l = ape.get_bone_pose(idle if "clavicle_r" in path_up else poses[best], t, LOCAL)
        ctl.set_bone_track_keys(t, [l.translation] * m, [l.rotation] * m, [l.scale3d] * m, False)
    ctl.close_bracket(False)
    eal.save_loaded_asset(clip)
    log("%s: Bild %d, Hand links bei %s" % (name, best, reach[best]))
    return clip


def montage(name, clip, hold=False, blend_in=0.12):
    path = "%s/%s" % (DIR, name)
    mesh = unreal.load_asset(MESH)
    if eal.does_asset_exist(path):
        m = unreal.load_asset(path)
    else:
        f = unreal.AnimMontageFactory()
        f.set_editor_property("source_animation", clip)
        f.set_editor_property("target_skeleton", mesh.get_editor_property("skeleton"))
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, unreal.AnimMontage, f)
    tracks = m.get_editor_property("slot_anim_tracks")
    tr = tracks[0]
    tr.set_editor_property("slot_name", SLOT)
    tracks[0] = tr
    m.set_editor_property("slot_anim_tracks", tracks)
    for prop, val in (("blend_in", blend_in), ("blend_out", 0.18)):
        b = m.get_editor_property(prop)
        b.set_editor_property("blend_time", val)
        m.set_editor_property(prop, b)
    if hold:
        m.set_editor_property("enable_auto_blend_out", False)
    m.set_preview_skeletal_mesh(mesh)
    eal.save_loaded_asset(m)
    log("%s fertig (%.2f s)" % (name, m.get_play_length()))


def main():
    try:
        for g in MIRROR:
            montage("AM_Geste_%s_L" % g, mirrored_copy("A_Geste_%s_L" % g, "%s/A_Geste_%s" % (RTG, g)))
        stiff = mirrored_copy("A_Geste_stiff_L", RTG + "/A_Geste_stiff")
        montage("AM_Schild_Halten", hold_copy("A_Schild_Halten", stiff), hold=True, blend_in=0.1)
        log("Fertig")
    except Exception:
        unreal.log_error("[Ewigfels Links] FEHLER\n" + traceback.format_exc())


main()
