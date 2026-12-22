"""
Phase 4 – Grafik-Benchmark-Szene (einmalig, kann gefahrlos wiederholt werden).
Baut /Game/Maps/L_Benchmark_Hof: Akademie-Innenhof (~80 x 60 m) + Waldtor + Waldrand als Grundform,
dazu das komplette Licht (Sonne, zwei Monde, Himmel, Wolken, Nebel, Post Process, Fenster-, Laternen-
und Runenlicht), MPC_Weather und eine Cine-Kamera für den Key-Shot. Preset aus Content/Data/World/Benchmark_Licht.json.

Grundform = einfache Körper. Liegen die Oberflächen aus create_photoreal.py vor (MI_Ewigfels_Wall/Ground/...),
werden sie benutzt, sonst graues Material. Megascans-Bauteile ersetzen die Grundform danach Stück für Stück
(docs/BENCHMARK_SZENE.md §5). Alles vom Skript Gebaute trägt das Tag "Benchmark" und wird beim nächsten Lauf ersetzt;
von Hand platzierte Actors bleiben unberührt.

Ausführen (Editor offen), im Output Log (Cmd):
    py "<Projekt>/Scripts/Python/create_benchmark_scene.py" gold      (goldene Stunde, Standard)
    py "<Projekt>/Scripts/Python/create_benchmark_scene.py" regen     (Regennacht)
    py "<Projekt>/Scripts/Python/create_benchmark_scene.py" regen licht   (nur Licht umschalten, Grundform bleibt)
"""
import json
import os
import sys

import unreal

MAP_PATH = "/Game/Maps/L_Benchmark_Hof"
MPC_PATH = "/Game/Environment/Materials/MPC_Weather"
MAT_DIR = "/Game/Environment/Materials"
TAG = "Benchmark"

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()


def log(msg):
    unreal.log("[Nocturna Benchmark] " + msg)


def warn(msg):
    unreal.log_warning("[Nocturna Benchmark] " + msg)


def setp(obj, names, value):
    """Setzt die erste passende Eigenschaft (Namen wechseln zwischen UE-Versionen). Fehlt alles: nur Warnung."""
    for n in names if isinstance(names, (list, tuple)) else [names]:
        try:
            obj.set_editor_property(n, value)
            return True
        except Exception:
            continue
    warn("Eigenschaft fehlt: %s.%s" % (obj.get_class().get_name(), names))
    return False


def col(rgb, a=1.0):
    return unreal.LinearColor(rgb[0], rgb[1], rgb[2], a)


