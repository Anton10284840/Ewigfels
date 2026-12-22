"""
Ausweich-Animationen von Mixamo (gratis, Adobe-Konto, siehe CREDITS.md) für unsere Spielfigur (UEFN-Skelett).
Bei geschlossenem Editor ausführen (kann wiederholt werden):
  UnrealEditor-Cmd.exe Ewigfels.uproject -run=pythonscript -script="<Pfad>/import_mixamo_dodge.py"
Ordner mit den FBX-Dateien: Umgebungsvariable EWIGFELS_MIXAMO_DIR (Standard: %USERPROFILE%\\Downloads).

Macht:
  1. FBX importieren nach /Game/Animations/Combat/Mixamo (erste Datei mit Figur legt Mixamo-Skelett an)
  2. IK Rig Mixamo + Retargeter Mixamo -> UEFN, Animationen umzielen
  3. Hüft-Weg aus den Animationen nehmen (Mixamo ist nicht "In Place"): die Strecke macht die Spielfigur selbst,
     sonst läuft der Körper der Kapsel davon und springt am Ende zurück. Körper dabei über dem Boden halten.
  4. Montagen im DefaultSlot (ganzer Körper): AM_Rolle_Vor (Rolle), AM_Rolle_Links/Rechts/Zurueck (Ausweichschritt)
Zuordnung nach Dateiname: "roll" -> Vor, "left" -> Links, "right" -> Rechts, "back" -> Zurueck. Pro Richtung zählt
"Standing Dodge *" vor "Dodging *", sonst die neueste Datei.
"""
import glob
import os
import traceback
import unreal

SRC_DIR = os.environ.get("EWIGFELS_MIXAMO_DIR", os.path.join(os.path.expanduser("~"), "Downloads"))
TARGET_MESH = "/Game/Characters/UEFN_Mannequin/Meshes/SKM_UEFN_Mannequin"
TARGET_RIG = "/Game/Characters/UEFN_Mannequin/Rigs/IK_UEFN_Mannequin"
OUT_DIR = "/Game/Animations/Combat"
IMP_DIR = OUT_DIR + "/Mixamo"
RTG_DIR = OUT_DIR + "/Retarget"
SLOT = "DefaultSlot"
# Richtung -> Montagename, Stichwörter im Dateinamen (klein geschrieben)
TRIM = {"Vor": (0.03, 1.13), "Links": (0.08, 0.88), "Rechts": (0.05, 0.85), "Zurueck": (0.14, 1.0)}  # Sekunden im Clip
MIN_Z = 13.0  # tiefster erlaubter Punkt von Hüfte/Kopf über dem Boden (cm)
DIRECTIONS = [("Vor", ("roll",)), ("Links", ("left",)), ("Rechts", ("right",)), ("Zurueck", ("back",))]

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
SRC = unreal.RetargetSourceOrTarget.SOURCE
TGT = unreal.RetargetSourceOrTarget.TARGET


def log(msg):
    unreal.log("[Ewigfels Rolle] " + msg)


def make_or_load(path, cls, factory):
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    folder, name = path.rsplit("/", 1)
    return tools.create_asset(name, folder, cls, factory)


def pick_files():
    # "Standing Dodge *" zuerst: kurze Schritte aus dem Stand, passen zum Lock-on (Blick bleibt beim Gegner);
    # die größeren "Dodging *"-Sprünge nur als Ersatz. Sonst die neueste Datei.
    files = sorted(glob.glob(os.path.join(SRC_DIR, "*.fbx")),
                   key=lambda f: ("standing" in os.path.basename(f).lower(), os.path.getmtime(f)), reverse=True)
    chosen = {}
    for direction, keys in DIRECTIONS:
        for f in files:
            n = os.path.basename(f).lower()
            # "roll" nur für vorn; Schritte dürfen kein "roll" enthalten
            if any(k in n for k in keys) and (direction == "Vor" or "roll" not in n):
                chosen[direction] = f
                break
    log("Quelle %s: %s" % (SRC_DIR, {d: os.path.basename(f) for d, f in chosen.items()}))
    return chosen


