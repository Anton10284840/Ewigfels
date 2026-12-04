"""
Phase 4 – Benchmark-Szene mit echten Megascans/Fab-Teilen ausstatten (nach create_benchmark_scene.py).
Liest Content/Data/World/Benchmark_Ausstattung.json: Mauern entlang der Fassaden, Arkadenbögen, Torbogen,
Megaplants-Bäume + Setzlinge + Farn am Waldrand, Felsen, Steinpfad, Bänke, Pflaster-Texturen.
Ersetzte Grundform-Teile werden entfernt. Alles Gesetzte: Tag "Benchmark", Ordner Benchmark/Megascans,
wird beim nächsten Lauf ersetzt. Fehlt ein Asset, bleibt die Grundform an der Stelle.

Ausführen im Editor (Output Log, Cmd):  py "<Projekt>/Scripts/Python/dress_benchmark_scene.py"
"""
import json
import math
import os
import random

import unreal

TAG = "Benchmark"
FOLDER = "Megascans"
MAT_DIR = "/Game/Environment/Materials"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("[Nocturna Ausstattung] " + msg)


def warn(msg):
    unreal.log_warning("[Nocturna Ausstattung] " + msg)


def load(path):
    if path and eal.does_asset_exist(path):
        return unreal.load_asset(path)
    warn("Asset fehlt: %s" % path)
    return None


def bounds(mesh):
    """(min, max) als Vektoren in cm, für Static und Skeletal Meshes."""
    try:
        box = mesh.get_bounding_box()
        return box.min, box.max
    except Exception:
        b = mesh.get_bounds()
        o, e = b.origin, b.box_extent
        return o - e, o + e


def place(eas, mesh, x, y, yaw=0.0, scale=1.0, z=None, label="Teil"):
    lo, _ = bounds(mesh)
    zz = -lo.z * scale if z is None else z   # Unterkante auf den Boden
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(x, y, zz), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_editor_property("tags", [unreal.Name(TAG)])
    a.set_folder_path("Benchmark/" + FOLDER)
    a.set_actor_label(label)
    return a


def clear(eas):
    for a in eas.get_all_level_actors():
        if TAG in [str(t) for t in a.tags] and str(a.get_folder_path()).startswith("Benchmark/" + FOLDER):
            eas.destroy_actor(a)


def remove_blockout(eas, prefixes):
    n = 0
    for a in eas.get_all_level_actors():
        if str(a.get_folder_path()).startswith("Benchmark/Grundform") and any(a.get_actor_label().startswith(p) for p in prefixes):
            eas.destroy_actor(a)
            n += 1
    return n


def scatter(rng, cfg, taken):
    """Zufallspunkte mit Mindestabstand, ohne die freie Gasse (Weg)."""
    (x0, x1), (y0, y1) = cfg["area"]["x"], cfg["area"]["y"]
    free = cfg.get("keep_free")
    pts, tries = [], 0
    while len(pts) < cfg["count"] and tries < cfg["count"] * 60:
        tries += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if free and free["x"][0] <= x <= free["x"][1] and free["y"][0] <= y <= free["y"][1]:
            continue
        if any((x - px) ** 2 + (y - py) ** 2 < cfg["min_dist"] ** 2 for px, py in pts + taken):
            continue
        pts.append((x, y))
    return pts


# ---------- Gruppen ----------

def do_walls(eas, cfg):
    meshes = [m for m in (load(p) for p in cfg["meshes"]) if m]
    if not meshes:
        return
    n = 0
    for run in cfg["runs"]:
        (ax, ay), (bx, by) = run["from"], run["to"]
        run_len = math.hypot(bx - ax, by - ay)
        run_yaw = math.degrees(math.atan2(by - ay, bx - ax))
        pos, i = 0.0, 0
        while pos < run_len - 50:
            m = meshes[(i + len(run["name"])) % len(meshes)]
            lo, hi = bounds(m)
            ext = hi - lo
            s = cfg["height_m"] * 100.0 / max(ext.z, 1.0)
            along_x = ext.x >= ext.y
            seg = (ext.x if along_x else ext.y) * s
            mid = pos + seg / 2
            x, y = ax + (bx - ax) * mid / run_len, ay + (by - ay) * mid / run_len
            place(eas, m, x, y, run_yaw if along_x else run_yaw - 90, s, label="Mauer_%s_%02d" % (run["name"], i))
            pos += seg * 0.92   # leicht überlappen, keine Spalten
            i += 1
            n += 1
    log("Mauern: %d Teile" % n)


