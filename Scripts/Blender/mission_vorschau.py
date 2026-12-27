"""
Vorschau einer Missions-Welt ohne Unreal: setzt die FBX-Teile nach Content/Data/World/Missionen/<ID>.json zusammen und rendert mit Cycles.
Materialien und Licht sind nur Näherungen, Figuren sind Platzhalter. Zum Prüfen von Aufbau, Maßstab und Wegen.

  python Scripts/Blender/mission_vorschau.py -- <Mission> <Etappe> <Zielbild> <FBX-Ordner,FBX-Ordner> <x,y,z,yaw,pitch[,fov]> [Turm] [Breite] [Samples]
  Die Kamera steht in Unreal-Koordinaten relativ zum spawn der Etappe (x nach vorn). z zählt ab Boden.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
MISSION, ETAPPE, BILD, ORDNER = A[0], A[1], A[2], A[3].split(",")
KAMERA = [float(q) for q in A[4].split(",")]
TURM = A[5] if len(A) > 5 else "Sturmkamm"
BREIT, SAMPLES = int(A[6]) if len(A) > 6 else 960, int(A[7]) if len(A) > 7 else 40
WURZEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
W = json.load(open(os.path.join(WURZEL, "Content/Data/World/Missionen", MISSION + ".json"), encoding="utf-8"))

# Farbe, Rauheit, Metall
STOFF = {
    "Mauer": ((0.30, 0.27, 0.225), 0.9, 0), "Werkstein": ((0.46, 0.41, 0.33), 0.8, 0), "Fuge": ((0.13, 0.115, 0.1), 0.95, 0), "Fliese": ((0.33, 0.29, 0.235), 0.45, 0), "FlieseDunkel": ((0.07, 0.075, 0.095), 0.35, 0),
    "Himmelputz": ((0.02, 0.035, 0.10), 0.9, 0), "Blattgold": ((0.9, 0.62, 0.22), 0.3, 1), "Kreide": ((0.8, 0.85, 0.85), 0.9, 0), "Tinte": ((0.02, 0.02, 0.05), 0.5, 0), "Bronze": ((0.42, 0.25, 0.1), 0.35, 1), "Kupfer": ((0.72, 0.32, 0.17), 0.28, 1),
    "Gebaeck": ((0.55, 0.29, 0.1), 0.7, 0), "Rosine": ((0.05, 0.02, 0.03), 0.6, 0), "Apfel": ((0.45, 0.04, 0.02), 0.3, 0), "Birne": ((0.45, 0.42, 0.08), 0.4, 0), "Pflaume": ((0.12, 0.03, 0.14), 0.4, 0), "Putzweiss": ((0.8, 0.78, 0.72), 0.8, 0),
    "Goldborte": ((0.72, 0.47, 0.14), 0.5, 0.6), "StoffAschenhain": ((0.50, 0.10, 0.03), 0.95, 0), "StoffSilberquell": ((0.035, 0.08, 0.30), 0.95, 0), "StoffSturmkamm": ((0.22, 0.235, 0.27), 0.95, 0), "StoffMoosgrund": ((0.07, 0.16, 0.045), 0.95, 0),
    "StoffUniform": ((0.04, 0.045, 0.07), 0.95, 0), "Leinensack": ((0.42, 0.32, 0.2), 0.95, 0), "Holz": ((0.20, 0.105, 0.05), 0.5, 0), "Dielen": ((0.22, 0.125, 0.065), 0.55, 0), "Balken": ((0.085, 0.05, 0.03), 0.75, 0), "Eisen": ((0.06, 0.06, 0.065), 0.45, 0.8),
    "Messing": ((0.78, 0.5, 0.2), 0.32, 1), "Putz": ((0.6, 0.54, 0.45), 0.95, 0), "Dunkel": ((0.008, 0.007, 0.006), 1, 0), "Schiefer": ((0.05, 0.055, 0.06), 0.7, 0), "Keramik": ((0.72, 0.7, 0.64), 0.25, 0), "Papier": ((0.65, 0.56, 0.38), 0.9, 0), "Wachs": ((0.8, 0.7, 0.5), 0.5, 0),
    "LederRot": ((0.25, 0.03, 0.025), 0.5, 0), "LederBlau": ((0.03, 0.06, 0.16), 0.5, 0), "LederGruen": ((0.03, 0.10, 0.05), 0.5, 0), "LederBraun": ((0.17, 0.08, 0.035), 0.5, 0), "Leinen": ((0.72, 0.66, 0.55), 0.95, 0), "Seil": ((0.4, 0.3, 0.17), 0.95, 0),
    "Vorhang": ((0.3, 0.05, 0.05), 0.95, 0), "Teppich": ((0.3, 0.08, 0.06), 0.95, 0), "DingHolz": ((0.17, 0.09, 0.042), 0.72, 0), "DingEisen": ((0.2, 0.2, 0.2), 0.45, 0.8), "DingGold": ((0.75, 0.48, 0.19), 0.3, 1), "DingStoff": ((0.45, 0.33, 0.19), 0.95, 0),
    "FlickenA": ((0.4, 0.2, 0.12), 0.95, 0), "FlickenB": ((0.12, 0.25, 0.2), 0.95, 0), "Wolldecke": ((0.08, 0.14, 0.24), 0.95, 0), "Spiegel": ((0.9, 0.9, 0.9), 0.03, 1), "Rinde": ((0.15, 0.11, 0.08), 0.9, 0),
}
LEUCHT = {"Rune": ((0.35, 0.8, 1.0), 4), "Fensterlicht": ((0.5, 0.65, 1.0), 2), "Flamme": ((1, 0.55, 0.18), 30), "Glut": ((1, 0.25, 0.04), 7), "Kristall": ((1.0, 0.86, 0.6), 1.6), "Runenlicht": ((0.45, 0.85, 1.0), 5), "BuntGold": ((1, 0.62, 0.15), 1.5), "BuntBlau": ((0.04, 0.12, 0.75), 1.1), "BuntRot": ((0.8, 0.05, 0.03), 1.1),
          "BuntGruen": ((0.05, 0.45, 0.12), 0.9), "BuntTuerkis": ((0.05, 0.5, 0.6), 1.1), "Laternenglas": ((1, 0.52, 0.17), 6)}


def material(name):
    n = name.split(".")[0]
    m = bpy.data.materials.get("V_" + n)
    if m:
        return m
    m = bpy.data.materials.new("V_" + n)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    if n in LEUCHT:
        f, k = LEUCHT[n]
        b.inputs["Base Color"].default_value = (*[q * 0.3 for q in f], 1)
        b.inputs["Emission Color"].default_value = (*f, 1)
        b.inputs["Emission Strength"].default_value = k
        b.inputs["Roughness"].default_value = 0.15
        return m
    farbe, rau, metall = STOFF.get(n, ((0.6, 0.0, 0.6), 0.8, 0))
    if n not in STOFF:
        print("OHNE STOFF:", n)
    geo, no, vc, sep = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeVertexColor"), N.new("ShaderNodeSeparateColor")
    vc.layer_name = "Col"
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 5, 8
    L.new(geo.outputs["Position"], no.inputs["Vector"])
    L.new(vc.outputs[0], sep.inputs[0])
    r = N.new("ShaderNodeMath")
    r.operation = "MULTIPLY_ADD"
    r.inputs[1].default_value, r.inputs[2].default_value = 0.7, 0.35
    L.new(no.outputs[0], r.inputs[0])
    h = N.new("ShaderNodeMath")
    h.operation = "MULTIPLY_ADD"
    h.inputs[1].default_value = 0.55
    L.new(sep.outputs[0], h.inputs[0])
    L.new(r.outputs[0], h.inputs[2])
    f = N.new("ShaderNodeVectorMath")
    f.operation = "SCALE"
    f.inputs[0].default_value = farbe
    L.new(h.outputs[0], f.inputs["Scale"])
    L.new(f.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rau, metall
    u = N.new("ShaderNodeBump")
    u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = 0.25, 0.01
    L.new(no.outputs[0], u.inputs["Height"])
    L.new(u.outputs[0], b.inputs["Normal"])
    return m


netze = {}


def netz(pfad):
    name = pfad.split(".")[-1]
    if name not in netze:
        datei = next((os.path.join(o, name + ".fbx") for o in ORDNER if os.path.exists(os.path.join(o, name + ".fbx"))), None)
        if not datei:
            print("FEHLT:", name)
            netze[name] = None
            return None
        vorher = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=datei)
        ob = next(o for o in bpy.data.objects if o not in vorher and o.type == "MESH")
        me = ob.data
        me.transform(ob.matrix_world)
        for i, m in enumerate(me.materials):
            me.materials[i] = material(m.name)
        for o in set(bpy.data.objects) - vorher:
            bpy.data.objects.remove(o)
        netze[name] = me
    return netze[name]


ort = lambda v: Vector((v[0] / 100, -v[1] / 100, v[2] / 100))
da = lambda e: (not e.get("stages") or ETAPPE in e["stages"]) and e.get("if", "flag:Tower_" + TURM) == "flag:Tower_" + TURM


def setze(pfad, loc, yaw=0, scale=(1, 1, 1)):
    me = netz(pfad)
    if me:
        ob = bpy.data.objects.new("T", me)
        ob.matrix_world = Matrix.Translation(ort(loc)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z") @ Matrix.Diagonal((*scale, 1))
        bpy.context.scene.collection.objects.link(ob)


def farbe(hexa):
    return [((int(hexa[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)]


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
for e in (e for e in W["scenery"] if da(e) and e.get("mesh")):
    loc = list(e["loc"])
    if e.get("circle"):
        a = e.get("phase", 0) * 2 * math.pi
        loc[0] += e["circle"][0] * math.cos(a)
        loc[1] += e["circle"][1] * math.sin(a)
    setze(e["mesh"], loc, (e.get("rot") or [0, 0, 0])[1], e.get("scale", (1, 1, 1)))
for p in filter(da, W["props"]):
    orte = p["spots"] + p.get("wrong", [])
    if p.get("plates"):
        for v, m in zip(orte, p["plates"]):
            setze(m, v, p.get("yaw", 0))
    elif p.get("mesh"):
        setze(p["mesh"], orte[0], p.get("yaw", 0))
for n in list(filter(da, W["npcs"])) + [{"loc": e["loc"], "gegner": 1} for e in filter(da, W["enemies"])]:
    if n.get("mesh"):
        setze(n["mesh"], n["loc"], n["yaw"] - 90)
        continue
    if n.get("gegner"):
        setze("/x/SM_Kampf_Puppe.SM_Kampf_Puppe", n["loc"], 90)
        continue
    h, teile = n.get("height", 1) * 1.8, {t["slot"]: t.get("color", "555555") for t in n["look"]["outfit"]}
    for z0, z1, r, f in ((0, 0.8, 0.2, teile.get("umhang", "333333")), (0.5, 0.84, 0.22, teile.get("oberkoerper", "555555")), (0.86, 1.0, 0.11, n["look"]["skin_color"])):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=16, location=ort(n["loc"]) + Vector((0, 0, h * (z0 + z1) / 2)))
        k = bpy.context.object
        k.scale = (r, r, h * (z1 - z0) / 2)
        m = bpy.data.materials.new("F")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*farbe(f), 1)
        k.data.materials.append(m)
for l in filter(da, W["lights"]):
    q = bpy.data.lights.new("L", "POINT")
    q.energy, q.color, q.shadow_soft_size = l["lumens"] / 45, farbe(l["color"]), 0.12
    q.use_shadow = True
    ob = bpy.data.objects.new("L", q)
    ob.location = ort(l["loc"])
    sc.collection.objects.link(ob)
welt = bpy.data.worlds.new("W")
sc.world = welt
welt.use_nodes = True
welt.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.07, 1)
welt.node_tree.nodes["Background"].inputs[1].default_value = 0.0

stufen = [s["id"] for s in W["stages"]]
start = next(s for s in reversed(W["stages"][:stufen.index(ETAPPE) + 1]) if s.get("spawn"))
x, y, z, yaw, pitch = KAMERA[:5]
cam = bpy.data.objects.new("K", bpy.data.cameras.new("K"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = ort([start["spawn"][0] + x, start["spawn"][1] + y, start["spawn"][2] + z])
cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(-yaw - 90))
cam.data.angle = math.radians(KAMERA[5] if len(KAMERA) > 5 else 85)
cam.data.clip_start = 0.05
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = SAMPLES, True, 5
sc.render.resolution_x, sc.render.resolution_y = BREIT, BREIT * 9 // 16
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 1.7   # Unreal belichtet selbst nach
sc.render.image_settings.file_format = "JPEG"
sc.render.filepath = os.path.abspath(BILD)
bpy.ops.render.render(write_still=True)
print("BILD", BILD)
