"""
Rauch und Feuer für die Zauber: simuliert (Mantaflow) und als 8x8-Bildfolge gerendert.
  blender -b --factory-startup -P Scripts/Blender/zauber_sim.py -- <Zielordner> <explosion|flamme|rauch|welle> [Auflösung]
Ergebnis T_Fx_<name>.png: R = Rauch im Seitenlicht, G = Glut (Farbe macht erst der Shader), B = Rauch im Gegenlicht, A = Dichte.
"""
import math
import os
import random
import shutil
import sys

import bpy
import numpy as np
from mathutils import Vector

ziel, name = sys.argv[sys.argv.index("--") + 1:][:2]
rest = sys.argv[sys.argv.index("--") + 3:]
RES = int(rest[0]) if rest else 112
KACHEL, N = 256, 8
# Bilder: erstes Simulationsbild, Abstand; Quelle: Radius, Höhe, letztes Bild; Domäne: Breite, Höhe
ART = {
    "explosion": dict(start=3, schritt=1, quelle=(0.34, 0.0, 10), dom=(4.2, 4.2), brenn=0.55, wirbel=0.55, auftrieb=0.6, stoss=5.5, dichte=13, glut=34, loest=17),
    "flamme": dict(start=40, schritt=1, quelle=(0.26, -1.25, 999), dom=(3.0, 3.4), brenn=0.75, wirbel=0.6, auftrieb=1.6, stoss=1.6, dichte=4, glut=26, loest=9),
    "rauch": dict(start=4, schritt=1, quelle=(0.36, -0.5, 9), dom=(3.0, 3.0), brenn=0, wirbel=0.5, auftrieb=0.5, stoss=1.6, dichte=20, glut=0, loest=60),
    "welle": dict(start=2, schritt=1, quelle=(0.42, -0.45, 12), dom=(4.4, 1.5), brenn=0, wirbel=0.6, auftrieb=0.1, stoss=8.0, dichte=11, glut=0, loest=40),
}[name]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
ende = ART["start"] + (N * N + (16 if name == "flamme" else 0)) * ART["schritt"]
sc.frame_start, sc.frame_end = 1, ende
b, h = ART["dom"]

zufall = random.Random(7)


def quelle(r, ort, bis, stoss, ziel_ort=None, lauf=9):
    """Rauch-/Brennstoffquelle; mit ziel_ort schießt sie abbremsend dorthin (Gas ist nicht dehnbar, erst fliegende Brocken reißen es auseinander)."""
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=3, location=ort)
    q = bpy.context.object
    tex = bpy.data.textures.new("Beulen", "CLOUDS")
    tex.noise_scale = r * 0.7
    m = q.modifiers.new("Beulen", "DISPLACE")
    m.texture, m.strength = tex, r * 0.9
    if ziel_ort is not None:
        for f in range(1, lauf + 1):
            x = 1 - (1 - (f - 1) / (lauf - 1)) ** 2.4
            q.location = Vector(ort).lerp(Vector(ziel_ort), x)
            q.keyframe_insert("location", frame=f)
            q.scale = [1 - 0.75 * (f - 1) / (lauf - 1)] * 3
            q.keyframe_insert("scale", frame=f)
    q.modifiers.new("Fluid", "FLUID").fluid_type = "FLOW"
    fl = q.modifiers["Fluid"].flow_settings
    fl.flow_type = "BOTH" if ART["brenn"] else "SMOKE"
    fl.flow_behavior = "INFLOW"
    fl.fuel_amount, fl.density, fl.temperature, fl.subframes = 1.5, 1.0, 1.5, 3
    fl.use_initial_velocity, fl.velocity_normal, fl.velocity_factor = True, stoss, 0.7
    fl.use_inflow = True
    fl.keyframe_insert("use_inflow", frame=1)
    if bis < 900:
        fl.use_inflow = False
        fl.keyframe_insert("use_inflow", frame=bis)