def import_fbx(path, name, skeleton):
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = IMP_DIR
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("automated_import_should_detect_type", False)
    if skeleton:
        ui.set_editor_property("import_mesh", False)
        ui.set_editor_property("skeleton", skeleton)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    else:
        ui.set_editor_property("import_mesh", True)
        ui.set_editor_property("import_as_skeletal", True)
        ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
    ui.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
    task.options = ui
    tools.import_asset_tasks([task])
    imported = [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
    log("importiert %s: %s" % (name, [type(a).__name__ + " " + a.get_name() for a in imported if a]))
    return imported


def import_all(chosen):
    mesh = skeleton = None
    anims = {}
    # Zuerst die Rolle (enthält die Figur), daraus Mesh + Skelett
    for direction, _ in DIRECTIONS:
        if direction not in chosen:
            continue
        assets = import_fbx(chosen[direction], "Mixamo_" + direction, skeleton)
        for a in assets:
            if isinstance(a, unreal.SkeletalMesh) and not mesh:
                mesh = a
                skeleton = a.get_editor_property("skeleton")
            elif isinstance(a, unreal.AnimSequence):
                anims[direction] = a
        if direction not in anims:  # erneuter Import meldet die Animation der Figur-Datei nicht mit
            again = "%s/Mixamo_%s_Anim" % (IMP_DIR, direction)
            if eal.does_asset_exist(again):
                anims[direction] = unreal.load_asset(again)
    if not mesh:
        raise RuntimeError("Keine Figur in den FBX-Dateien gefunden (Rolle mit 'With Skin' laden)")
    return mesh, anims


def build_retargeter(src_mesh):
    target_mesh = unreal.load_asset(TARGET_MESH)
    target_rig = unreal.load_asset(TARGET_RIG)
    rig = make_or_load(RTG_DIR + "/IK_Mixamo", unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    rc = unreal.IKRigController.get_controller(rig)
    rc.set_skeletal_mesh(src_mesh)
    if not rc.get_retarget_chains():
        ok = rc.apply_auto_generated_retarget_definition()
        log("IK_Mixamo Ketten automatisch: %s, %d Ketten, Wurzel %s" % (ok, len(rc.get_retarget_chains()), rc.get_retarget_root()))
    eal.save_loaded_asset(rig)
    rtg = make_or_load(RTG_DIR + "/RTG_Mixamo_to_UEFN", unreal.IKRetargeter, unreal.IKRetargetFactory())
    c = unreal.IKRetargeterController.get_controller(rtg)
    c.set_ik_rig(SRC, rig)
    c.set_ik_rig(TGT, target_rig)
    c.set_preview_mesh(SRC, src_mesh)
    c.set_preview_mesh(TGT, target_mesh)
    c.add_default_ops()
    c.assign_ik_rig_to_all_ops(SRC, rig)
    c.assign_ik_rig_to_all_ops(TGT, target_rig)
    c.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    c.auto_align_all_bones(TGT)
    eal.save_loaded_asset(rtg)
    log("RTG_Mixamo_to_UEFN bereit")
    return rtg, target_mesh


def retarget(rtg, src_mesh, target_mesh, anims):
    data = [eal.find_asset_data(a.get_path_name().split(".")[0]) for a in anims.values()]
    unreal.IKRetargetBatchOperation.duplicate_and_retarget(data, src_mesh, target_mesh, rtg, "", "", "", "_UEFN", RTG_DIR, False, False, True)
    out = {}
    for direction, a in anims.items():
        path = "%s/%s_UEFN" % (RTG_DIR, a.get_name())
        out[direction] = unreal.load_asset(path)
        if not out[direction]:
            raise RuntimeError("Umzielen fehlgeschlagen: " + path)
        eal.save_loaded_asset(out[direction])
    return out


def make_in_place(clip):
    """Waagerechten Weg der Hüfte entfernen. Idempotent, weil die Clips vorher frisch umgezielt wurden."""
    ape, local, world = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.LOCAL, unreal.AnimPoseSpaces.WORLD
    n = unreal.AnimationLibrary.get_num_frames(clip) + 1
    opts = unreal.AnimPoseEvaluationOptions()
    pos, rot, scl, start = [], [], [], None
    for i in range(n):
        pose = ape.get_anim_pose_at_frame(clip, i, opts)
        root = ape.get_bone_pose(pose, "root", world)
        t = ape.get_bone_pose(pose, "pelvis", local)
        w = ape.get_bone_pose(pose, "pelvis", world).translation
        start = start or unreal.Vector(w.x, w.y, 0.0)
        low = min(w.z, ape.get_bone_pose(pose, "head", world).translation.z)
        target = unreal.Vector(start.x, start.y, w.z + max(0.0, MIN_Z - low))
        pos.append(unreal.MathLibrary.inverse_transform_location(root, target))
        rot.append(t.rotation)
        scl.append(t.scale3d)
    ctl = clip.get_editor_property("controller")
    ctl.open_bracket(unreal.Text("In Place"), False)
    ok = ctl.set_bone_track_keys("pelvis", pos, rot, scl, False)
    ctl.close_bracket(False)
    eal.save_loaded_asset(clip)
    log("%s in place: %s, %d Bilder" % (clip.get_name(), ok, n))


def trim(clip, start, end):
    """Clip auf [start, end] kürzen (Montagen übernehmen die Länge der Quelle, siehe create_gesture_montages.py)."""
    if clip.get_play_length() < end - start + 0.05:
        return
    lib, fn = unreal.AnimationLibrary, unreal.FrameNumber
    ctl = clip.get_editor_property("controller")
    total = lib.get_num_frames(clip)
    f0, f1 = lib.get_frame_at_time(clip, start), min(lib.get_frame_at_time(clip, end), total)
    if f1 < total:
        ctl.resize_in_frames(fn(f1), fn(f1), fn(total), True)
    if f0 > 0:
        ctl.resize_in_frames(fn(f1 - f0), fn(0), fn(f0), True)
    eal.save_loaded_asset(clip)


def make_montage(direction, clip, target_mesh):
    name = "AM_Rolle_" + direction
    path = "%s/%s" % (OUT_DIR, name)
    if eal.does_asset_exist(path):
        m = unreal.load_asset(path)
    else:
        f = unreal.AnimMontageFactory()
        f.set_editor_property("source_animation", clip)
        f.set_editor_property("target_skeleton", target_mesh.get_editor_property("skeleton"))
        m = tools.create_asset(name, OUT_DIR, unreal.AnimMontage, f)
    length = clip.get_play_length()
    tracks = m.get_editor_property("slot_anim_tracks")
    tr = tracks[0]
    tr.set_editor_property("slot_name", SLOT)
    track = tr.get_editor_property("anim_track")
    seg = unreal.AnimSegment()
    seg.import_text('(AnimReference="%s",StartPos=0.0,AnimStartTime=0.0,AnimEndTime=%f,AnimPlayRate=1.0,LoopingCount=1)'
                    % (clip.get_path_name(), length))
    track.set_editor_property("anim_segments", [seg])
    tr.set_editor_property("anim_track", track)
    tracks[0] = tr
    m.set_editor_property("slot_anim_tracks", tracks)
    for prop, val in (("blend_in", 0.06), ("blend_out", 0.15)):
        b = m.get_editor_property(prop)
        b.set_editor_property("blend_time", val)
        m.set_editor_property(prop, b)
    m.set_preview_skeletal_mesh(target_mesh)
    eal.save_loaded_asset(m)
    log("%s = %s (%.2f s, Montage %.2f s)" % (name, clip.get_name(), length, m.get_play_length()))


def main():
    try:
        chosen = pick_files()
        if "Vor" not in chosen:
            raise RuntimeError("Keine Rolle (*roll*.fbx) in %s" % SRC_DIR)
        src_mesh, anims = import_all(chosen)
        rtg, target_mesh = build_retargeter(src_mesh)
        clips = retarget(rtg, src_mesh, target_mesh, anims)
        for direction, clip in clips.items():
            make_in_place(clip)
            trim(clip, *TRIM[direction])
            make_montage(direction, clip, target_mesh)
        log("Fertig: %s" % sorted(clips))
    except Exception:
        unreal.log_error("[Ewigfels Rolle] FEHLER\n" + traceback.format_exc())


main()