def do_single(eas, cfg, name, size_key):
    m = load(cfg["mesh"])
    if not m:
        return
    lo, hi = bounds(m)
    ext = hi - lo
    if size_key == "height_m":
        s = cfg["height_m"] * 100.0 / max(ext.z, 1.0)
    else:
        s = cfg["width_m"] * 100.0 / max(ext.x, ext.y, 1.0)
    locs = cfg.get("positions") or [cfg["loc"]]
    for i, (x, y) in enumerate(locs):
        place(eas, m, x, y, cfg["yaw"], s, label="%s_%d" % (name, i))
    removed = remove_blockout(eas, cfg.get("hide_blockout_prefix", []))
    log("%s: %d gesetzt, %d Grundform-Teile entfernt" % (name, len(locs), removed))


def do_scatter(eas, rng, cfg, name, taken):
    meshes = [m for m in (load(p) for p in cfg["meshes"]) if m]
    if not meshes:
        return []
    pts = scatter(rng, cfg, taken)
    for i, (x, y) in enumerate(pts):
        place(eas, rng.choice(meshes), x, y, rng.uniform(0, 360), rng.uniform(*cfg["scale"]), label="%s_%03d" % (name, i))
    if cfg.get("hide_blockout_prefix"):
        remove_blockout(eas, cfg["hide_blockout_prefix"])
    log("%s: %d gesetzt" % (name, len(pts)))
    return pts


def do_courtyard_ferns(eas, rng, cfg):
    meshes = [m for m in (load(p) for p in cfg["meshes"]) if m]
    if not meshes:
        return
    for i in range(cfg.get("courtyard_edges", 0)):
        side = i % 3
        if side == 0:
            x, y = rng.uniform(-3600, 3600), 2780
        elif side == 1:
            x, y = rng.uniform(-3600, 3600), -2780
        else:
            x, y = -3780, rng.uniform(-2600, 2600)
        place(eas, rng.choice(meshes), x, y, rng.uniform(0, 360), rng.uniform(0.6, 0.9), label="Farn_Hof_%02d" % i)


def do_rocks(eas, rng, groups):
    n = 0
    for g in groups:
        m = load(g["mesh"])
        if not m:
            continue
        lo, hi = bounds(m)
        base = 100.0 / max((hi - lo).z, 1.0)   # 1 m hoch
        for x, y in g["locs"]:
            s = base * rng.uniform(*g["height_m"])
            place(eas, m, x, y, rng.uniform(0, 360), s, z=(-lo.z - 0.15 * (hi - lo).z) * s, label="Fels_%02d" % n)
            n += 1
    log("Felsen: %d" % n)


def do_path(eas, cfg):
    m = load(cfg["mesh"])
    if not m:
        return
    lo, hi = bounds(m)
    ext = hi - lo
    along_x = ext.x >= ext.y
    seg = ext.x if along_x else ext.y
    (ax, ay), (bx, by) = cfg["from"], cfg["to"]
    length = math.hypot(bx - ax, by - ay)
    yaw = math.degrees(math.atan2(by - ay, bx - ax))
    i, pos = 0, seg / 2
    while pos < length:
        x, y = ax + (bx - ax) * pos / length, ay + (by - ay) * pos / length
        place(eas, m, x, y, yaw if along_x else yaw - 90, 1.0, z=-5, label="Pfad_%02d" % i)
        pos += seg * 0.95
        i += 1
    log("Steinpfad: %d Stücke" % i)