def load_presets():
    path = os.path.join(unreal.Paths.project_content_dir(), "Data", "World", "Benchmark_Licht.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------- Level und Aufräumen ----------

def open_map(les):
    if eal.does_asset_exist(MAP_PATH):
        les.load_level(MAP_PATH)
        return True
    if les.new_level(MAP_PATH):
        log("Neue Map: " + MAP_PATH)
        return True
    unreal.log_error("[Nocturna Benchmark] Map konnte nicht angelegt werden")
    return False


def tagged(eas, prefix=""):
    out = []
    for a in eas.get_all_level_actors():
        tags = [str(t) for t in a.tags]
        if TAG in tags and (not prefix or str(a.get_folder_path()).startswith(TAG + "/" + prefix)):
            out.append(a)
    return out


def clear(eas, prefix=""):
    for a in tagged(eas, prefix):
        eas.destroy_actor(a)


def mark(actor, folder, label):
    actor.set_editor_property("tags", [unreal.Name(TAG)])
    actor.set_folder_path(TAG + "/" + folder)
    actor.set_actor_label(label)
    return actor


# ---------- Grundform ----------

def material(name, fallback_rgb):
    for path in (MAT_DIR + "/MI_Ewigfels_" + name, MAT_DIR + "/MI_Benchmark_" + name):
        if eal.does_asset_exist(path):
            return unreal.load_asset(path)
    parent_path = "/Game/VFX/Materials/M_EwigfelsSolid"
    if not eal.does_asset_exist(parent_path):
        return None
    mi = asset_tools.create_asset("MI_Benchmark_" + name, MAT_DIR, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(parent_path))
    mel.set_material_instance_vector_parameter_value(mi, "Color", col(fallback_rgb))
    eal.save_loaded_asset(mi)
    return mi


def block(eas, shape, loc, size_m, folder, label, mat, rot=(0, 0, 0)):
    """size_m = Größe in Metern (Basisformen sind 1 m groß)."""
    mesh = unreal.load_asset("/Engine/BasicShapes/" + shape)
    a = eas.spawn_actor_from_object(mesh, unreal.Vector(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    a.set_actor_scale3d(unreal.Vector(*size_m))
    if mat:
        a.static_mesh_component.set_material(0, mat)
    return mark(a, folder, label)


def build_blockout(eas):
    m_ground = material("Ground", (0.30, 0.27, 0.24))
    m_wall = material("Wall", (0.36, 0.37, 0.39))
    m_pillar = material("Pillar", (0.55, 0.52, 0.47))
    m_rock = material("Rock", (0.25, 0.25, 0.24))
    m_roof = material("Roof", (0.37, 0.55, 0.48))     # Kupfergrün
    m_leaf = material("Laub", (0.24, 0.35, 0.20))     # Moosgrün
    m_bark = material("Rinde", (0.29, 0.23, 0.16))

    # Hof: 80 m (X) x 60 m (Y), Mitte = Ursprung. Tor im Osten (X+), dahinter Waldrand.
    block(eas, "Cube", (0, 0, -10), (80, 60, 0.2), "Grundform/Hof", "Pflaster", m_ground)
    block(eas, "Cube", (9000, 0, -10), (100, 120, 0.2), "Grundform/Wald", "Waldboden", m_rock)
    # Nordflügel mit Arkaden (Y+), Südflügel (Y-), Westflügel mit Turm
    block(eas, "Cube", (0, 3500, 900), (80, 10, 18), "Grundform/Gebaeude", "Nordfluegel", m_wall)
    block(eas, "Cube", (0, -3500, 800), (80, 10, 16), "Grundform/Gebaeude", "Suedfluegel", m_wall)
    block(eas, "Cube", (-4500, 0, 1100), (10, 80, 22), "Grundform/Gebaeude", "Westfluegel", m_wall)
    for i, (y, s) in enumerate(((3500, 10), (-3500, 10))):
        block(eas, "Cube", (0, y, 1900), (82, s + 1, 1), "Grundform/Gebaeude", "Dachkante_%d" % i, m_roof)
    # Ostwand mit Torlücke (12 m breit) und Torbogen
    block(eas, "Cube", (4200, 1950, 600), (4, 21, 12), "Grundform/Gebaeude", "Ostwand_N", m_wall)
    block(eas, "Cube", (4200, -1950, 600), (4, 21, 12), "Grundform/Gebaeude", "Ostwand_S", m_wall)
    block(eas, "Cube", (4200, 0, 1100), (4, 12, 2), "Grundform/Gebaeude", "Torbogen", m_pillar)
    for y in (800, -800):
        block(eas, "Cylinder", (4200, y, 750), (5, 5, 15), "Grundform/Gebaeude", "Torturm_%d" % y, m_wall)
        block(eas, "Cone", (4200, y, 1700), (6, 6, 4), "Grundform/Gebaeude", "Tordach_%d" % y, m_roof)
    # Glockenturm (Nordwest)
    block(eas, "Cylinder", (-3600, 2600, 2000), (10, 10, 40), "Grundform/Turm", "Glockenturm", m_wall)
    block(eas, "Cone", (-3600, 2600, 4600), (12, 12, 12), "Grundform/Turm", "Turmdach", m_roof)
    # Arkaden-Säulen vor dem Nordflügel
    for i in range(9):
        x = -3200 + i * 800
        block(eas, "Cylinder", (x, 2700, 300), (0.8, 0.8, 6), "Grundform/Arkaden", "Saeule_%d" % i, m_pillar)
    block(eas, "Cube", (0, 2700, 650), (68, 1.2, 1), "Grundform/Arkaden", "Arkadenbalken", m_pillar)
    # Runenbrunnen
    block(eas, "Cylinder", (0, 0, 30), (7, 7, 0.6), "Grundform/Brunnen", "Brunnenbecken", m_pillar)
    block(eas, "Cylinder", (0, 0, 120), (0.7, 0.7, 2.4), "Grundform/Brunnen", "Brunnensaeule", m_pillar)
    # Waldrand: Platzhalter-Bäume (Stamm + Krone), werden durch Megaplants ersetzt
    for row in range(5):
        for i in range(9):
            x = 5600 + row * 900 + (i % 3) * 120
            y = -4000 + i * 1000 + (row % 2) * 450
            h = 14 + (i * 7 + row * 3) % 8
            block(eas, "Cylinder", (x, y, h * 50), (0.6, 0.6, h), "Grundform/Wald", "Stamm_%d_%d" % (row, i), m_bark)
            block(eas, "Sphere", (x, y, h * 100), (7, 7, 6), "Grundform/Wald", "Krone_%d_%d" % (row, i), m_leaf)
    if not tagged(eas, "Grundform/Start"):
        ps = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-2500, -1500, 120))
        mark(ps, "Grundform/Start", "Start")
    log("Grundform gebaut")


# ---------- Licht ----------

# Orte passend zu Benchmark_Hof.json: warmer Schein vor den Maßwerkfenstern, Hängelampen im Kreuzgang, Laternen am Platz
WINDOWS = [(x, 2860, 1080) for x in (-2250, -750, 750, 2250, 3750)] + [(x, -2860, 1080) for x in (-2750, -750, 1250, 2750)] + \
          [(-3860, y, 1080) for y in (-1750, -250, 1250)] + [(3850, 0, 1000)]
LANTERNS = [(x, y, 352) for y in (2770, -2770) for x in range(-2750, 4000, 2000)] + [(-3770, y, 352) for y in (-1250, 750)] + \
           [(x, y, 305) for x in (760, -760) for y in (760, -760)] + [(x, y, 305) for x in (2000, -2000) for y in (330, -330)] + \
           [(3350, y, 305) for y in (520, -520)] + [(4400, 0, 420)]


RUNE = (0, 0, 515)


def directional(eas, p, label, index):
    a = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 3000),
                                   unreal.Rotator(roll=0, pitch=p["pitch"], yaw=p["yaw"]))
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_intensity(p["lux"])
    if "kelvin" in p:
        setp(c, "use_temperature", True)
        setp(c, "temperature", float(p["kelvin"]))
    if "color" in p:
        c.set_light_color(col(p["color"]))
    setp(c, "atmosphere_sun_light", True)
    setp(c, "atmosphere_sun_light_index", index)
    setp(c, "light_source_angle", p["source_angle"])
    setp(c, "volumetric_scattering_intensity", p["volumetric"])
    setp(c, "cast_shadows", p["shadows"])
    if "contact_shadow" in p:
        setp(c, "contact_shadow_length", p["contact_shadow"])
    setp(c, "mobility", unreal.ComponentMobility.MOVABLE)
    return mark(a, "Licht", label)