r0, z0, bis = ART["quelle"]
if name in ("explosion", "welle"):
    n = 26 if name == "explosion" else 30
    for i in range(n):
        if name == "explosion":                       # gleichmäßig auf der Kugel, Weite gestreut
            z = 1 - 2 * (i + 0.5) / n
            w = i * 2.39996
            e = Vector((math.sqrt(1 - z * z) * math.cos(w), math.sqrt(1 - z * z) * math.sin(w), z)) * zufall.uniform(0.55, 1.22)
        else:
            w = i / n * math.tau
            e = Vector((math.cos(w), math.sin(w), zufall.uniform(0.0, 0.10))) * zufall.uniform(1.45, 1.9)
        quelle(zufall.uniform(0.11, 0.2), (e.x * 0.06, e.y * 0.06, z0 + e.z * 0.06), bis, 0.5, (e.x, e.y, z0 + e.z), bis)
    if name == "explosion":
        quelle(0.36, (0, 0, 0), 4, 2)
else:
    quelle(r0, (0, 0, z0), bis, ART["stoss"])

bpy.ops.mesh.primitive_cube_add(size=1)
dom = bpy.context.object
dom.scale = (b, b, h)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
dom.modifiers.new("Fluid", "FLUID").fluid_type = "DOMAIN"
d = dom.modifiers["Fluid"].domain_settings
cache = os.path.join(ziel, "cache_" + name)
shutil.rmtree(cache, ignore_errors=True)
d.domain_type, d.cache_directory, d.cache_type = "GAS", cache, "ALL"
d.cache_frame_start, d.cache_frame_end = 1, ende
d.resolution_max = RES
d.use_noise, d.noise_scale, d.noise_strength = True, 2, 1.6
d.vorticity, d.alpha, d.beta = ART["wirbel"], 0.4, ART["auftrieb"]
d.burning_rate, d.flame_vorticity, d.flame_smoke = max(ART["brenn"], 0.1), 0.6, 1.3
d.use_dissolve_smoke, d.dissolve_speed = True, ART["loest"]
d.time_scale = 1.6 if name in ("explosion", "welle") else 1.0
for seite in ("front", "back", "left", "right", "top", "bottom"):
    setattr(d, "use_collision_border_" + seite, name == "welle" and seite == "bottom")
with bpy.context.temp_override(active_object=dom, object=dom, selected_objects=[dom]):
    print("SIM", bpy.ops.fluid.bake_all(), flush=True)

mat = bpy.data.materials.new("Rauch")
mat.use_nodes = True
t = mat.node_tree
t.nodes.clear()
aus, vol = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeVolumePrincipled")
t.links.new(vol.outputs[0], aus.inputs["Volume"])
vol.inputs["Color"].default_value = (0.86, 0.86, 0.86, 1)
vol.inputs["Density"].default_value = ART["dichte"]
vol.inputs["Anisotropy"].default_value = 0.25
glut, mal = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeMath")
glut.attribute_name, mal.operation = "flame", "MULTIPLY"
t.links.new(glut.outputs["Fac"], mal.inputs[0])
t.links.new(mal.outputs[0], vol.inputs["Emission Strength"])
dom.data.materials.append(mat)

kd = bpy.data.cameras.new("K")
k = bpy.data.objects.new("K", kd)
sc.collection.objects.link(k)
sc.camera = k
kd.type, kd.ortho_scale = "ORTHO", max(b, h) * 0.98
k.location, k.rotation_euler = (0, -12, 0), (math.pi / 2, 0, 0)
sonnen = {}
for n, rot in (("seite", (math.radians(50), 0, math.radians(-50))), ("gegen", (math.radians(-65), 0, math.radians(35)))):
    ld = bpy.data.lights.new(n, "SUN")
    ld.energy, ld.angle = 7, 0.1
    sonnen[n] = bpy.data.objects.new(n, ld)
    sonnen[n].rotation_euler = rot
    sc.collection.objects.link(sonnen[n])
