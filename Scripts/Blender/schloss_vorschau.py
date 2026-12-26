"""
Vorschau des Schlossbergs ohne Unreal: setzt die FBX-Teile nach Benchmark_Hof.json zusammen und rendert mit Cycles.
Materialien, Dunst und Wald sind nur Näherungen. Zum Prüfen von Aufbau, Maßstab und Umriss.

  blender -b --factory-startup -P Scripts/Blender/schloss_vorschau.py -- <Ordner Akademie-FBX> <derselbe Ordner> <Zielordner> [Kamera,Kamera|alle] [Breite] [Samples] [nacht]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import kesselbrunn_vorschau as kv  # noqa: E402

CFG = json.load(open(os.path.join(HIER, "..", "..", "Content", "Data", "World", "Benchmark_Hof.json"), encoding="utf-8"))
# Spiel-Koordinaten in Metern: Ort, Ziel, Bildwinkel
KAMERAS = {
    "boot": ((3, -384, -37.3), (-125, 0, 95), 80),
    "see": ((150, -540, -24), (-110, 0, 112), 62),
    "hof": ((37, -7, 2.0), (-120, -2, 92), 84),
    "waldweg": ((118, -5, 6), (0, 0, 42), 60),
    "bastion": ((-60, -215, 8), (-135, 0, 72), 58),
    "luft": ((250, -440, 200), (-130, 0, 135), 60),
    "rueck": ((-560, 260, 60), (-150, 0, 80), 56),
    "spitze": ((-60, -190, 215), (-250, 0, 225), 62),
}
kv.STOFF.update({"Fels": ((0.2, 0.185, 0.165), 0.95), "Nadel": ((0.03, 0.062, 0.028), 0.8), "Pflaster": ((0.25, 0.235, 0.21), 0.8), "Fernberg": ((0.17, 0.17, 0.175), 0.95), "Banner": ((0.36, 0.022, 0.03), 0.9), "Vogel": ((0.02, 0.02, 0.022), 0.9),
                 "Busch": ((0.055, 0.1, 0.025), 0.7), "Kirsche": ((0.78, 0.2, 0.3), 0.7)})


def netz(teil):
    return kv.netz(teil if teil.startswith("/") else "Akad_" + teil)


def setze(teil, ort, yaw=0, g=1.0, neig=0.0):
    ob = bpy.data.objects.new(teil.split("/")[-1], netz(teil))
    ob.matrix_world = Matrix.Translation((ort[0] / 100, -ort[1] / 100, ort[2] / 100)) @ Matrix.Rotation(math.radians(-yaw), 4, "Z") @ Matrix.Rotation(math.radians(-neig), 4, "Y") @ Matrix.Scale(g, 4)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def anbauten(t):
    """„dran“: Efeu, Banner und Wimpel, die mit Turm oder Mauer mitwandern. [Teil, x, y, z, yaw] im Maß und in der Drehung des Trägers."""
    g, w = t.get("groesse", 1.0), math.radians(t.get("yaw", 0))
    for teil, x, y, z, *yaw in t.get("dran", []):
        ort = (t["ort"][0] + g * (x * math.cos(w) - y * math.sin(w)), t["ort"][1] + g * (x * math.sin(w) + y * math.cos(w)), t["ort"][2] + g * z)
        setze(teil, ort, t.get("yaw", 0) + (yaw[0] if yaw else 0), g)


def fels_material(name="Fels", gras=(0.78, 0.94), schnee=None):
    """Fels wie M_Akad_Stein mit Wiese: Gras auf flachen Stellen, Bänke und Risse im Steilhang, auf Wunsch Schnee ab einer Höhe."""
    m = kv.material(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    stein = b.inputs["Base Color"].links[0].from_socket
    geo, sep, no, add, ramp, mix, gr = (N.new("ShaderNode" + k) for k in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "ValToRGB", "Mix", "ValToRGB"))
    L.new(geo.outputs["Normal"], sep.inputs[0])
    L.new(geo.outputs["Position"], no.inputs["Vector"])
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 0.25, 8
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.7
    L.new(no.outputs[0], add.inputs[0])
    L.new(sep.outputs[2], add.inputs[2])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = gras
    s = N.new("ShaderNodeMath")
    s.operation = "MULTIPLY"
    s.inputs[1].default_value = 0.93
    L.new(add.outputs[0], s.inputs[0])
    L.new(s.outputs[0], ramp.inputs[0])
    gr.color_ramp.elements[0].color, gr.color_ramp.elements[1].color = ((0.012, 0.024, 0.014, 1), (0.06, 0.08, 0.03, 1)) if schnee else ((0.03, 0.05, 0.012, 1), (0.13, 0.15, 0.04, 1))
    L.new(no.outputs[0], gr.inputs[0])
    mix.data_type = "RGBA"
    L.new(ramp.outputs[0], mix.inputs[0])
    mp, ba, rs, rr, ab, mu = (N.new("ShaderNode" + k) for k in ("Mapping", "TexNoise", "TexNoise", "MapRange", "Math", "Mix"))   # Gesteinsbänke und dunkle Risse
    fern = 12.0 if schnee else 1.0
    mp.inputs["Scale"].default_value = (0.03 / fern, 0.03 / fern, 0.11 / fern)
    L.new(geo.outputs["Position"], mp.inputs[0])
    L.new(mp.outputs[0], ba.inputs["Vector"])
    ba.inputs["Detail"].default_value = 6
    m2 = N.new("ShaderNodeMapping")
    m2.inputs["Scale"].default_value = (0.16 / fern, 0.16 / fern, 0.04 / fern)
    L.new(geo.outputs["Position"], m2.inputs[0])
    L.new(m2.outputs[0], rs.inputs["Vector"])
    rs.inputs["Detail"].default_value = 5
    ab.operation = "SUBTRACT"
    ab.inputs[1].default_value = 0.5
    be = N.new("ShaderNodeMath")
    be.operation = "ABSOLUTE"
    L.new(rs.outputs[0], ab.inputs[0])
    L.new(ab.outputs[0], be.inputs[0])
    rr.inputs[1].default_value, rr.inputs[2].default_value, rr.inputs[3].default_value, rr.inputs[4].default_value = 0.0, 0.035, 0.42, 1.0
    L.new(be.outputs[0], rr.inputs[0])
    rb = N.new("ShaderNodeMapRange")
    rb.inputs[1].default_value, rb.inputs[2].default_value, rb.inputs[3].default_value, rb.inputs[4].default_value = 0.3, 0.7, 0.72, 1.35
    L.new(ba.outputs[0], rb.inputs[0])
    pr = N.new("ShaderNodeMath")
    pr.operation = "MULTIPLY"
    L.new(rr.outputs[0], pr.inputs[0])
    L.new(rb.outputs[0], pr.inputs[1])
    mu.data_type, mu.blend_type = "RGBA", "MULTIPLY"
    mu.inputs[0].default_value = 1.0
    L.new(stein, mu.inputs[6])
    L.new(pr.outputs[0], mu.inputs[7])
    L.new(mu.outputs[2], mix.inputs[6])
    L.new(gr.outputs[0], mix.inputs[7])
    farbe = mix.outputs[2]
    if schnee:   # über der Schneegrenze weiß, außer in Steilwänden
        sp, hm, sm, sr = (N.new("ShaderNode" + k) for k in ("SeparateXYZ", "Math", "Mix", "MapRange"))
        L.new(geo.outputs["Position"], sp.inputs[0])
        hm.operation = "MULTIPLY_ADD"
        hm.inputs[1].default_value = 900.0
        L.new(sep.outputs[2], hm.inputs[0])
        L.new(sp.outputs[2], hm.inputs[2])
        sr.inputs[1].default_value, sr.inputs[2].default_value = schnee + 330, schnee + 420
        L.new(hm.outputs[0], sr.inputs[0])
        sm.data_type = "RGBA"
        sm.inputs[7].default_value = (0.75, 0.79, 0.86, 1)
        L.new(sr.outputs[0], sm.inputs[0])
        L.new(farbe, sm.inputs[6])
        farbe = sm.outputs[2]
    L.new(farbe, b.inputs["Base Color"])
    for n in N:
        if n.type == "BUMP":
            n.inputs["Distance"].default_value, n.inputs["Strength"].default_value = 0.6, 0.8


def wasserfall_material():
    m = kv.material("Wasserfall")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    geo, mp, no, r = (N.new("ShaderNode" + k) for k in ("NewGeometry", "Mapping", "TexNoise", "ValToRGB"))
    mp.inputs["Scale"].default_value = (2.2, 2.2, 0.12)
    no.inputs["Detail"].default_value = 6
    L.new(geo.outputs["Position"], mp.inputs[0])
    L.new(mp.outputs[0], no.inputs["Vector"])
    L.new(no.outputs[0], r.inputs[0])
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.35, 0.62
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (0.25, 0.38, 0.42, 1), (0.85, 0.92, 0.95, 1)
    for a in list(b.inputs["Base Color"].links):
        L.remove(a)
    L.new(r.outputs[0], b.inputs["Base Color"])
    vc, se, ma, mr = (N.new("ShaderNode" + k) for k in ("VertexColor", "SeparateColor", "Math", "MapRange"))   # Rand franst aus
    vc.layer_name = "Col"
    ma.operation = "ADD"
    L.new(vc.outputs[0], se.inputs[0])
    L.new(se.outputs[0], ma.inputs[0])
    L.new(no.outputs[0], ma.inputs[1])
    mr.inputs[1].default_value, mr.inputs[2].default_value = 0.72, 1.05
    L.new(ma.outputs[0], mr.inputs[0])
    L.new(mr.outputs[0], b.inputs["Alpha"])


def szene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    fels_material()
    fels_material("Fernberg", (0.74, 0.88), 860)
    wasserfall_material()
    g = CFG["gebaeude"]
    for liste, z0 in ((g["fluegel"], 0), (g["schloss_fluegel"], None)):
        for s in liste:
            for i in range(s["anzahl"]):
                setze("Fluegel_" + "ABACABBC"[(i * 5 + s["versatz"]) % 8], (s["start"][0] + s["schritt"][0] * i, s["start"][1] + s["schritt"][1] * i, s.get("z", 0)), s["yaw"])
    for s in g["mauer"]:
        for i in range(s["anzahl"]):
            setze("Mauer", (s["start"][0] + s["schritt"][0] * i, s["start"][1] + s["schritt"][1] * i, 0), s["yaw"])
    for t in g["einzeln"] + g["schloss"]:
        setze(t["teil"], t["ort"], t.get("yaw", 0), t.get("groesse", 1.0), t.get("neig", 0))
        anbauten(t)
    setze("Waldboden", (4800, 0, 0))
    with open(os.path.join(kv.AKAD, "berg_plaetze.json")) as f:
        p = json.load(f)
    for teil, x, y, z, yaw, s in p["tannen"] + p["laternen"] + p.get("brocken", []) + p.get("buesche", []):
        setze(teil, (x, y, z), yaw, s)
    r = random.Random(3)   # Wald und Hofbäume nur angedeutet
    baum = ["/Tree_%d" % i for i in range(4)]
    for _ in range(190):
        x, y = r.uniform(5200, 19000), r.uniform(-8800, 8800)
        if abs(y + 600 * math.sin((x - 4800) / 100 * 0.035)) > 550:
            setze(r.choice(baum), (x, y, max(0, (x - 9300) / 60) ** 1.2), r.uniform(0, 360), r.uniform(0.9, 1.4))
    for x, y in ((1900, 1250), (-1900, 1300), (-1500, -1450), (2100, -1200)):
        setze(r.choice(baum), (x, y, 0), 40, 0.7)
    boden = bpy.data.meshes.new("b")
    boden.from_pydata([(-62, -36, 0), (47, -36, 0), (47, 36, 0), (-62, 36, 0)], [], [[0, 1, 2, 3]])
    boden.materials.append(kv.material("Gras"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("b", boden))
    see = bpy.data.meshes.new("s")
    see.from_pydata([(-3500, -3500, -40), (3500, -3500, -40), (3500, 3500, -40), (-3500, 3500, -40)], [], [[0, 1, 2, 3]])
    see.materials.append(kv.material("Wasser"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("s", see))


def licht():
    """Abendlicht der Karte (Benchmark_Licht „gold“): Sonne aus Osten, 15° hoch."""
    sc = bpy.context.scene
    w = sc.world = bpy.data.worlds.new("W")
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    if kv.NACHT:
        bg.inputs[0].default_value, bg.inputs[1].default_value = (0.02, 0.035, 0.08, 1), 0.7
    else:   # Verlauf statt Sky-Textur: warmer Horizont, blauer Zenit
        tc, sep, r = (N.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
        L.new(tc.outputs["Generated"], sep.inputs[0])
        L.new(sep.outputs[2], r.inputs[0])
        e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (0.95, 0.72, 0.5, 1), 0.75, (0.16, 0.29, 0.52, 1)
        q = e.new(0.25)
        q.color = (0.52, 0.6, 0.7, 1)
        L.new(r.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.75
    s = bpy.data.lights.new("Sonne", "SUN")
    s.energy, s.angle, s.color = (0.25, 0.02, (0.6, 0.75, 1.0)) if kv.NACHT else (4.2, 0.014, (1.0, 0.76, 0.5))
    so = bpy.data.objects.new("Sonne", s)
    yaw, pitch = math.radians(158 if not kv.NACHT else 130), math.radians(-15 if not kv.NACHT else -34)
    so.rotation_euler = Vector((math.cos(yaw) * math.cos(pitch), -math.sin(yaw) * math.cos(pitch), math.sin(pitch))).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(so)


def dunst(sc, bild):
    """Luftperspektive: zweiter Durchgang mit Entfernung als Farbe, danach ins fertige Bild gemischt (billiger als Volumen)."""
    import numpy as np
    m = bpy.data.materials.get("Tiefe") or bpy.data.materials.new("Tiefe")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    cd, em, out = N.new("ShaderNodeCameraData"), N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial")
    L.new(cd.outputs["View Distance"], em.inputs["Strength"])
    L.new(em.outputs[0], out.inputs[0])
    bild_t = bild[:-4] + "_t.exr"
    vl, alt = bpy.context.view_layer, sc.cycles.samples
    vl.material_override, sc.cycles.samples, sc.cycles.use_denoising = m, 4, False
    sc.render.image_settings.file_format, sc.render.filepath = "OPEN_EXR", bild_t
    staerke = sc.world.node_tree.nodes["Background"].inputs[1]
    s_alt, staerke.default_value = staerke.default_value, 0.0
    bpy.ops.render.render(write_still=True)
    staerke.default_value = s_alt
    vl.material_override, sc.cycles.samples, sc.cycles.use_denoising = None, alt, True
    sc.render.image_settings.file_format = "PNG"
    im, ti = bpy.data.images.load(bild), bpy.data.images.load(bild_t)
    w, h = im.size
    a, d = np.empty(w * h * 4, np.float32), np.empty(w * h * ti.channels, np.float32)
    im.pixels.foreach_get(a)
    ti.pixels.foreach_get(d)
    a, d = a.reshape(-1, 4), d.reshape(-1, ti.channels)[:, 0]
    f = np.where(d < 1, 0, np.minimum(1 - np.exp(-d / (3200 if kv.NACHT else 6500)), 0.5))[:, None]
    a[:, :3] = a[:, :3] * (1 - f) + np.array((0.09, 0.12, 0.19) if kv.NACHT else (0.6, 0.66, 0.74)) * f
    im.pixels.foreach_set(a.ravel())
    im.save()
    os.remove(bild_t)


def main():
    os.makedirs(kv.ZIEL, exist_ok=True)
    szene()
    licht()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = kv.SAMPLES, True, 4
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = kv.BREIT, kv.BREIT * 9 // 16
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    sc.view_settings.exposure = 1.3 if kv.NACHT else 0.2
    cam = bpy.data.objects.new("K", bpy.data.cameras.new("K"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 12000
    for name, (o, z, fov) in KAMERAS.items():
        if kv.NUR and name not in kv.NUR:
            continue
        o, z = Vector((o[0], -o[1], o[2])), Vector((z[0], -z[1], z[2]))
        cam.location, cam.rotation_euler, cam.data.angle = o, (z - o).to_track_quat("-Z", "Y").to_euler(), math.radians(fov)
        sc.render.filepath = os.path.join(kv.ZIEL, name + ("_nacht" if kv.NACHT else "") + ".png")
        bpy.ops.render.render(write_still=True)
        bild = sc.render.filepath
        dunst(sc, bild)
        print("BILD", bild)


if __name__ == "__main__":
    main()