def point(eas, loc, lumen, label, kelvin=None, rgb=None, radius=1000, shadows=True):
    a = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc))
    c = a.get_component_by_class(unreal.PointLightComponent)
    setp(c, "intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(lumen)
    if kelvin:
        setp(c, "use_temperature", True)
        setp(c, "temperature", float(kelvin))
    if rgb:
        c.set_light_color(col(rgb))
    setp(c, "attenuation_radius", float(radius))
    setp(c, "source_radius", 12.0)
    setp(c, "cast_shadows", shadows)
    setp(c, "mobility", unreal.ComponentMobility.MOVABLE)
    return mark(a, "Licht/Punkte", label)


def post_volume(eas, p):
    a = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    a.set_editor_property("unbound", True)
    s = a.get_editor_property("settings")

    def ov(name, value):
        try:
            s.set_editor_property("override_" + name, True)
            s.set_editor_property(name, value)
        except Exception:
            warn("Post-Process-Wert fehlt: " + name)

    ov("bloom_intensity", p["bloom"])
    ov("vignette_intensity", p["vignette"])
    ov("film_grain_intensity", p["grain"])
    ov("scene_fringe_intensity", p["chromatic"])
    ov("motion_blur_amount", p["motion_blur"])
    ov("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM)
    ov("auto_exposure_min_brightness", p["exp_min"])
    ov("auto_exposure_max_brightness", p["exp_max"])
    ov("auto_exposure_bias", p["exp_bias"])
    ov("auto_exposure_speed_up", p["exp_up"])
    ov("auto_exposure_speed_down", p["exp_down"])
    ov("white_temp", float(p["white_temp"]))
    ov("color_contrast", unreal.Vector4(p["contrast"], p["contrast"], p["contrast"], 1.0))
    ov("color_saturation", unreal.Vector4(p["saturation"], p["saturation"], p["saturation"], 1.0))
    ov("lumen_final_gather_quality", 2.0)
    ov("lumen_reflection_quality", 2.0)
    a.set_editor_property("settings", s)
    return mark(a, "Licht", "PostProcess")


def build_light(eas, pr):
    clear(eas, "Licht")
    if pr["sun"]["enabled"]:
        directional(eas, pr["sun"], "Sonne", 0)
    if pr["moon_ilse"]["enabled"]:
        directional(eas, pr["moon_ilse"], "Mond_Ilse", 0)
    if pr["moon_morn"]["enabled"]:
        directional(eas, pr["moon_morn"], "Mond_Morn", 1)

    mark(eas.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)), "Licht", "Atmosphaere")
    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 500))
    sc = sky.get_component_by_class(unreal.SkyLightComponent)
    setp(sc, "real_time_capture", True)
    setp(sc, "mobility", unreal.ComponentMobility.MOVABLE)
    setp(sc, "intensity", pr["sky_light"]["intensity"])
    setp(sc, "lower_hemisphere_color", col(pr["sky_light"]["lower_hemisphere"]))
    mark(sky, "Licht", "Himmelslicht")

    f = pr["fog"]
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    setp(fc, "fog_density", f["density"])
    setp(fc, "fog_height_falloff", f["falloff"])
    setp(fc, ["fog_inscattering_luminance", "fog_inscattering_color"], col(f["inscatter"]))
    setp(fc, "start_distance", float(f["start"]))
    setp(fc, ["enable_volumetric_fog", "volumetric_fog"], f["volumetric"])
    setp(fc, "volumetric_fog_scattering_distribution", f["scattering"])
    setp(fc, "volumetric_fog_albedo", unreal.Color(r=int(f["albedo"][0] * 255), g=int(f["albedo"][1] * 255), b=int(f["albedo"][2] * 255), a=255))
    setp(fc, "volumetric_fog_extinction_scale", f["extinction"])
    mark(fog, "Licht", "Hoehennebel")

    if pr["clouds"]["enabled"]:
        mark(eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)), "Licht", "Wolken")

    post_volume(eas, pr["post"])

    w, ln, r = pr["windows"], pr["lanterns"], pr["rune"]
    for i, loc in enumerate(WINDOWS):
        point(eas, loc, w["lumen"], "Fenster_%02d" % i, kelvin=w["kelvin"], radius=w["radius"], shadows=(i % 3 == 0))
    if ln["lumen"] > 0:
        for i, loc in enumerate(LANTERNS):
            point(eas, loc, ln["lumen"], "Laterne_%02d" % i, kelvin=ln["kelvin"], radius=ln["radius"])
    point(eas, RUNE, r["lumen"], "Rune_Brunnen", rgb=r["color"], radius=r["radius"])
    log("Licht gesetzt: " + pr["name"])