w = sc.world or bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[1].default_value = 0.0

sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.volume_bounces, sc.cycles.use_denoising = 20, 2, True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for g in pr.devices:
        g.use = g.type == "OPTIX"
    sc.cycles.device = "GPU"
except Exception as e:
    print("CPU statt Grafikkarte:", e)
sc.render.resolution_x = sc.render.resolution_y = KACHEL
sc.render.film_transparent = True
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"


def bild(frame, licht):
    for n, o in sonnen.items():
        o.hide_render = n != licht
    mal.inputs[1].default_value = ART["glut"] if licht == "glut" else 0.0
    sc.frame_set(frame)
    sc.render.filepath = os.path.join(ziel, "_%s.exr" % name)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath, check_existing=False)
    a = np.empty(KACHEL * KACHEL * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(KACHEL, KACHEL, 4)


def kachel(i):
    f = ART["start"] + i * ART["schritt"]
    s, g = bild(f, "seite"), bild(f, "gegen")
    e = bild(f, "glut")[..., :3].max(-1) if ART["glut"] else np.zeros(s.shape[:2], np.float32)
    # weich zum Rand, damit keine Kachelkante sichtbar wird
    r = np.abs(np.linspace(-1, 1, KACHEL))
    rand = np.clip((1 - r) * 9, 0, 1)
    rand = rand[:, None] * rand[None]
    return np.stack([s[..., :3].mean(-1), e, g[..., :3].mean(-1), s[..., 3]], -1) * rand[..., None]


ks = [kachel(i) for i in range(N * N + (16 if name == "flamme" else 0))]
if name == "flamme":                                    # Schleife: die letzten 16 Bilder in den Anfang blenden
    for i in range(16):
        x = i / 16
        ks[i] = ks[i] * x + ks[N * N + i] * (1 - x)
ks = np.stack(ks[:N * N])
a = ks[..., 3:4]
f = np.where(a > 1e-3, ks / np.maximum(a, 1e-3), 0)      # Licht ohne Dichte, der Shader mischt selbst
for c, p in ((0, 99.0), (2, 99.0)):
    ks[..., c] = np.clip(f[..., c] / max(np.percentile(f[..., c][a[..., 0] > 0.2], p) if (a > 0.2).any() else 1, 1e-3), 0, 1)
ks[..., 1] = np.clip(ks[..., 1] / max(np.percentile(ks[..., 1][ks[..., 1] > 0.01], 99.2) if (ks[..., 1] > 0.01).any() else 1, 1e-3), 0, 1) ** 0.6
if name != "flamme":                                    # am Ende ganz verschwinden
    ks[..., 3] *= np.clip((N * N - 1 - np.arange(N * N)) / 26, 0, 1)[:, None, None]
ks = np.clip(ks, 0, 1)
blatt = np.zeros((KACHEL * N, KACHEL * N, 4), np.float32)
for i in range(N * N):
    y, x = N - 1 - i // N, i % N                         # Blender: Zeile 0 unten
    blatt[y * KACHEL:(y + 1) * KACHEL, x * KACHEL:(x + 1) * KACHEL] = ks[i]
im = bpy.data.images.new("B", KACHEL * N, KACHEL * N, alpha=True, is_data=True)
im.alpha_mode = "CHANNEL_PACKED"
im.pixels.foreach_set(blatt.ravel())
im.filepath_raw, im.file_format = os.path.join(ziel, "T_Fx_%s.png" % name), "PNG"
im.save()
os.remove(os.path.join(ziel, "_%s.exr" % name))
shutil.rmtree(cache, ignore_errors=True)
print("BLATT", name, "Dichte", ks[..., 3].mean((1, 2))[::9].round(2).tolist(), "Glut", ks[..., 1].mean((1, 2))[::9].round(2).tolist(), flush=True)
