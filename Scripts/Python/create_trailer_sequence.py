"""
Phase 4 – 60-Sekunden-Trailer der Benchmark-Szene (TODO 38).
Liest Content/Data/World/Trailer_Shots.json und legt pro Shot eine Level Sequence an:
/Game/Cinematics/Trailer/LS_Trailer_<id> mit eigener Cine-Kamera (Ordner Benchmark/Trailer), Kamerafahrt
aus den Keys (lineare Zeit, Kurven automatisch weich) und Camera-Cut-Spur. Vorher die Map mit
create_benchmark_scene.py bauen. Rendern: Movie Render Queue, Shots mit "gold" zuerst, dann
create_benchmark_scene.py regen licht, dann die "regen"-Shots (docs/BENCHMARK_SZENE.md §7).

Ausführen im Output Log (Cmd):  py "<Projekt>/Scripts/Python/create_trailer_sequence.py"
"""
import json
import os

import unreal

SEQ_DIR = "/Game/Cinematics/Trailer"
TAG = "Benchmark"
eal = unreal.EditorAssetLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
DISPLAY = unreal.MovieSceneTimeUnit.DISPLAY_RATE


def log(msg):
    unreal.log("[Nocturna Trailer] " + msg)


def load_shots():
    path = os.path.join(unreal.Paths.project_content_dir(), "Data", "World", "Trailer_Shots.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fresh_sequence(name):
    path = SEQ_DIR + "/" + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return asset_tools.create_asset(name, SEQ_DIR, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())


def spawn_camera(eas, shot):
    label = "TrailerCam_" + shot["id"]
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == label:
            eas.destroy_actor(a)
    k0 = shot["keys"][0]
    cam = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*k0["loc"]),
                                     unreal.Rotator(roll=k0["rot"][2], pitch=k0["rot"][0], yaw=k0["rot"][1]))
    cam.set_editor_property("tags", [unreal.Name(TAG)])
    cam.set_folder_path("Benchmark/Trailer")
    cam.set_actor_label(label)
    cc = cam.get_cine_camera_component()
    cc.set_editor_property("current_focal_length", float(shot["focal"]))
    cc.set_editor_property("current_aperture", float(shot["fstop"]))
    fs = cc.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property("manual_focus_distance", float(shot["focus"]))
    cc.set_editor_property("focus_settings", fs)
    return cam


def binding_id(seq, binding):
    # API-Name wechselt zwischen UE-Versionen (5.1+: get_portable_binding_id)
    try:
        return seq.get_portable_binding_id(seq, binding)
    except Exception:
        return seq.get_binding_id(binding)


def build_shot(eas, shot, fps):
    frames = int(round((shot["end"] - shot["start"]) * fps))
    seq = fresh_sequence("LS_Trailer_" + shot["id"])
    seq.set_display_rate(unreal.FrameRate(fps, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(frames)

    cam = spawn_camera(eas, shot)
    binding = seq.add_possessable(cam)
    track = binding.add_track(unreal.MovieScene3DTransformTrack)
    sec = track.add_section()
    sec.set_range(0, frames)
    ch = sec.get_all_channels()   # 0-2 Ort XYZ, 3-5 Drehung Roll/Pitch/Yaw, 6-8 Größe
    for k in shot["keys"]:
        f = unreal.FrameNumber(int(round(k["t"] * fps)))
        loc, rot = k["loc"], k["rot"]
        for i, v in enumerate((loc[0], loc[1], loc[2], rot[2], rot[0], rot[1])):
            ch[i].add_key(f, float(v), 0.0, DISPLAY)
    for i in (6, 7, 8):
        ch[i].add_key(unreal.FrameNumber(0), 1.0, 0.0, DISPLAY)

    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section()
    cs.set_range(0, frames)
    cs.set_camera_binding_id(binding_id(seq, binding))
    eal.save_loaded_asset(seq)
    log("%s: %d Bilder, Preset %s" % (seq.get_name(), frames, shot["preset"]))


def main():
    data = load_shots()
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(data["map"])
    fps = int(data["fps"])
    for shot in data["shots"]:
        build_shot(eas, shot, fps)
    les.save_current_level()
    log("Fertig: %d Shots in %s" % (len(data["shots"]), SEQ_DIR))


main()