# ---------- Wetter-MPC, Regen, Kamera ----------

def apply_weather(values):
    if not eal.does_asset_exist(MPC_PATH):
        asset_tools.create_asset("MPC_Weather", MAT_DIR, unreal.MaterialParameterCollection,
                                 unreal.MaterialParameterCollectionFactoryNew())
        log("MPC_Weather angelegt (ART_BIBLE §4.2)")
    mpc = unreal.load_asset(MPC_PATH)
    params = list(mpc.get_editor_property("scalar_parameters"))
    known = {str(p.get_editor_property("parameter_name")): p for p in params}
    for name, value in values.items():
        p = known.get(name)
        if p is None:
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", name)
            params.append(p)
        p.set_editor_property("default_value", float(value))
    mpc.set_editor_property("scalar_parameters", params)
    eal.save_loaded_asset(mpc)


def find_rain_system():
    """Sucht ein Regen-Niagara-System im Projekt (z. B. aus Fab). Kein Fund = Regen folgt in Schritt 6."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    flt = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Niagara", "NiagaraSystem")],
                          package_paths=["/Game"], recursive_paths=True)
    for d in reg.get_assets(flt):
        parts = str(d.asset_name).lower().split("_")  # ganze Namensteile, sonst trifft "funkenregen"
        if "rain" in parts or "regen" in parts:
            return d.get_asset()
    return None


def build_rain(eas, on):
    clear(eas, "Regen")
    if not on:
        return
    zelle = "/Game/Environment/Academy/SM_Akad_Regen"
    if eal.does_asset_exist(zelle):   # 8 x 8 x 10 m, nur unter freiem Himmel (Kreuzgang bleibt trocken)
        mesh = unreal.load_asset(zelle)
        for x in list(range(-3100, 3900, 800)) + list(range(5300, 9000, 800)):
            for y in range(-2000, 2001, 800):
                a = eas.spawn_actor_from_object(mesh, unreal.Vector(x, y, 0), unreal.Rotator(roll=0, pitch=4, yaw=(x // 100 + y // 100) % 4 * 90))
                a.static_mesh_component.set_editor_property("cast_shadow", False)
                a.set_actor_enable_collision(False)
                mark(a, "Regen", "Regen_%d_%d" % (x, y))
        log("Regen: Zellen")
        return
    ns = find_rain_system()
    if ns is None:
        warn("Kein Regen-System gefunden (Name mit 'Rain'/'Regen'). Szene ist nass, aber ohne Tropfen.")
        return
    for x in (-2000, 2000, 7000):
        for y in (-2000, 2000):
            a = eas.spawn_actor_from_object(ns, unreal.Vector(x, y, 2500))
            mark(a, "Regen", "Regen_%d_%d" % (x, y))
    log("Regen: " + ns.get_name())


def build_camera(eas, cam):
    clear(eas, "Kamera")
    a = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*cam["loc"]),
                                   unreal.Rotator(roll=cam["rot"][2], pitch=cam["rot"][0], yaw=cam["rot"][1]))
    cc = a.get_cine_camera_component()
    setp(cc, "current_focal_length", cam["focal"])
    setp(cc, "current_aperture", cam["fstop"])
    fs = cc.get_editor_property("focus_settings")
    setp(fs, "focus_method", unreal.CameraFocusMethod.MANUAL)
    setp(fs, "manual_focus_distance", 4000.0)
    cc.set_editor_property("focus_settings", fs)
    mark(a, "Kamera", "KeyShot")


def main():
    args = [a.lower() for a in sys.argv[1:]]
    key = "regen" if "regen" in args else "gold"
    only_light = "licht" in args
    presets = load_presets()
    pr = presets[key]

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not open_map(les):
        return
    fertig = eal.does_asset_exist("/Game/Environment/Academy/SM_Akad_Fluegel_A")   # Baukasten da: build_akademie.py baut den Hof
    if not fertig and (not only_light or not tagged(eas, "Grundform")):
        clear(eas, "Grundform")
        build_blockout(eas)
    build_light(eas, pr)
    apply_weather(pr["weather"])
    build_rain(eas, pr["rain"])
    build_camera(eas, pr["camera"])
    les.save_current_level()
    log("Fertig: %s. Kamera 'KeyShot' im Outliner > Rechtsklick > Pilot." % pr["name"])


if __name__ == "__main__":   # build_kesselbrunn.py nutzt nur Licht und Kamera
    main()