def do_props(eas, props):
    for i, p in enumerate(props):
        m = load(p["mesh"])
        if m:
            place(eas, m, p["loc"][0], p["loc"][1], p["yaw"], 1.0, label="Requisit_%02d" % i)


def surface_mi(name, folder, tile, tint):
    """Megascans-Texturen (Farbe + Normal) ins weltbezogene Triplanar-Material: keine Streckung auf großen Flächen."""
    parent_path = MAT_DIR + "/M_EwigfelsTriplanar"
    if not eal.does_asset_exist(parent_path) or not eal.does_directory_exist(folder):
        warn("%s: Triplanar-Material oder Ordner fehlt (%s)" % (name, folder))
        return None
    color = normal = None
    for p in eal.list_assets(folder, recursive=True, include_folder=False):
        n = p.split(".")[-1].lower()
        if not n.startswith("t_"):
            continue
        if normal is None and (n.endswith("_n") or "normal" in n):
            normal = p
        elif color is None and (n.endswith("_b") or n.endswith("_b-o") or n.endswith("_d") or "basecolor" in n or "albedo" in n):
            color = p
    if not color:
        warn("%s: keine Farbtextur in %s" % (name, folder))
        return None
    mi_path = MAT_DIR + "/MI_Benchmark_" + name
    if eal.does_asset_exist(mi_path):
        eal.delete_asset(mi_path)
    mi = asset_tools.create_asset("MI_Benchmark_" + name, MAT_DIR, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(parent_path))
    ground = MAT_DIR + "/MI_Ewigfels_Ground"
    if eal.does_asset_exist(ground):   # Rauheit/AO vom ambientCG-Pflaster übernehmen
        g = unreal.load_asset(ground)
        for k in ("Roughness", "AO"):
            t = mel.get_material_instance_texture_parameter_value(g, k)
            if t:
                mel.set_material_instance_texture_parameter_value(mi, k, t)
    mel.set_material_instance_texture_parameter_value(mi, "BaseColor", unreal.load_asset(color))
    if normal:
        mel.set_material_instance_texture_parameter_value(mi, "Normal", unreal.load_asset(normal))
    mel.set_material_instance_scalar_parameter_value(mi, "TileSize", float(tile))
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint, tint, tint, 1.0))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    log("%s: %s + %s" % (name, color.split(".")[-1], (normal or "-").split(".")[-1]))
    return mi


def do_surfaces(eas, surfaces):
    for s in surfaces:
        mi = surface_mi(s["name"], s["folder"], s["tile_cm"], s.get("tint", 1.0))
        if not mi:
            continue
        n = 0
        for a in eas.get_all_level_actors():
            if str(a.get_folder_path()).startswith("Benchmark/Grundform") and any(a.get_actor_label().startswith(p) for p in s["labels"]):
                a.static_mesh_component.set_material(0, mi)
                n += 1
        log("%s auf %d Grundform-Teile" % (s["name"], n))


def main():
    path = os.path.join(unreal.Paths.project_content_dir(), "Data", "World", "Benchmark_Ausstattung.json")
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    rng = random.Random(cfg["seed"])
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level("/Game/Maps/L_Benchmark_Hof")
    clear(eas)
    do_surfaces(eas, cfg["surfaces"])
    do_walls(eas, cfg["walls"])
    do_single(eas, cfg["arcade"], "Arkade", "height_m")
    do_single(eas, cfg["gate"], "Torbogen", "width_m")
    trees = do_scatter(eas, rng, cfg["trees"], "Baum", [])
    saps = do_scatter(eas, rng, cfg["saplings"], "Setzling", trees)
    do_scatter(eas, rng, cfg["ferns"], "Farn", trees + saps)
    do_courtyard_ferns(eas, rng, cfg["ferns"])
    do_rocks(eas, rng, cfg["rocks"])
    do_path(eas, cfg["path"])
    do_props(eas, cfg["props"])
    les.save_current_level()
    log("Fertig.")


main()
